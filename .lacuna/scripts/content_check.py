#!/usr/bin/env python3
"""Blocks commits that could leak third-party study material, patient details or private names.

  python3 .lacuna/scripts/content_check.py            check the files staged for commit (pre-commit hook)
  python3 .lacuna/scripts/content_check.py --all      check every file in the repo (GitHub Action)
  python3 .lacuna/scripts/content_check.py FILE ...   check these files

A line that must quote a blocked pattern (for example, documentation of this script)
can end with the marker  content-check: allow
Exit code 1 means something was found. Uses only the Python standard library.
"""
import fnmatch, hashlib, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
SELF = [".lacuna/scripts/content_check.py", ".lacuna/tests/test_content_check.py"]
LICENSES = ["LICENSE", "LICENSE-CONTENT", ".claude/skills/*/LICENSE*"]
PUBLIC_PAGES = ["README.md", ".lacuna/CHANGELOG.md", ".lacuna/docs/*"]
# Words only you want blocked (your name, your school, a private project), one per line.
# This file is git-ignored, so the words themselves never become public.
PRIVATE_WORDS = ".lacuna/private-words.txt"

# (what it is, pattern, files where it is allowed)
RULES = [
    # Naming a product is fine in the README and on the site ("works with NBME practice exams").
    # Anywhere else it usually means copied material.
    ("third-party product name", r"\b(nbme|mehlman|anki|anking|first\s?aid|amboss|pathoma|sketchy|boards\s?(and|&)\s?beyond|comsae|cbse|kaplan|truelearn|divine\s+intervention|emma\s+holliday|lecturio|onlinemeded|rosh\s+review|osmosis\.org|statpearls|boardvitals)\b", SELF + PUBLIC_PAGES),
    ("question-bank export marker", r"(educational objective|correct answer\s*:\s*[a-h]\b|incorrect answers?\s*:|\bqid\b|question id\s*:|#separator:tab|#html:true|\{\{c\d+::)", SELF),
    ("copyright notice from a prep company", r"(©|\(c\)|copyright)\s*\d{4}.{0,40}\b(nbme|kaplan|amboss|usmle|nbome)\b", SELF),
    ("secret or access key", r"(sk-ant-[A-Za-z0-9_-]{10,}|\bsk-[A-Za-z0-9]{32,}|\bgh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|\bAKIA[0-9A-Z]{16}\b|-----BEGIN [A-Z ]*PRIVATE KEY-----|\bxox[abprs]-[A-Za-z0-9-]{10,})", SELF),
    ("full path on someone's computer", r"(/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/|\b[A-Za-z]:\\Users\\[A-Za-z0-9._ -]+\\)", SELF),
    ("social security number", r"\b\d{3}-\d{2}-\d{4}\b", SELF),
    ("medical record number", r"\b(mrn|medical record (number|no\.?|#))\b", SELF),
    ("date of birth", r"\b(dob|date of birth)\s*[:=]", SELF),
    ("phone number", r"(?<![\d.])\(?\b\d{3}\)?[-.\s]\d{3}[-.]\d{4}\b", SELF),
    ("patient identifier", r"\b([Pp]t|[Pp]atient)\s+[A-Z]\.\s?[A-Z]\.", SELF),
    ("email address", r"[\w.+-]+@(?!example\.(com|org)\b|users\.noreply\.github\.com\b)[\w-]+\.[\w.]+", SELF + LICENSES),
]
# Names that may appear nowhere in the repo, this file included, so they're listed by the sha256 of the lowercase
# name without spaces. One word, or two in a row, is compared: "Ab Cd" and "abcd" are the same name.
NEVER_NAMED = {"0ac3945af95d175c70a42bb609d7ee854d20d7a7c05357a08127d6831eff0585"}
CASE_SENSITIVE = {"patient identifier", "secret or access key"}

# Files that should never be in this repo at all.
BLOCKED_TYPES = {".pdf": "PDFs are usually copyrighted sources", ".apkg": "flashcard deck export",
                 ".colpkg": "flashcard collection", ".docx": "Word file; write Markdown instead",
                 ".pptx": "slide deck", ".epub": "e-book", ".mobi": "e-book", ".azw3": "e-book",
                 ".xlsx": "spreadsheet; use CSV", ".xls": "spreadsheet; use CSV", ".key": "slide deck",
                 ".heic": "photo", ".zip": "archive"}
# Allowed only in some places: (why, where it's fine)
LIMITED_TYPES = {".csv": ("spreadsheet export, often question-bank data", ["System/*", ".lacuna/samples/*"]),
                 ".png": ("screenshot", [".lacuna/docs/images/*", ".claude-plugin/icon.png"]), ".jpg": ("photo or screenshot", [".lacuna/docs/images/*"]),
                 ".jpeg": ("photo or screenshot", [".lacuna/docs/images/*"]), ".mp4": ("video", [])}
ALLOW_MARK = "content-check: allow"


def private_words():
    path = ROOT / PRIVATE_WORDS
    if not path.is_file():
        return []
    words = [w.strip() for w in path.read_text(encoding="utf8").splitlines() if w.strip() and not w.startswith("#")]
    return [("private word", r"\b(%s)\b" % "|".join(re.escape(w).replace(r"\ ", r"\s+") for w in words), [PRIVATE_WORDS])] if words else []


def compiled():
    out = []
    for name, pat, allowed in RULES + private_words():
        flags = 0 if name in CASE_SENSITIVE else re.I
        out.append((name, re.compile(pat, flags), allowed))
    return out


def never_named(line):
    words = re.findall(r"[a-z0-9]+", line.lower())
    return any(hashlib.sha256(w.encode("utf8")).hexdigest() in NEVER_NAMED for w in words + [a + b for a, b in zip(words, words[1:])])


def allowed(path, globs):
    return any(fnmatch.fnmatch(path, g) for g in globs)


def git(*args):
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    return [x for x in r.stdout.splitlines() if x.strip()] if r.returncode == 0 else []


def check_file(rel, rules):
    """Return a list of (path, line number, rule, text) problems for one file."""
    path = ROOT / rel
    for ext, why in BLOCKED_TYPES.items():
        if rel.lower().endswith(ext):
            return [(rel, 0, f"blocked file type ({why})", "")]
    for ext, (why, ok) in LIMITED_TYPES.items():
        if rel.lower().endswith(ext) and not allowed(rel, ok):
            return [(rel, 0, f"file type not allowed here ({why})", "")]
    if not path.is_file():
        return []
    raw = path.read_bytes()
    if b"\0" in raw[:4096]:          # images and other binaries: type check only
        return []
    problems = []
    text = raw.decode("utf8", errors="ignore")
    for n, line in enumerate(text.splitlines(), 1):
        if ALLOW_MARK in line:
            continue
        for name, rx, ok in rules:
            if not allowed(rel, ok) and rx.search(line):
                problems.append((rel, n, name, line.strip()[:100]))
        if never_named(line):
            problems.append((rel, n, "name that stays out of Lacuna", ""))
    return problems


def targets(argv):
    if "--all" in argv:
        return git("ls-files", "--cached", "--others", "--exclude-standard")
    paths = [a for a in argv if not a.startswith("-")]
    if paths:
        return [Path(p).resolve().relative_to(ROOT).as_posix() for p in paths]
    return git("diff", "--cached", "--name-only", "--diff-filter=ACMR")


def main(argv):
    files = targets(argv)
    rules = compiled()
    problems = [p for f in files for p in check_file(f, rules)]
    for path, n, rule, text in problems:
        where = f"{path}:{n}" if n else path
        print(f"BLOCKED {where}  [{rule}]  {text}")
    if problems:
        print(f"\ncontent_check: {len(problems)} problem(s) in {len({p[0] for p in problems})} file(s). Nothing was committed.")
        print("Remove the material, or if a line is safe and must stay, end it with the allow marker.")
        return 1
    print(f"content_check: {len(files)} file(s) clean.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
