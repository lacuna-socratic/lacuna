#!/usr/bin/env python3
"""Search your notes in Sources/ and print only the best passages, each with the file and line it came from.

  python3 System/find.py "hyponatremia workup"
  python3 System/find.py "ectopic methotrexate" --in "OB-GYN" -n 5
  python3 System/find.py "MI | myocardial infarction | heart attack"

Notes are matched word for word, so an abbreviation won't find the spelled-out term. Give
other names after " | " and every name is searched in one run.

The tutor answers from what this prints and cites the file:line. When no name matches, it says
"not in your notes" instead of answering from memory, and logs the topic as a GAP.
"""
import math, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STOP = set("a an and are as at be by for from has have how in is it of on or that the to was what when which who why with "
           "vs versus next best step most likely do does should patient patients".split())
WORD = re.compile(r"[a-z0-9][a-z0-9+\-]*")


def words(text):
    return [w.strip("-") for w in WORD.findall(text.lower()) if w.strip("-") not in STOP and len(w.strip("-")) > 1]


def stem(w):
    for suf in ("ations", "ation", "ing", "ies", "es", "s"):
        if len(w) > len(suf) + 3 and w.endswith(suf):
            return w[: -len(suf)]
    return w


def passages(subject=None):
    """Yield (relative path, start line, heading, text) for every block of a note."""
    base = ROOT / "Sources"
    if not base.exists():
        return
    for p in sorted(base.rglob("*.md")):
        rel = p.relative_to(ROOT).as_posix()
        if subject and subject.lower() not in rel.lower():
            continue
        heading, block, start = p.stem, [], 1
        for n, line in enumerate(p.read_text(encoding="utf8", errors="ignore").splitlines(), 1):
            if line.startswith("#"):
                if block:
                    yield rel, start, heading, "\n".join(block)
                heading, block, start = line.lstrip("# ").strip(), [], n + 1
                continue
            if not line.strip() or len(block) >= 12:
                if block:
                    yield rel, start, heading, "\n".join(block)
                block, start = ([line] if line.strip() else []), n if line.strip() else n + 1
                continue
            if not block:
                start = n
            block.append(line)
        if block:
            yield rel, start, heading, "\n".join(block)


def search(query, subject=None, n=3):
    q = list(dict.fromkeys(stem(w) for w in words(query)))
    if not q:
        return []
    docs = []
    for rel, line, heading, text in passages(subject):
        terms = {stem(w) for w in words(text)}
        head = {stem(w) for w in words(heading + " " + Path(rel).stem)}
        docs.append((rel, line, heading, text, terms, head))
    df = {t: sum(1 for d in docs if t in d[4] or t in d[5]) for t in q}
    total = max(1, len(docs))
    hits = []
    for rel, line, heading, text, terms, head in docs:
        score, found = 0.0, 0
        for t in q:
            idf = math.log(1 + total / (1 + df[t]))
            if t in terms:
                score, found = score + idf, found + 1
            elif t in head:
                score, found = score + 0.8 * idf, found + 1
        if found:
            if query.lower() in text.lower():
                score *= 1.5
            hits.append(dict(path=rel, line=line, heading=heading, text=text, score=score, coverage=found / len(q)))
    hits.sort(key=lambda h: (-h["coverage"], -h["score"]))
    return hits[:n]


def names(query):
    """Split "MI | myocardial infarction" into the names to search for."""
    return [q.strip() for q in query.split("|") if q.strip()]


def search_any(query, subject=None, n=3):
    """Search each name in the query; keep the best passages across all of them."""
    best = {}
    for q in names(query):
        for h in search(q, subject, n):
            key = (h["path"], h["line"])
            if key not in best or (h["coverage"], h["score"]) > (best[key]["coverage"], best[key]["score"]):
                best[key] = h
    return sorted(best.values(), key=lambda h: (-h["coverage"], -h["score"]))[:n]


def covered(query):
    """True when your notes have a passage with most of the words of any name in the query: used to clear Notes gaps."""
    best = search_any(query, n=1)
    return bool(best) and best[0]["coverage"] >= 0.75


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    subject = argv[argv.index("--in") + 1] if "--in" in argv else None
    n = int(argv[argv.index("-n") + 1]) if "-n" in argv else 3
    skip = {i + 1 for i, a in enumerate(argv) if a in ("--in", "-n")} | {i for i, a in enumerate(argv) if a in ("--in", "-n")}
    query = " ".join(a for i, a in enumerate(argv) if i not in skip)
    hits = [h for h in search_any(query, subject, n) if h["coverage"] >= 0.5]
    if not hits:
        print(f'NOT IN YOUR NOTES: "{query}".')
        print(f"Say so plainly, teach from standard sources only if the user asks, and log:  GAP | {query}")
        return 1
    for h in hits:
        print(f"{h['path']}:{h['line']}  ({h['heading']})")
        for line in h["text"].splitlines():
            print("    " + line)
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
