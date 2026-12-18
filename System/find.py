#!/usr/bin/env python3
"""Search your notes in Sources/ and print only the best passages, each with the file and line it came from.

  python3 System/find.py "hyponatremia workup"
  python3 System/find.py "ectopic methotrexate" --in "OB-GYN" -n 5
  python3 System/find.py "MI management"

Every topic is searched under all its names at once: "MI" also searches "myocardial infarction" and
"heart attack", and the other way round. The other names come from two places:
  - abbreviations your notes spell out themselves, like "diabetic ketoacidosis (DKA)"
  - System/synonyms.txt, your own list, if you have one. Lacuna doesn't ship one: your AI starts it
    when a search misses a note written under another name. One topic per line, names split by " | ":
        MI | myocardial infarction | heart attack
    Updates never touch it.
The names it added are printed on an "Also searched:" line. Plurals ("SSRIs"), apostrophes ("Ringer's")
and prefixes written both ways ("non-sustained", "nonsustained") match too. A name none of these know
can still be added by hand after " | ": "MI | coronary thrombosis".

The tutor answers from what this prints and cites the file:line. When no name matches, it says
"not in your notes" instead of answering from memory, and logs the topic as a GAP.
"""
import math, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SYNONYM_FILES = (ROOT / "System" / "synonyms.txt",)
STOP = set("a an and are as at be by for from has have how in is it of on or that the to was what when which who why with "
           "vs versus next best step most likely do does should patient patients".split())
WORD = re.compile(r"[a-z0-9][a-z0-9+\-]*")
# Prefixes often written with or without a hyphen: "non-sustained" and "nonsustained" read the same.
PREFIX = re.compile(r"^(non|post|pre|anti|intra|extra|peri|trans|multi|pseudo|para|hyper|hypo|sub|semi|co|re)-([a-z]{3,})$")
# Abbreviations that are also everyday words. Typed in lowercase they stay ordinary words, and a search
# never adds them on its own, since a note's "all" or "as" can't be told from "ALL" or "AS".
EVERYDAY = set("""
    all as us is it in on or at be do go no so to up we an am by if of me my he
    can cap pad map ace aid art arm ear gap man pan pet red sad tag tap ten tin use ice net fat
    may end one out put set lab low new old own per via way wet top ion ash tea vas sob peg cord
    fast shock crash mono cox gas ret ripe
""".split())


def normalize(text):
    """Lowercase words, with "Ringer's" read as "ringers" and "non-sustained" as "nonsustained"."""
    text = re.sub(r"['\u2019]s\b", "s", text.lower())
    out = []
    for w in WORD.findall(text):
        w = w.strip("-")
        if "-" in w:
            joined = PREFIX.match(w)
            out += [joined.group(1) + joined.group(2)] if joined else w.split("-")
        else:
            out.append(w)
    return [w for w in out if w]


def words(text):
    return [w for w in normalize(text) if w not in STOP and len(w) > 1]


def stem(w):
    for suf in ("ations", "ation", "ing", "ies", "es", "s"):
        if len(w) > len(suf) + 3 and w.endswith(suf):
            return w[: -len(suf)]
    if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
        return w[:-1]   # SSRIs, NSAIDs
    return w


def key(name):
    """A name as the tuple of stems it matches on: "SSRIs" and "SSRI" share one key."""
    return tuple(stem(w) for w in words(name))


def is_abbreviation(name):
    name = name.strip()
    return bool(re.fullmatch(r"[A-Z][A-Za-z0-9]*[A-Z0-9]s?", name)) and sum(c.isupper() for c in name) >= 2


def notes(subject=None):
    base = ROOT / "Sources"
    if not base.exists():
        return
    for p in sorted(base.rglob("*.md")):
        rel = p.relative_to(ROOT).as_posix()
        if subject and subject.lower() not in rel.lower():
            continue
        yield rel, p.read_text(encoding="utf8", errors="ignore")


def passages(subject=None):
    """Yield (relative path, start line, heading, text) for every block of a note."""
    for rel, text in notes(subject):
        heading, block, start = Path(rel).stem, [], 1
        for n, line in enumerate(text.splitlines(), 1):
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


# ---------------------------------------------------------------- other names

def spelled_out(text):
    """(abbreviation, full term) pairs a note defines itself: "diabetic ketoacidosis (DKA)" or "DKA (diabetic ketoacidosis)"."""
    text = re.sub(r"[*_`]", "", text)
    for m in re.finditer(r"([A-Za-z][\w'-]*(?: [\w'-]+){0,8})\s+\(([A-Z][A-Za-z0-9]{1,7})\)", text):
        long = full_term(m.group(2), m.group(1).split())
        if long:
            yield m.group(2), long
    for m in re.finditer(r"\b([A-Z][A-Za-z0-9]{1,7})\s+\(([A-Za-z][\w' -]{3,80}?)[,;)]", text):
        long = full_term(m.group(1), m.group(2).split())
        if long and long.split()[0] == m.group(2).split()[0].lower():
            yield m.group(1), long


def full_term(short, ws):
    """The words ending the phrase whose initials spell the abbreviation, or None.
    "a patient in diabetic ketoacidosis" with "DKA" gives "diabetic ketoacidosis"."""
    if not is_abbreviation(short):
        return None
    letters = (short[:-1] if short.endswith("s") else short).lower()
    best, best_hits = None, 0
    for k in range(1, min(len(ws), len(letters) + 3) + 1):
        text = " ".join(ws[-k:]).lower()
        if text[:1] != letters[0] or re.search(r"\d", text):
            continue
        i = 0
        for c in text:
            if i < len(letters) and c == letters[i]:
                i += 1
        if i < len(letters):
            continue
        hits, j = 0, 0
        for w in re.split(r"[ -]", text):
            if j < len(letters) and w[:1] == letters[j]:
                hits, j = hits + 1, j + 1
        if hits > best_hits:
            best, best_hits = text, hits
    return best if best and best_hits >= min(2, len(letters)) else None


def read_lists():
    groups = []
    for f in SYNONYM_FILES:
        if not f.exists():
            continue
        for line in f.read_text(encoding="utf8", errors="ignore").splitlines():
            found = [n.strip() for n in line.split("|") if n.strip()]
            if not line.lstrip().startswith("#") and len(found) > 1:
                groups.append(found)
    return groups


_cache = {}


def name_groups():
    """Every set of names for one topic: System/synonyms.txt, then what the notes spell out."""
    if "groups" not in _cache:
        groups = read_lists()
        known = {(key(a), key(b)) for g in groups for a in g for b in g if is_abbreviation(a)}
        learned = {}
        for _, text in notes():
            for short, long in spelled_out(text):
                k = key(long)
                if not k or (key(short), k) in known:
                    continue
                # One group per meaning: "lymphoblastic" and "lymphocytic" leukemia share one; two meanings of RA don't.
                g = learned.setdefault((key(short), k[0], k[-1]), [short])
                if all(key(n) != k for n in g):
                    g.append(long)
        _cache["groups"] = groups + list(learned.values())
    return _cache["groups"]


def ambiguous(groups):
    """Abbreviations a search never adds on its own: everyday words, and ones with two meanings (MS)."""
    seen = {}
    for i, g in enumerate(groups):
        for n in g:
            if is_abbreviation(n):
                seen.setdefault(key(n), set()).add(i)
    return {k for k, gs in seen.items() if len(gs) > 1 or " ".join(k) in EVERYDAY}


def expand(name, groups=None):
    """Split one typed name into parts, giving each known name every other name of its topic.
    "MI management" gives [["MI", "myocardial infarction", "heart attack"], ["management"]]."""
    groups = name_groups() if groups is None else groups
    skip = ambiguous(groups)
    typed = []   # (stem, word as typed) for each word the search uses
    for w in re.findall(r"[A-Za-z0-9][\w'\u2019+\-]*", name):
        typed += [(stem(part), w) for part in words(w)]
    index = {}
    for g in groups:
        for n in g:
            k = key(n)
            if k:
                index.setdefault(k[0], []).append((k, n, g))
    parts, i = [], 0
    while i < len(typed):
        best, alts = 0, []
        for k, n, g in index.get(typed[i][0], []):
            if len(k) < best or tuple(s for s, _ in typed[i:i + len(k)]) != k:
                continue
            # "all" typed in lowercase is the word, not acute lymphoblastic leukemia.
            if is_abbreviation(n) and " ".join(k) in EVERYDAY and not typed[i][1].isupper():
                continue
            if len(k) > best:
                best, alts = len(k), []
            alts += [a for a in g if a not in alts]
        if best:
            span = typed[i:i + best]
            here = " ".join(dict.fromkeys(w for _, w in span))
            here_key = tuple(s for s, _ in span)
            parts.append([here] + [a for a in alts if key(a) != here_key and not (is_abbreviation(a) and key(a) in skip)])
            i += best
        else:
            parts.append([typed[i][1]])
            i += 1
    return parts


def names(query):
    """Split "MI | myocardial infarction" into the names to search for."""
    return [q.strip() for q in query.split("|") if q.strip()]


def also_searched(query):
    """The names the search added to what was typed, in order."""
    typed = {key(q) for q in names(query)}
    out = []
    for q in names(query):
        for part in expand(q):
            out += [a for a in part[1:] if key(a) not in typed and a not in out]
    return out


# ---------------------------------------------------------------- searching

def documents(subject=None):
    k = ("docs", (subject or "").lower())
    if k not in _cache:
        _cache[k] = [(rel, line, heading, text, {stem(w) for w in words(text)},
                      {stem(w) for w in words(heading + " " + Path(rel).stem)})
                     for rel, line, heading, text in passages(subject)]
    return _cache[k]


def search(query, subject=None, n=3):
    """Rank passages for one typed name. A part counts as found when any of its names is in the passage."""
    expanded = expand(query)
    parts = [p for p in ([key(a) for a in part if key(a)] for part in expanded) if p]
    if not parts:
        return []
    docs = documents(subject)
    total = max(1, len(docs))
    df = {}
    for t in {t for p in parts for k in p for t in k}:
        df[t] = sum(1 for d in docs if t in d[4] or t in d[5])
    phrases = [query.lower()] + [a.lower() for part in expanded for a in part[1:] if " " in a]
    hits = []
    for rel, line, heading, text, terms, head in docs:
        score, found = 0.0, 0
        for p in parts:
            best = 0.0
            for k in p:
                s = 0.0
                for t in k:
                    idf = math.log(1 + total / (1 + df[t]))
                    if t in terms:
                        s += idf
                    elif t in head:
                        s += 0.8 * idf
                    else:
                        s = 0.0
                        break
                best = max(best, s)
            if best:
                score, found = score + best, found + 1
        if found:
            if any(ph in text.lower() for ph in phrases):
                score *= 1.5
            hits.append(dict(path=rel, line=line, heading=heading, text=text, score=score, coverage=found / len(parts)))
    hits.sort(key=lambda h: (-h["coverage"], -h["score"]))
    return hits[:n]


def search_any(query, subject=None, n=3):
    """Search each name in the query; keep the best passages across all of them."""
    best = {}
    for q in names(query):
        for h in search(q, subject, n):
            k = (h["path"], h["line"])
            if k not in best or (h["coverage"], h["score"]) > (best[k]["coverage"], best[k]["score"]):
                best[k] = h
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
    also = also_searched(query)
    hits = [h for h in search_any(query, subject, n) if h["coverage"] >= 0.5]
    if not hits:
        print(f'NOT IN YOUR NOTES: "{query}"' + (f" (also searched: {', '.join(also)})" if also else "") + ".")
        print(f"Say so plainly, teach from standard sources only if the user asks, and log:  GAP | {' | '.join(names(query) + also)}")
        return 1
    if also:
        print("Also searched: " + ", ".join(also) + "\n")
    for h in hits:
        print(f"{h['path']}:{h['line']}  ({h['heading']})")
        for line in h["text"].splitlines():
            print("    " + line)
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
