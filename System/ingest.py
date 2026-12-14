#!/usr/bin/env python3
"""Turns each new file in Inbox/ into a Markdown note in Sources/. Uses no AI, so it costs nothing.

  python3 System/ingest.py

- A .md file moves to Sources/<subject>/.
- A .txt, .csv, .tsv, .html or .docx file has its text copied into a note in Sources/<subject>/,
  and the original moves to Library/<subject>/ (kept out of git).
- A PDF is converted if your computer has `pdftotext` (Poppler) or the `pypdf` Python package.
  Otherwise it stays in Inbox with a note on how to add one.
- Anything else (images, slide decks, flashcard decks) stays in Inbox: export it as PDF or text.
The subject comes from the file name (for example "psych", "peds", "cardio"); otherwise General.
Each new note is listed in System/review-queue.md so your AI can log any scores or misses in it.
"""
import csv, html, io, json, re, shutil, subprocess, sys, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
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
    if shutil.which("pdftotext"):
        r = subprocess.run(["pdftotext", "-layout", str(p), "-"], capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout
    try:
        import pypdf
        return "\n\n".join((pg.extract_text() or "") for pg in pypdf.PdfReader(str(p)).pages)
    except ImportError:
        return None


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
    for x in left:
        print("LEFT IN INBOX:", x)
    if not done and not left:
        print("Inbox is empty.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
