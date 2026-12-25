#!/usr/bin/env python3
"""Housekeeping with no AI. Finds what makes search return the same thing twice, and safe leftovers.

  python3 System/tidy.py          remove empty folders, write System/tidy-report.md
  python3 System/tidy.py check    only report, change nothing

What it can't judge (exact copies, two notes with the same name, leftover download names, one topic logged
under two codes) goes in the report, for your AI to settle with the lacuna-tidy skill. It never deletes or edits a note.
"""
import collections, hashlib, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vault  # noqa: E402
from vault import ROOT  # noqa: E402  the vault: this folder's parent, or with the plugin the folder you're in
KEEP = ROOT / "System/tidy-keep.txt"
LEFTOVER = re.compile(r"(\s\(\d+\)|_\d+|\s-\s?copy|\scopy(\s\d+)?)$", re.I)


def report():
    src = ROOT / "Sources"
    notes = sorted(p for p in src.rglob("*.md") if p.is_file()) if src.exists() else []
    keep = set(KEEP.read_text(encoding="utf8").splitlines()) if KEEP.exists() else set()
    items, copies = [], collections.defaultdict(list)
    for p in notes:
        try:
            copies[hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n").strip()).hexdigest()].append(p.relative_to(ROOT).as_posix())
        except OSError:                                  # a locked note: lacuna.py reports it
            continue
    same = [paths for paths in copies.values() if len(paths) > 1]
    items += ["Exact copies: " + " and ".join(paths) for paths in same]
    by = collections.defaultdict(list)
    for p in notes:
        by[LEFTOVER.sub("", p.stem).lower()].append(p.relative_to(ROOT).as_posix())
    for stem, paths in sorted(by.items()):
        if len(paths) > 1 and not any(set(paths) <= set(x) for x in same):
            items.append("Same name, maybe the same material: " + " and ".join(paths))
    for p in notes:
        if LEFTOVER.search(p.stem):
            items.append(f"Leftover download name: {p.relative_to(ROOT).as_posix()}")
    items += [f"Maybe one topic under two codes: {a} and {b}" for a, b in twin_codes()]
    return [i for i in items if i not in keep]


def topic_key(code):
    """The same key for "mi-workup", "workup-mi" and "myocardial-infarction-workup", if the notes spell MI out."""
    import find
    return frozenset(min(find.key(name) for name in part if find.key(name)) for part in find.expand(code.replace("-", " ")) if any(find.key(n) for n in part))


def twin_codes():
    """Pairs of topic codes in the record that read as the same topic."""
    import lacuna
    cfg = lacuna.load_cfg()
    if cfg is None:
        return []
    first, out, R = {}, [], lacuna.read(cfg)
    for code in dict.fromkeys(r["concept"] for r in R.misses):
        k = topic_key(code)
        if k and k in first and frozenset((code, first[k])) not in R.different:
            out.append((first[k], code))
        first.setdefault(k, code)
    return out


def empty_dirs():
    out = []
    for base in (ROOT / "Sources", ROOT / "Inbox"):
        if base.exists():
            for d in sorted(base.rglob("*"), key=lambda d: -len(d.parts)):
                if d.is_dir() and not any(x for x in d.iterdir() if x.name != ".DS_Store"):
                    out.append(d)
    return out


def main(argv):
    if vault.not_a_vault():
        print(vault.not_a_vault())
        return 1
    items = report()
    check = argv[:1] == ["check"]
    if not check:
        for d in empty_dirs():               # a subject or kind folder comes back with its next note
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
