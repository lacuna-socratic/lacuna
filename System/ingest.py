#!/usr/bin/env python3
"""Turns each new file in Inbox/ into a Markdown note in Sources/. Uses no AI, so it costs nothing.

  python3 System/ingest.py

- A .md file moves to Sources/<subject>/.
- A .txt, .csv, .tsv, .html or .docx file has its text copied into a note in Sources/<subject>/,
  and the original moves to Library/<subject>/ (kept out of git).
- A PDF is converted if your computer has `pdftotext` (Poppler) or the `pypdf` Python package.
  Otherwise it stays in Inbox with a note on how to add one. Each page starts with a <!-- page N -->
  line, so search can cite the page, and bullets the PDF split over two lines are joined back.
  Then it prints a CLEAN-UP PLAN: the cover, copyright, social-media, blank and index pages and the
  running headers it could leave out. Nothing is left out until the student says OK and your AI runs
  python3 System/clean.py "<note>" --yes. The original PDF is never changed.
- Anything else (images, slide decks, flashcard decks) stays in Inbox: export it as PDF or text.
The subject comes from the file name (for example "psych", "peds", "cardio"); otherwise General.
Each new note is listed in System/review-queue.md so your AI can log any scores or misses in it.
"""
import csv, html, io, json, re, shutil, subprocess, sys, zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vault import ROOT  # noqa: E402  the vault: this folder's parent, or with the plugin the folder you're in
import clean  # noqa: E402
ALIASES = {
    "Family Medicine": ["fm", "family", "ambulatory"], "Internal Medicine": ["im", "medicine", "internal"],
    "Surgery": ["surg", "surgery"], "Pediatrics": ["peds", "pediatric", "pediatrics", "paeds"],
    "OB-GYN": ["obgyn", "ob-gyn", "ob", "gyn", "obstetrics", "gynecology"], "Psychiatry": ["psych", "psychiatry"],
    "Neurology": ["neuro", "neurology"], "Emergency Medicine": ["em", "emergency"],
}


def subjects():
    try:
        return json.loads((ROOT / "System/config.json").read_text(encoding="utf8"))["subjects"]
    except (OSError, ValueError, KeyError):
        return ["General"]


def subject_for(name):
    tokens = set(re.split(r"[^a-z0-9-]+", name.lower()))
    for sub in subjects():
        if sub.lower() in name.lower() or tokens & set(ALIASES.get(sub, [])):
            return sub
    return "General"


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


def main():
    inbox = ROOT / "Inbox"
    queue = ROOT / "System/review-queue.md"
    done, left = [], []
    for p in sorted(inbox.iterdir()) if inbox.exists() else []:
        if p.name.startswith((".", "_")) or p.is_dir():
            continue
        sub, ext = subject_for(p.stem), p.suffix.lower()
        dest = free(ROOT / "Sources" / sub / (p.stem + ".md"))
        dest.parent.mkdir(parents=True, exist_ok=True)
        if ext == ".md":
            shutil.move(str(p), str(dest))
        elif ext in CONVERT:
            try:
                text = CONVERT[ext](p)
            except (OSError, zipfile.BadZipFile, KeyError, UnicodeError) as e:
                left.append(f"{p.name}: couldn't read it ({e.__class__.__name__}). Export it again as PDF or text.")
                continue
            if not text or not text.strip():
                left.append(f"{p.name}: no text found. " + ("Install pdftotext (Mac: brew install poppler) or run: python3 -m pip install pypdf" if ext == ".pdf" else "Is it a scan? Ask your AI to transcribe it into a .md note."))
                continue
            dest.write_text(f"# {p.stem}\n\n*Converted from `{p.name}` (original in Library/{sub}/). Pictures and layout don't carry over.*\n\n{text.strip()}\n", encoding="utf8")
            lib = free(ROOT / "Library" / sub / p.name)
            lib.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(p), str(lib))
        else:
            left.append(f"{p.name}: Lacuna can't read {ext or 'this'} files. Export it as PDF or text, or ask your AI to turn it into a .md note.")
            continue
        done.append(dest.relative_to(ROOT).as_posix())
    if done:
        old = queue.read_text(encoding="utf8") if queue.exists() else "# Review queue\n\nNew notes to check for scores or misses. Your AI clears each line once it's logged.\n\n"
        queue.write_text(old + "".join(f"- {d}\n" for d in done), encoding="utf8")
    for d in done:
        print("Added", d)
    for d in done:
        head, pages = clean.split((ROOT / d).read_text(encoding="utf8"))
        if pages:
            drop, found, example = clean.plan(pages)
            if drop or found:
                print()
                print("\n".join(clean.describe(d, pages, drop, found, example)))
    for x in left:
        print("LEFT IN INBOX:", x)
    if not done and not left:
        print("Inbox is empty.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
