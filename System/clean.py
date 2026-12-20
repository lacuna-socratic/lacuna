#!/usr/bin/env python3
"""Tidies a note converted from a PDF: leaves out pages with nothing to study, but only once you say OK.

  python3 System/clean.py "Sources/Psychiatry/Review book.md"                  show what it would leave out
  python3 System/clean.py "Sources/Psychiatry/Review book.md" --yes            leave those out
  python3 System/clean.py "Sources/Psychiatry/Review book.md" --yes --keep 2,7 ... but keep pages 2 and 7
  python3 System/clean.py "Sources/Psychiatry/Review book.md" --yes --keep-headers   ... and every header line

What it looks for, and only when it's sure:
- blank pages, and pages holding nothing but a page number
- a cover or title page: one of the first three pages, a few words, no sentence, table, number or sign
- a copyright page: near the front, short, with at least two of: (c), "all rights reserved", ISBN, ...
- a social-media page: short, naming at least two of Instagram, YouTube, TikTok, "follow us", ...
- the book's index: in the back part of the book, after a page headed "Index", made of "term, 12, 45" lines
- running headers and footers: the same line at the top or bottom of many pages ("Chapter 3 · Cardiology 47")
A page with a table, or with real sentences, is never called a cover, copyright or social-media page.

Nothing is left out until you run it with --yes, and only from the note in Sources/. The original PDF in
Library/ is never touched: to start over, move it back to Inbox/ and run python3 System/ingest.py.
Bullets the PDF split across lines are joined back when the note is made, which loses nothing.
"""
import datetime as dt, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vault import ROOT, command  # noqa: E402  the vault: this folder's parent, or with the plugin the folder you're in
MARK = re.compile(r"^<!-- page (\d+) -->\s*$", re.M)
BULLET = re.compile(r"^(\s*)([•●▪◦■□➢►‣⁃∙·]|[-*–]|\d{1,2}[.)])\s+(.*)$")
SYMBOL_BULLETS = "•●▪◦■□➢►‣⁃∙·–"
COPYRIGHT = [r"©|\(c\)\s*\d{4}|\bcopyright\b", r"all rights reserved", r"\bisbn\b", r"library of congress",
             r"\bprinted in\b", r"no part of this (publication|book|work)", r"\bpublished by\b"]
SOCIAL = [r"instagram", r"facebook", r"twitter", r"tiktok", r"youtube", r"discord", r"patreon", r"linktr\.?ee",
          r"telegram", r"follow (us|me)\b", r"\bsubscribe\b"]
INDEX_LINE = re.compile(r"[A-Za-z][^,\n]*,\s*\d{1,4}(?:\s*[-–]\s*\d{1,4})?(?:\s*,\s*\d{1,4}(?:\s*[-–]\s*\d{1,4})?)*\s*$")
PAGE_NUMBER = re.compile(r"^[-–(\s]*(page\s*)?#+(\s*(of|/)\s*#+)?[-–)\s]*$")


# ---------------------------------------------------------------- reading the pages

def split(text):
    """A note as (text before the first page, [(page number, page text), ...])."""
    marks = list(MARK.finditer(text))
    if not marks:
        return text, []
    pages = []
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        pages.append((int(m.group(1)), text[m.end():end].strip("\n")))
    return text[:marks[0].start()], pages


def join(head, pages):
    return head.rstrip("\n") + "\n\n" + "\n\n".join(f"<!-- page {n} -->\n{t.strip()}" for n, t in pages) + "\n"


def lines_of(text):
    return [x for x in text.splitlines() if x.strip()]


def key(line):
    """A line as a header compares: case, spacing and page numbers don't matter."""
    return re.sub(r"\s+", " ", re.sub(r"\d+", "#", line.strip().lower()))


def edges(text, k=2):
    ls = lines_of(text)
    return ls[:k] + ls[max(k, len(ls) - k):]


def word_count(text):
    return len(re.findall(r"[A-Za-z]{2,}", text))


def is_table(ls):
    """Two or more lines split into columns (by | , a tab or a wide gap) with a number in them."""
    rows = 0
    for x in ls:
        cells = [c for c in re.split(r"\s*\|\s*|\t+|\s{3,}", x.strip()) if c]
        if len(cells) >= 2 and re.search(r"\d", x):
            rows += 1
    return rows >= 2


def has_sentence(ls):
    return any(len(re.findall(r"[A-Za-z]+", x)) >= 8 for x in ls)


def facts(text):
    """True when a short page holds something to study: a number that isn't a year or an edition, or a sign like = < > %."""
    if re.search(r"[=<>%→≥≤±]", text):
        return True
    rest = re.sub(r"\b(19|20)\d\d\b|\b\d+(st|nd|rd|th)\b", "", text, flags=re.I)
    return bool(re.search(r"\d", rest))


def hits(patterns, text):
    low = text.lower()
    return sum(1 for p in patterns if re.search(p, low))


# ---------------------------------------------------------------- the plan

def headers(pages):
    """Lines that run along the top or bottom of many pages: {key: number of pages}."""
    if len(pages) < 5:
        return {}
    seen = {}
    for _, text in pages:
        for k in {key(x) for x in edges(text)}:
            seen[k] = seen.get(k, 0) + 1
    out = {}
    for k, n in seen.items():
        if len(k.split()) > 12 or not re.search(r"[a-z#]", k):
            continue
        if n >= 3 and (n >= 0.2 * len(pages) or PAGE_NUMBER.match(k)):
            out[k] = n
    return out


def body(text, found):
    """A page without its header lines, which only go when they sit at its top or bottom."""
    ls = text.splitlines()
    filled = [i for i, x in enumerate(ls) if x.strip()]
    edge = set(filled[:2] + filled[-2:])
    return "\n".join(x for i, x in enumerate(ls) if not (i in edge and key(x) in found))


def why(i, total, text, after_index):
    """The reason to leave out page i (0-based) of total, or None to keep it. Every test errs toward keeping."""
    ls = lines_of(text)
    words = word_count(text)
    if not re.search(r"[A-Za-z]", text) and len(re.sub(r"\s", "", text)) <= 6:
        return "blank"
    table, sentence = is_table(ls), has_sentence(ls)
    if i < 3 and words < 30 and len(ls) <= 8 and not sentence and not table and not facts(text):
        return "cover or title page"
    if i < max(6, total // 20) and words < 300 and hits(COPYRIGHT, text) >= 2 and not table:
        return "copyright page"
    if words < 120 and hits(SOCIAL, text) >= 2 and not table:
        return "social media page"
    if i >= 0.6 * total and len(ls) >= 10:
        entries = sum(1 for x in ls if INDEX_LINE.search(x))
        headed = any(re.fullmatch(r"\s*index\s*", x, re.I) for x in ls[:3])
        if entries >= 10 and entries >= 0.6 * len(ls) and (headed or after_index):
            return "book index"
    return None


def plan(pages):
    """What a clean-up would leave out: ([(page, reason, first words)], {header key: pages}, {header key: example})."""
    found = headers(pages)
    drop, after_index = [], False
    for i, (n, text) in enumerate(pages):
        reason = why(i, len(pages), body(text, found), after_index)
        after_index = reason == "book index"
        if reason:
            first = " ".join(" ".join(lines_of(text)).split())[:60]
            drop.append((n, reason, first))
    example = {}
    for _, text in pages:
        for x in edges(text):
            example.setdefault(key(x), x.strip())
    return drop, found, {k: example[k] for k in found}


def ranges(nums):
    nums, out = sorted(nums), []
    for n in nums:
        if out and n == out[-1][1] + 1:
            out[-1][1] = n
        else:
            out.append([n, n])
    return ", ".join(f"{a}" if a == b else f"{a}-{b}" for a, b in out)


def describe(rel, pages, drop, found, example):
    """The plan in words, for the student to read before saying OK."""
    if not drop and not found:
        return [f"Nothing to tidy in {rel}."]
    out = [f"CLEAN-UP PLAN for {rel} ({len(pages)} pages). Nothing is left out until the student says OK:"]
    by = {}
    for n, reason, first in drop:
        by.setdefault(reason, []).append((n, first))
    for reason, items in by.items():
        if len(items) > 3:
            out.append(f"  - {reason}: pages {ranges(n for n, _ in items)}")
        else:
            out += [f"  - page {n}, {reason}: \"{first}\"" for n, first in items]
    for k, n in sorted(found.items(), key=lambda kv: -kv[1]):
        out.append(f"  - header or footer line on {n} pages: \"{example[k][:60]}\"")
    out.append(f"Show this list to the student. If they say OK:  {command('clean')} \"{rel}\" --yes")
    out.append("To keep some pages:  --keep 2,7   To keep every header line:  --keep-headers")
    return out


def apply(text, keep=(), keep_headers=False):
    """The note with the planned pages and header lines left out, and a one-line record of what went."""
    head, pages = split(text)
    drop, found, _ = plan(pages)
    gone = {n: r for n, r, _ in drop if n not in set(keep)}
    found = {} if keep_headers else found
    kept = [(n, body(t, found)) for n, t in pages if n not in gone]
    if not gone and not found:
        return text, None
    reasons = sorted(set(gone.values()))
    what = []
    if gone:
        what.append(f"left out page{'s' if len(gone) > 1 else ''} {ranges(gone)} ({', '.join(reasons)})")
    if found:
        what.append(f"{len(found)} running header or footer line{'s' if len(found) > 1 else ''}")
    record = f"*Tidied {dt.date.today().isoformat()}: {' and '.join(what)}. The original is unchanged in Library/.*"
    return join(head.rstrip("\n") + "\n\n" + record, kept), record


# ---------------------------------------------------------------- joining split bullets

def join_bullets(text):
    """Join a bullet the PDF broke over two lines back into one, and write symbol bullets as "- "."""
    out, in_item = [], False
    for line in text.splitlines():
        s = line.strip()
        m = BULLET.match(line)
        if m and not re.search(r"\S {3,}\S", s):
            mark = "-" if m.group(2) in SYMBOL_BULLETS else m.group(2)
            out.append(f"{m.group(1)}{mark} {m.group(3).strip()}")
            in_item = True
            continue
        prev = out[-1].rstrip() if out else ""
        if (in_item and s and (s[0].islower() or s[0] in "(,;") and not prev.endswith((".", ":", ";", "?", "!"))
                and not re.search(r"\S {3,}\S", s) and not s.startswith(("#", "<!--"))):
            out[-1] = prev + " " + s
            continue
        in_item = False
        out.append(line)
    return "\n".join(out)


# ---------------------------------------------------------------- command line

def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    arg = argv[0]
    path = Path(arg) if Path(arg).is_absolute() else ROOT / arg
    try:
        rel = path.resolve().relative_to((ROOT / "Sources").resolve())
    except ValueError:
        print("NOTHING CHANGED: clean.py only works on notes in Sources/. It never touches Library/ or anything else.")
        return 1
    if not path.is_file() or path.suffix.lower() != ".md":
        print(f"NOTHING CHANGED: there is no note at {arg}.")
        return 1
    rel = "Sources/" + rel.as_posix()
    text = path.read_text(encoding="utf8")
    head, pages = split(text)
    if not pages:
        print(f"Nothing to tidy in {rel}: it has no page marks, so it didn't come from a PDF.")
        return 0
    if "--yes" not in argv:
        print("\n".join(describe(rel, pages, *plan(pages))))
        return 0
    keep = []
    if "--keep" in argv:
        raw = argv[argv.index("--keep") + 1] if argv.index("--keep") + 1 < len(argv) else ""
        try:
            for part in [x for x in re.split(r"[,\s]+", raw) if x]:
                a, _, b = part.partition("-")
                keep += list(range(int(a), int(b or a) + 1))
        except ValueError:
            print(f"NOTHING CHANGED: --keep needs page numbers like 2,7 or 10-12, not {raw!r}.")
            return 1
    new, record = apply(text, keep, "--keep-headers" in argv)
    if record is None:
        print(f"Nothing to tidy in {rel}.")
        return 0
    path.write_text(new, encoding="utf8")
    print(f"TIDIED {rel}: {record.strip('*')}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
