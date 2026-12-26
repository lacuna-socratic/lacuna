"""Reads the text of a PDF, with raised numbers kept apart: a raised 9 after 10 reads 10^9 and not 109. System/ingest.py uses it.

A PDF has no "raised" setting. It only says where each piece of text sits and how big it is, and the readers join the pieces
into 109. So this asks the reader for the places too: `pdftotext` (Poppler) if the computer has it, else the `pypdf` package.
A piece counts as raised when it stands right behind bigger text and higher on the page, and holds a digit or a sign.
Lowered text stays in line: H2O. A number is changed only where its place in the text is certain. The rest are returned as
unsure, for the student to look at.
"""
import collections, functools, html, importlib.util, re, shutil, statistics, subprocess

from formats import DOWN, UP, settle

WORD = re.compile(r'<page |<word xMin="([-\d.]+)" yMin="([-\d.]+)" xMax="([-\d.]+)" yMax="([-\d.]+)">(.*?)</word>', re.S)
SMALLEST, BIGGEST = 0.45, 0.92       # how big raised text is, beside the text it follows. Smaller is a word after a drop cap
HALF = re.compile(r"\d+\s*[/\u2044]\s*\d+")        # raised as a whole it's 1\u00bd far more often than a power


def read(path, raised=True):
    """([the text of each page], [(page, a number that couldn't be placed)]), or None when no reader is on the computer.
    With raised=False, as v0.7.1 and earlier read it."""
    if shutil.which("pdftotext") and not (raised and not gives_places() and has_pypdf()):
        text = poppler(path, "-layout")
        if text.strip():
            pages = text.split("\f")
            if not pages[-1].strip():
                pages.pop()
            return with_places(pages, poppler(path, "-bbox")) if raised else (pages, [])
    try:
        import pypdf
    except ImportError:
        return None
    pages, unsure = [], []
    for n, page in enumerate(pypdf.PdfReader(str(path)).pages, 1):
        text, odd = by_piece(page) if raised else (page.extract_text() or "", [])
        pages.append(text)
        unsure += [(n, x) for x in odd]
    return pages, unsure


@functools.lru_cache(maxsize=None)
def gives_places():
    """Whether this computer's pdftotext can say where words sit. Poppler's can. The one Git for Windows brings can't."""
    r = subprocess.run(["pdftotext", "-h"], capture_output=True, text=True, encoding="utf8", errors="replace")
    return "-bbox" in r.stdout + r.stderr


def has_pypdf():
    try:
        return importlib.util.find_spec("pypdf") is not None
    except ValueError:
        return False


def blind():
    """Whether raised numbers can't be told at all here."""
    return bool(shutil.which("pdftotext")) and not gives_places() and not has_pypdf()


def poppler(path, how):
    r = subprocess.run(["pdftotext", how, "-enc", "UTF-8", str(path), "-"], capture_output=True, text=True, encoding="utf8", errors="replace")
    return r.stdout if r.returncode == 0 else ""


def counts(text):
    """Whether raised text matters: a digit or a sign. The "st" of 1st doesn't."""
    return bool(re.search(r"[\d+\-\u2212\u2013]", text))


def that_count(texts, up):
    """Which raised pieces to mark. A raised number can come in pieces (-, 0, ., 5), so a run of them counts as a whole."""
    out, i = list(up), 0
    while i < len(up):
        end = i
        while end < len(up) and up[end]:
            end += 1
        if end > i and not counts("".join(texts[i:end])):
            out[i:end] = [False] * (end - i)
        i = max(end, i + 1)
    return out


def not_halves(texts, up):
    """(which raised pieces are left to mark, {where a raised fraction starts: its text}): 1 with a raised 1/2 could be 1\u00bd
    or a power. The fraction can come in pieces."""
    left, half, i = list(up), {}, 0
    while i < len(up):
        end = i
        while end < len(up) and up[end]:
            end += 1
        said = "".join(texts[i:end]).strip()
        if HALF.fullmatch(said):
            left[i:end], half[i] = [False] * (end - i), said
        i = max(end, i + 1)
    return left, half


def fraction(texts, small, up):
    """Whether raised text is the top of a fraction set small, like the 1 of 1/2, and not a power: a slash comes next, then small text that isn't raised."""
    texts = [t.strip() for t in texts]
    if texts[0][-1:] in ("/", "\u2044"):
        return True
    if len(texts) < 2 or texts[1][:1] not in ("/", "\u2044"):
        return False
    return small[1] and texts[1][1:2].isdigit() or len(texts) > 2 and len(texts[1]) == 1 and small[2] and not up[2]


# ---------------------------------------------------------------- with pdftotext

def with_places(pages, places):
    """Put the raised numbers into the text of each page, from the place of every word on it."""
    found, now = [], None
    for m in WORD.finditer(places):
        if m.group(1) is None:
            now = []
            found.append(now)
        elif now is not None:
            now.append((*map(float, m.groups()[:4]), html.unescape(m.group(5))))
    if len(found) != len(pages):
        return pages, []
    out, unsure = [], []
    for n, (text, words) in enumerate(zip(pages, found), 1):
        rows, halves = joined(words)
        text, odd = place(text, rows)
        out.append(text)
        unsure += [(n, x) for x in halves + odd]
    return out, unsure


def joined(words):
    """([[(a word as the reader joins it, the same with its raised parts marked)] for each line across the page], [words that
    end in a raised fraction]). pdftotext gives 10, 9 and /L as three."""
    band = max(0.05, statistics.median(w[3] - w[1] for w in words)) if words else 1

    def rows(w):
        first = int(w[1] / band)
        return range(first, min(first + 50, int(w[3] / band) + 1))

    starts, taken, after = collections.defaultdict(list), set(), {}      # by where on the page, so a full page stays quick
    for i, w in enumerate(words):
        for row in rows(w):
            starts[int(w[0]), row].append(i)
    for i, (x0, y0, x1, y1, _) in enumerate(words):      # the word right behind this one, on the same line
        high = y1 - y0
        near = [j for x in (int(x1) - 1, int(x1), int(x1) + 1) for row in rows(words[i]) for j in starts.get((x, row), ())
                if j != i and j not in taken and -0.1 * high < words[j][0] - x1 < 0.12 * high and min(y1, words[j][3]) - max(y0, words[j][1]) > 0.3 * min(high, words[j][3] - words[j][1])]
        if near:
            after[i] = min(near, key=lambda j: abs(words[j][0] - x1))
            taken.add(after[i])
    out, halves = [], []
    for i in range(len(words)):
        if i in taken:
            continue
        chain = [i]
        while chain[-1] in after and after[chain[-1]] not in chain:
            chain.append(after[chain[-1]])
        right, half = marked([words[j] for j in chain])
        tall = max((words[j] for j in chain), key=lambda w: w[3] - w[1])
        out.append((tall[3], tall[3] - tall[1], words[i][0], ("".join(words[j][4] for j in chain), right)))
        halves += [out[-1][3][0]] if half else []
    lines, foot = [], None
    for low, high, x, word in sorted(out):               # by where its foot is, so two columns side by side are one line
        if foot is None or low - foot > 0.3 * high:
            lines.append([])
            foot = low
        lines[-1].append((x, word))
    return [[word for _, word in sorted(line)] for line in lines], halves


def marked(chain):
    """(the words of one chain as text, with the raised ones written as ^9, whether one was a fraction and left as it is)."""
    base, up = chain[0], [False]
    for w in chain[1:]:
        high, size = base[3] - base[1], (w[3] - w[1]) / max(0.1, base[3] - base[1])
        up.append(SMALLEST < size < BIGGEST and base[3] - w[3] > 0.15 * high and w[1] < base[1] + 0.15 * high)
        if size >= BIGGEST:
            base = w
    small = [w[3] - w[1] < BIGGEST * (base[3] - base[1]) for w in chain]
    up, half = not_halves([w[4] for w in chain], up)
    up = [high and not fraction([w[4] for w in chain[i:i + 3]], small[i:i + 3], up[i:i + 3]) for i, high in enumerate(up)]
    up = that_count([w[4] for w in chain], up)
    return settle("".join(UP + w[4] + DOWN if high else w[4] for w, high in zip(chain, up))), bool(half)


def with_starts(text):
    """[(where it starts, a line)]."""
    at, out = 0, []
    for line in text.split("\n"):
        out.append((at, line))
        at += len(line) + 1
    return out


def place(text, rows):
    """(the page's text with each raised number written in, those that couldn't be placed). `rows` are the lines across the
    page, from joined(). A word that also stands on the page without anything raised is changed only where the whole line
    tells the two apart. The reader can also split the raised one and glue a sign to a real one (10 9, and 109%), so the
    numbers of each can match by chance: then the line decides too."""
    words = [w for row in rows for w in row]
    if all(plain == right for plain, right in words):
        return text, []
    readings, same = collections.defaultdict(collections.Counter), collections.defaultdict(list)
    for plain, right in words:
        readings[plain][right] += 1
    for row in rows:
        same[tuple(plain for plain, _ in row)].append([right for _, right in row])
    lines = [[(at + m.start(), m.group(0)) for m in re.finditer(r"\S+", line)] for at, line in with_starts(text)]
    there, done = collections.Counter(x for line in lines for _, x in line), collections.Counter()
    printed = collections.Counter(tuple(x for _, x in line) for line in lines)
    ours = collections.Counter(plain for plain, _ in words)
    extra = set(ours - there) | set(there - ours)        # what the two readings don't have in common
    glued = "\n".join(extra)

    def certain(plain):
        pieces = (plain[a:b] for a in range(len(plain)) for b in range(a + 1, len(plain) + 1))
        return there[plain] == ours[plain] and len(plain) < 40 and plain not in glued and not any(x in extra for x in pieces)

    out, at = [], 0
    for line in lines:
        key = tuple(x for _, x in line)
        whole = same.get(key, [])
        sure = whole and len(whole) == printed[key] and all(x == whole[0] for x in whole)
        for i, (start, plain) in enumerate(line):
            ways = readings.get(plain)
            if not ways or set(ways) == {plain}:
                continue
            right = next(iter(ways)) if len(ways) == 1 and certain(plain) else whole[0][i] if sure else None
            if right:
                done[right] += 1
                out += [text[at:start], right]
                at = start + len(plain)
    odd = [right for plain, ways in readings.items() for right, n in ways.items() if right != plain and done[right] < n]
    return "".join(out) + text[at:], odd


# ---------------------------------------------------------------- with pypdf

def by_piece(page):
    """(the page's text, those that may be raised but can't be told) from pypdf, which hands over the text piece by piece."""
    pieces = []

    def piece(text, cm, tm, font, size):
        if text:
            pieces.append((text, tm[4] * cm[1] + tm[5] * cm[3] + cm[5], abs(size * tm[3] * cm[3])))

    text = page.extract_text(visitor_text=piece) or ""
    if "".join(p[0] for p in pieces) != text:            # then a piece's place in the text isn't certain
        return text, []
    ups, small, odd, base = [], [], [], None
    for i, (said, y, size) in enumerate(pieces):
        core, up, less = said.strip(), False, False
        if core and base and size and base[2] and said[0] == core[0] and base[0][-1:].strip():      # it follows with no space
            ratio, rise = size / base[2], (y - base[1]) / base[2]
            less = ratio < BIGGEST
            up = SMALLEST < ratio < BIGGEST and 0.15 < rise < 0.8
            if less and abs(rise) < 0.02 and core[0].isdigit() and base[0][-1].isdigit():           # small, but no height given
                end = pieces[i + 1][0] if i + 1 < len(pieces) else ""
                odd.append(re.split(r"\s", base[0])[-1] + core + re.split(r"\s", end)[0])
        ups.append(up)
        small.append(less)
        if core and size:
            base = (said, *(base[1:] if less else (y, size)))
        elif said and base:                              # only a space or a new line
            base = (said, *base[1:])
    ups, half = not_halves([p[0] for p in pieces], ups)
    odd += [re.split(r"\s", pieces[i - 1][0])[-1] + said for i, said in half.items()]
    ups = [up and not fraction([p[0] for p in pieces[i:i + 3]], small[i:i + 3], ups[i:i + 3]) for i, up in enumerate(ups)]
    ups = that_count([p[0] for p in pieces], ups)
    return settle("".join(UP + p[0].rstrip() + DOWN + p[0][len(p[0].rstrip()):] if up else p[0] for p, up in zip(pieces, ups))), odd
