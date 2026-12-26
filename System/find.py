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

Your own notes come first. Each folder in Sources/ sits in one of three layers, set under "layers" in
System/config.json: "own" (your outlines and notes) first, then practice forms, misses, pattern guides and
any folder not listed, then "reference" (raw books and premade decks) last. Layers only change the order
among passages that match equally well: every note is still searched, so a fact that is only in a book
still turns up, and what counts as a gap doesn't change. A folder counts when its name, or a whole word
in it, is on a list: "Psych Outlines" is "own".

The tutor answers from what this prints and cites the file:line. When no name matches, it says
"not in your notes" instead of answering from memory, and logs the topic as a GAP.
"""
import collections, functools, hashlib, json, math, os, re, sys, zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vault import ROOT  # noqa: E402  the vault: this folder's parent, or with the plugin the folder you're in
SYNONYM_FILES = (ROOT / "System" / "synonyms.txt",)
CONFIG = ROOT / "System" / "config.json"
INDEX = ROOT / "System" / ".search-index"     # what each note's words come down to, so a search needn't work it out again. Safe to delete
# Folder names for each layer. Setup copies these into config.json, where the student can add their own.
DEFAULT_LAYERS = {
    "own": ["outline", "outlines", "my notes", "my outlines", "own notes"],
    "middle": ["forms", "practice", "practice exams", "self-assessments", "misses", "incorrects",
               "pattern", "patterns", "pattern guides", "chat notes"],
    "reference": ["reference", "references", "books", "book", "textbooks", "review books", "raw",
                  "decks", "deck", "flashcards", "premade decks"],
}
LAYER_RANK = {"own": 0, "middle": 1, "reference": 2}
LAYER_TAG = {"own": "  [your notes]", "middle": "", "reference": "  [reference]"}
PAGE = re.compile(r"^<!-- page (\d+) -->$")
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
        if "-" in w:
            w = w.strip("-")
            joined = PREFIX.match(w)
            out += [joined.group(1) + joined.group(2)] if joined else w.split("-")
        else:
            out.append(w)
    return [w for w in out if w]


def words(text):
    return [w for w in normalize(text) if w not in STOP and len(w) > 1]


@functools.lru_cache(maxsize=None)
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


@functools.lru_cache(maxsize=None)
def title_key(heading, rel):
    """The stems in a passage's heading and its note's name. Many passages share one heading."""
    return frozenset(key(heading + " " + Path(rel).stem))


def is_abbreviation(name):
    name = name.strip()
    return bool(re.fullmatch(r"[A-Z][A-Za-z0-9]*[A-Z0-9]s?", name)) and sum(c.isupper() for c in name) >= 2


def notes(subject=None):
    base = ROOT / "Sources"
    if not base.exists():
        return
    texts = _cache.setdefault("texts", {})
    for p in sorted(base.rglob("*.md")):
        rel = p.relative_to(ROOT).as_posix()
        if subject and subject.lower() not in rel.lower():
            continue
        if rel not in texts:                         # each note is read once per run
            try:
                texts[rel] = p.read_text(encoding="utf8", errors="ignore")
            except OSError:                          # one bad file mustn't stop the search
                if p.is_dir():
                    continue                         # a folder called "x.md": the notes in it are read
                texts[rel] = None
        if texts[rel] is not None:
            yield rel, texts[rel]


def unreadable():
    """Notes that can't be opened: locked, or a link to a file that's gone."""
    for _ in notes():
        pass
    return [rel for rel, text in _cache.get("texts", {}).items() if text is None]


def fingerprint(text):
    return hashlib.sha256(text.encode("utf8", "surrogatepass")).hexdigest()[:32]


def ready_notes(blocks, subject=None):
    """{note's path: [the names it spells out, the stems of each passage]}, for {note's path: the text of each passage}.
    Kept in INDEX by what a note says, not by its name or date, so an old answer is never used for a changed note. The file
    is only for speed: if it's missing, broken, or from another version of this script, it is made again."""
    if "index file" not in _cache:
        rules, found = fingerprint(Path(__file__).read_text(encoding="utf8")), {}
        try:
            made = json.loads(zlib.decompress(INDEX.read_bytes()))
            found = made["notes"] if made["rules"] == rules and isinstance(made["notes"], dict) else {}
        except (OSError, ValueError, KeyError, TypeError, RecursionError, MemoryError, zlib.error):
            pass
        _cache["index file"] = rules, found
    rules, found = _cache["index file"]
    spelled = _cache.setdefault("spelled", {})
    out, keep, new = {}, {}, False
    for rel, texts in blocks.items():
        whole = _cache["texts"][rel]
        k = fingerprint(whole)
        if not usable(found.get(k), len(texts)):
            found[k], new = [list(spelled_out(whole)), [" ".join(["", *sorted({stem(w) for w in words(t)}), ""]) for t in texts]], True
        out[rel] = keep[k] = found[k]
        spelled[rel] = found[k][0]
    gone = not subject and len(keep) < len(found)        # after a look at every note, what's left over is from old ones
    if gone:
        _cache["index file"] = rules, keep
    if new or gone:
        save_index(dict(rules=rules, notes=keep if gone else found))
    return out


def usable(note, passages):
    """Whether what the index holds for one note has the right form."""
    if not isinstance(note, list) or len(note) != 2 or not all(isinstance(x, list) for x in note) or len(note[1]) != passages:
        return False
    return all(isinstance(x, list) and len(x) == 2 and all(isinstance(y, str) for y in x) for x in note[0]) and all(isinstance(x, str) for x in note[1])


def save_index(made):
    """Written beside the old one, then swapped in, so a search running at the same time never reads half a file."""
    part = INDEX.with_name(f"{INDEX.name}-{os.getpid()}")
    try:
        if CONFIG.exists():                              # only in a folder that's set up as a vault
            with open(os.open(part, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "wb") as f:     # it holds the words of their notes
                f.write(zlib.compress(json.dumps(made, separators=(",", ":")).encode("ascii"), 1))
            os.replace(part, INDEX)
    except OSError:
        try:
            part.unlink()
        except OSError:
            pass


def layers():
    """{layer: [folder names]} from config.json, or the defaults for a vault set up before layers existed."""
    try:
        found = json.loads(CONFIG.read_text(encoding="utf-8-sig")).get("layers")
    except (OSError, ValueError, AttributeError):
        found = None
    if not isinstance(found, dict):
        return DEFAULT_LAYERS
    return {k: [str(n) for n in found.get(k, []) if str(n).strip()] for k in LAYER_RANK}


def layer_of(rel, table=None):
    """The layer of a note, from its folders below Sources/. The deepest folder that matches wins; none is "middle"."""
    table = layers() if table is None else table
    for folder in reversed(Path(rel).parts[1:-1]):   # skip "Sources" and the file name
        name = " ".join(normalize(folder))
        for layer in ("own", "reference", "middle"):
            for listed in table.get(layer, []):
                want = " ".join(normalize(listed))
                if want and re.search(r"(^| )" + re.escape(want) + r"( |$)", name):
                    return layer
    return "middle"


def passages(subject=None):
    """Yield (relative path, start line, heading, text, page) for every block of a note. Page is None
    unless the note came from a PDF, whose pages ingest.py marks with a <!-- page N --> line."""
    for rel, text in notes(subject):
        heading, block, start, page, block_page = Path(rel).stem, [], 1, None, None
        for n, line in enumerate(text.splitlines(), 1):
            m = "<!--" in line and PAGE.match(line.strip())
            if m:                                    # a page marker is never part of a passage
                page = int(m.group(1))
                if not block:
                    start = n + 1
                continue
            if line.startswith("#"):
                if block:
                    yield rel, start, heading, "\n".join(block), block_page
                heading, block, start = line.lstrip("# ").strip(), [], n + 1
                continue
            if not line.strip() or len(block) >= 12:
                if block:
                    yield rel, start, heading, "\n".join(block), block_page
                block, start = ([line] if line.strip() else []), n if line.strip() else n + 1
                block_page = page
                continue
            if not block:
                start, block_page = n, page
            block.append(line)
        if block:
            yield rel, start, heading, "\n".join(block), block_page


# ---------------------------------------------------------------- other names

LONG_SHORT = re.compile(r"([A-Za-z][\w'-]*(?: [\w'-]+){0,8})\s+\(([A-Z][A-Za-z0-9]{1,7})\)")
IN_BRACKETS = re.compile(r"\s\([A-Z][A-Za-z0-9]{1,7}\)")


def before_brackets(text):
    """Every LONG_SHORT match, in order. Looks only at the line leading up to each "(DKA)", because trying
    the pattern at every word of a long note is slow."""
    end = 0
    for b in IN_BRACKETS.finditer(text):
        last = b.start()
        while last > end and text[last].isspace():
            last -= 1
        m = LONG_SHORT.search(text, max(end, text.rfind("\n", end, last + 1) + 1), b.end())
        end = b.end()                                    # a term can't reach back past a bracket, so never look there again
        if m:
            yield m


def spelled_out(text):
    """(abbreviation, full term) pairs a note defines itself: "diabetic ketoacidosis (DKA)" or "DKA (diabetic ketoacidosis)"."""
    text = re.sub(r"[*_`]", "", text)
    for m in before_brackets(text):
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
        documents()                                      # every note, from the index where it can be
        for rel, _ in notes():
            for short, long in _cache["spelled"].get(rel, ()):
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


def by_first_word(groups):
    """(the names a search never adds, {first stem of a name: [(its stems, the name, its group)]})."""
    index = {}
    for g in groups:
        for n in g:
            k = key(n)
            if k:
                index.setdefault(k[0], []).append((k, n, g))
    return ambiguous(groups), index


def expand(name, groups=None):
    """Split one typed name into parts, giving each known name every other name of its topic.
    "MI management" gives [["MI", "myocardial infarction", "heart attack"], ["management"]]."""
    if groups is None:
        if "names" not in _cache:                    # the same for every search, so it's worked out once
            _cache["names"] = by_first_word(name_groups())
        skip, index = _cache["names"]
    else:
        skip, index = by_first_word(groups)
    typed = []   # (stem, word as typed) for each word the search uses
    for w in re.findall(r"[A-Za-z0-9][\w'\u2019+\-]*", name):
        typed += [(stem(part), w) for part in words(w)]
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
    """Every passage: (path, line, heading, text, its stems with a space around each, the stems of its heading and note, layer, page)."""
    k = ("docs", (subject or "").lower())
    if k not in _cache:
        table, blocks, out = layers(), {rel: [] for rel, _ in notes(subject)}, []
        for p in passages(subject):
            blocks[p[0]].append(p)
        ready = ready_notes({rel: [p[3] for p in ps] for rel, ps in blocks.items()}, subject)
        for rel, ps in blocks.items():
            layer = layer_of(rel, table)
            out += [(rel, line, heading, text, stems, title_key(heading, rel), layer, page)
                    for (_, line, heading, text, page), stems in zip(ps, ready[rel][1])]
        _cache[k] = out
    return _cache[k]


def part_keys(name):
    """One typed name as the stems to look for: a list of parts, each a list of the names that part goes by."""
    return [p for p in ([key(a) for a in part if key(a)] for part in expand(name)) if p]


def holding(parts, need=1.0):
    """(passages, the numbers of those holding at least this share of the parts, under any of their names)."""
    if not parts:
        return [], []
    docs = documents()
    if "index" not in _cache:                            # {stem: the passages it's in}, worked out once
        index = _cache["index"] = collections.defaultdict(set)
        for i, d in enumerate(docs):
            for t in d[5].union(d[4].split()):
                index[t].add(i)
    index = _cache["index"]
    n = collections.Counter()
    for p in parts:
        n.update(set().union(*(set.intersection(*(index.get(t, set()) for t in k)) for k in p)))
    return docs, [i for i, c in n.items() if c / len(parts) >= need]


def search(query, subject=None, n=3):
    """Rank passages for one typed name. A part counts as found when any of its names is in the passage."""
    expanded = expand(query)
    parts = [p for p in ([key(a) for a in part if key(a)] for part in expanded) if p]
    if not parts:
        return []
    docs = documents(subject)
    total = max(1, len(docs))
    body, near, idf = {}, {}, {}                         # for each stem: the passages with it, those with it only in a heading
    for t in {t for p in parts for k in p for t in k}:
        spaced = f" {t} "
        body[t] = {i for i, d in enumerate(docs) if spaced in d[4]}
        near[t] = {i for i, d in enumerate(docs) if t in d[5]} - body[t]
        idf[t] = math.log(1 + total / (1 + len(body[t]) + len(near[t])))
    there = [[(k, set.intersection(*(body[t] | near[t] for t in k))) for k in p] for p in parts]
    phrases = [query.lower()] + [a.lower() for part in expanded for a in part[1:] if " " in a]
    hits = []
    for i in sorted(set().union(*(have for p in there for _, have in p))):
        rel, line, heading, text, _, _, layer, page = docs[i]
        score, found = 0.0, 0
        for p in there:
            best = 0.0
            for k, have in p:
                if i in have:
                    s = 0.0
                    for t in k:
                        s += idf[t] if i in body[t] else 0.8 * idf[t]
                    best = max(best, s)
            if best:
                score, found = score + best, found + 1
        if found:
            if any(ph in text.lower() for ph in phrases):
                score *= 1.5
            hits.append(dict(path=rel, line=line, heading=heading, text=text, score=score, coverage=found / len(parts),
                             layer=layer, page=page))
    hits.sort(key=order)
    return hits if n is None else hits[:n]


def order(h):
    """Best match first. How many of the query's parts a passage has always comes first, so the layer can
    only reorder passages that match equally well: your outline before a book, never a worse match before a better one."""
    return (-h["coverage"], LAYER_RANK.get(h.get("layer"), 1), -h["score"])


def search_any(query, subject=None, n=3):
    """Search each name in the query; keep the best passages across all of them. n=None keeps every match."""
    best = {}
    for q in names(query):
        for h in search(q, subject, None):
            k = (h["path"], h["line"])
            if k not in best or (h["coverage"], h["score"]) > (best[k]["coverage"], best[k]["score"]):
                best[k] = h
    hits = sorted(best.values(), key=order)
    return hits if n is None else hits[:n]


def covered(query):
    """True when your notes have a passage with most of the words of any name in the query: used to clear Notes gaps."""
    return any(holding(part_keys(q), 0.75)[1] for q in names(query))


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    subject = argv[argv.index("--in") + 1] if "--in" in argv else None
    n = int(argv[argv.index("-n") + 1]) if "-n" in argv else 3
    skip = {i + 1 for i, a in enumerate(argv) if a in ("--in", "-n")} | {i for i, a in enumerate(argv) if a in ("--in", "-n")}
    query = " ".join(a for i, a in enumerate(argv) if i not in skip)
    also = also_searched(query)
    every = [h for h in search_any(query, subject, None) if h["coverage"] >= 0.5]
    hits = every[:n]
    if not hits:
        print(f'NOT IN YOUR NOTES: "{query}"' + (f" (also searched: {', '.join(also)})" if also else "") + ".")
        print(f"Say so plainly, teach it from standard sources marked as such, and log:  GAP | {' | '.join(names(query) + also)}")
        return 1
    if also:
        print("Also searched: " + ", ".join(also) + "\n")
    for h in hits:
        page = f", p. {h['page']}" if h.get("page") else ""
        print(f"{h['path']}:{h['line']}  ({h['heading']}{page}){LAYER_TAG.get(h['layer'], '')}")
        for line in h["text"].splitlines():
            print("    " + line)
        print()
    # The layers put your own notes first. So that nothing is missed, name the best match from each
    # other layer that the passages above left out.
    shown = {h["layer"] for h in hits}
    more = []
    for h in every[n:]:
        if h["layer"] not in shown:
            shown.add(h["layer"])
            more.append(h)
    if more:
        print("Also matches: " + "; ".join(f"{h['path']}:{h['line']} ({h['heading']}){LAYER_TAG.get(h['layer'], '')}" for h in more))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
