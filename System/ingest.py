#!/usr/bin/env python3
"""Turns each new file in Inbox/ into a Markdown note in Sources/. Uses no AI, so it costs nothing.

  python3 System/ingest.py

- A .md file moves to Sources/<Subject>/ (a book or deck to its Books/ or Decks/ folder).
- A .txt, .csv, .tsv, .html or .docx file has its text copied into a note there, and the original
  moves to Library/<Subject>/ (kept out of git).
- A PDF is converted if your computer has `pdftotext` (Poppler) or the `pypdf` Python package.
  Otherwise it stays in Inbox with a note on how to add one. Each page starts with a <!-- page N -->
  line, so search can cite the page, and bullets the PDF split over two lines are joined back.
  Then it prints a CLEAN-UP PLAN: the cover, copyright, social-media, blank and index pages and the
  running headers it could leave out. Nothing is left out until the student says OK and your AI runs
  python3 System/clean.py "<note>" --yes. The original PDF is never changed.
- Anything else (images, slide decks, flashcard decks) stays in Inbox: export it as PDF or text.
The subject comes from the file's name ("psych outline", "Contracts lecture"). A file whose name doesn't say it stays in Inbox and is listed as NEEDS A PLACE: System/organize.py helps your AI place it.
Every move is logged, so "undo the last organize" can put it back.
Each new note is listed in System/review-queue.md so your AI can log any scores or misses in it.
"""
import csv, html, io, re, shutil, subprocess, sys, zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vault import ROOT  # noqa: E402  the vault: this folder's parent, or with the plugin the folder you're in
import clean, organize, vault  # noqa: E402
def from_docx(p):
    with zipfile.ZipFile(p) as z:
        xml = z.read("word/document.xml").decode("utf8", errors="ignore")
    xml = re.sub(r"</w:p>", "\n", xml)
    return html.unescape(re.sub(r"<[^>]+>", "", xml))


def from_html(p):
    t = p.read_text(encoding="utf8", errors="ignore")
    t = re.sub(r"(?is)<(script|style).*?</\1>", "", t)
    t = re.sub(r"(?i)<br\s*/?>|</p>|</li>|</h\d>|</tr>", "\n", t)
    return re.sub(r"\n{3,}", "\n\n", html.unescape(re.sub(r"<[^>]+>", "", t))).strip()


def from_table(p):
    text = p.read_text(encoding="utf8", errors="ignore")
    rows = list(csv.reader(io.StringIO(text), delimiter="\t" if p.suffix.lower() == ".tsv" or text.count("\t") > text.count(",") else ","))
    rows = [r for r in rows if any(c.strip() for c in r)]
    if not rows or max(len(r) for r in rows) > 20:
        return "```\n" + text + "\n```"
    width = max(len(r) for r in rows)
    fix = lambda r: "| " + " | ".join(c.replace("|", "/").replace("\n", " ") for c in r + [""] * (width - len(r))) + " |"
    return "\n".join([fix(rows[0]), "|" + "---|" * width] + [fix(r) for r in rows[1:]])


def from_pdf(p):
    """The PDF's text with each page marked, so search can cite pages and clean.py can tidy them."""
    pages = None
    if shutil.which("pdftotext"):
        r = subprocess.run(["pdftotext", "-layout", str(p), "-"], capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.strip():
            pages = r.stdout.split("\f")
            if pages and not pages[-1].strip():
                pages.pop()
    if pages is None:
        try:
            import pypdf
            pages = [(pg.extract_text() or "") for pg in pypdf.PdfReader(str(p)).pages]
        except ImportError:
            return None
    return mark_pages(pages)


def mark_pages(pages):
    """Join PDF pages into one text, each starting with <!-- page N -->, with split bullets joined back."""
    if not any(t.strip() for t in pages):
        return ""
    return "\n\n".join(f"<!-- page {n} -->\n{clean.join_bullets(t).strip()}" for n, t in enumerate(pages, 1))


CONVERT = {".txt": lambda p: p.read_text(encoding="utf8", errors="ignore"), ".csv": from_table, ".tsv": from_table,
           ".html": from_html, ".htm": from_html, ".docx": from_docx, ".pdf": from_pdf}


def free(path):
    n, out = 2, path
    while out.exists():
        out = path.with_name(f"{path.stem} {n}{path.suffix}")
        n += 1
    return out


class CantRead(ValueError):
    pass


def convert(p, folder, batch):
    """Turn one file into a note in `folder`, keep the original in Library/<Subject>/, and return the note's path."""
    ext, sub = p.suffix.lower(), folder.relative_to(ROOT / "Sources").parts[0]
    if ext not in CONVERT:
        raise CantRead(f"Lacuna can't read {ext or 'this'} files. Export it as PDF or text, or ask your AI to turn it into a .md note.")
    try:
        text = CONVERT[ext](p)
    except Exception as e:                               # a damaged file stays put; it mustn't stop the others
        raise CantRead(f"couldn't read it ({e.__class__.__name__}). Export it again as PDF or text.")
    if not text or not text.strip():
        raise CantRead("no text found. " + ("Install pdftotext (Mac: brew install poppler) or run: python3 -m pip install pypdf. If it's a scan, ask your AI to transcribe it into a .md note." if ext == ".pdf" else "Is it a scan? Ask your AI to transcribe it into a .md note."))
    dest, lib = free(folder / (p.stem + ".md")), free(ROOT / "Library" / sub / p.name)
    dest.parent.mkdir(parents=True, exist_ok=True)
    organize.log_move(batch, "note", "", organize.rel_of(dest))
    dest.write_text(f"# {p.stem}\n\n*Converted from `{p.name}` (original in Library/{sub}/). Pictures and layout don't carry over.*\n\n{text.strip()}\n", encoding="utf8")
    try:
        organize.move(p, lib, batch, "original")
    except (OSError, ValueError):
        dest.unlink()                                    # the file never left Inbox, so don't leave a second copy
        raise
    return organize.rel_of(dest)


def queue(added):
    """List new notes in System/review-queue.md, for the AI to check for scores and misses."""
    path = ROOT / "System/review-queue.md"
    if added:
        old = path.read_text(encoding="utf8") if path.exists() else "# Review queue\n\nNew notes to check for scores or misses. Your AI clears each line once it's logged.\n\n"
        path.write_text(old + "".join(f"- {d}\n" for d in added), encoding="utf8")


def clean_up_plans(added):
    for d in added:
        head, pages = clean.split((ROOT / d).read_text(encoding="utf8", errors="ignore"))
        if pages:
            drop, found, example = clean.plan(pages)
            if drop or found:
                print()
                print("\n".join(clean.describe(d, pages, drop, found, example)))


def main():
    if vault.not_a_vault():
        print(vault.not_a_vault())
        return 1
    inbox = ROOT / "Inbox"
    subs, batch = organize.subjects(), organize.new_batch()
    done, left, unsure = [], [], []
    for p in [inbox / name for name in organize.waiting()]:
        if p.is_symlink():
            continue
        if p.is_dir():
            unsure.append(f"{p.name}/ (a folder)")
            continue
        ext = p.suffix.lower()
        if ext != ".md" and ext not in CONVERT:
            left.append(f"{p.name}: Lacuna can't read {ext or 'this'} files. Export it as PDF or text, or ask your AI to turn it into a .md note.")
            continue
        sub, kind = organize.guess(f"Inbox/{p.name}", subs)
        big = organize.big_subjects(organize.notes())
        if not sub or (not kind and organize.needs_kind(sub, big)):
            unsure.append(p.name + (f"  (subject: {sub})" if sub else "") + (f"  (kind: {kind})" if kind else ""))
            continue
        folder = organize.home(sub, kind, big)
        try:
            if ext == ".md":
                dest = free(folder / p.name)
                organize.move(p, dest, batch)
                done.append(organize.rel_of(dest))
            else:
                done.append(convert(p, folder, batch))
        except (OSError, ValueError) as e:
            left.append(f"{p.name}: {e}")
    queue(done)
    for d in done:
        print("Added", d)
    clean_up_plans(done)
    for x in left:
        print("LEFT IN INBOX:", x)
    for x in unsure:
        print("NEEDS A PLACE:", x)
    if unsure:
        print(f"Next: {vault.command('organize')} look, then place each one and show the student the plan before moving anything.")
    if not done and not left and not unsure:
        print("Inbox is empty.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
