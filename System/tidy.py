#!/usr/bin/env python3
"""Housekeeping with no AI. Finds what makes search return the same thing twice, and safe leftovers.

  python3 System/tidy.py          remove empty folders, write System/tidy-report.md
  python3 System/tidy.py check    only report, change nothing

What it can't judge (two notes with the same name, leftover download names) goes in the report,
for your AI to settle with the lacuna-tidy skill. It never deletes or edits a note.
"""
import collections, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vault import ROOT  # noqa: E402  the vault: this folder's parent, or with the plugin the folder you're in
KEEP = ROOT / "System/tidy-keep.txt"
LEFTOVER = re.compile(r"(\s\(\d+\)|_\d+|\s-\s?copy|\scopy(\s\d+)?)$", re.I)


def report():
    src = ROOT / "Sources"
    notes = sorted(src.rglob("*.md")) if src.exists() else []
    keep = set(KEEP.read_text(encoding="utf8").splitlines()) if KEEP.exists() else set()
    items = []
    by = collections.defaultdict(list)
    for p in notes:
        by[LEFTOVER.sub("", p.stem).lower()].append(p.relative_to(ROOT).as_posix())
    for stem, paths in sorted(by.items()):
        if len(paths) > 1:
            items.append("Same name, maybe the same material: " + " and ".join(paths))
    for p in notes:
        if LEFTOVER.search(p.stem):
            items.append(f"Leftover download name: {p.relative_to(ROOT).as_posix()}")
    return [i for i in items if i not in keep]


def empty_dirs():
    out = []
    for base in (ROOT / "Sources", ROOT / "Inbox"):
        if base.exists():
            for d in sorted(base.rglob("*"), key=lambda d: -len(d.parts)):
                if d.is_dir() and not any(x for x in d.iterdir() if x.name != ".DS_Store"):
                    out.append(d)
    return out


def main(argv):
    items = report()
    check = argv[:1] == ["check"]
    if not check:
        cfg_subjects = set()
        try:
            import json
            cfg_subjects = set(json.loads((ROOT / "System/config.json").read_text(encoding="utf8"))["subjects"])
        except (OSError, ValueError, KeyError):
            pass
        for d in empty_dirs():
            if d.parent == ROOT / "Sources" and d.name in cfg_subjects:
                continue                     # keep the subject folders setup made
            for x in d.iterdir():
                x.unlink()
            d.rmdir()
        text = "# Housekeeping\n\nYour AI settles these with the lacuna-tidy skill. This file rebuilds itself.\n\n" + "".join(f"- {i}\n" for i in items)
        (ROOT / "System/tidy-report.md").write_text(text, encoding="utf8")
    for i in items:
        print("-", i)
    print(f"{len(items)} housekeeping item(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
