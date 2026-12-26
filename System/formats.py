"""Reads the text out of the files students have, with nothing to install. System/ingest.py uses it.

  slides          .pptx .pptm .ppsx     each slide is a heading, with its tables and speaker notes
  documents       .docx .docm .odt .rtf .epub .html .txt .markdown
  spreadsheets    .xlsx .xlsm .csv .tsv each sheet is a table
  transcripts     .vtt .srt             captions without their times

Raised text is written with a ^, so a raised 9 after 10 reads 10^9 and not 109. Lowered text stays in line: H2O.
The Office and e-book kinds are ZIP files of XML. Pictures, scans and handwriting have no text to read. WHY says, for
the kinds Lacuna can't open, what the student can do instead.
"""
import csv, datetime as dt, html, io, posixpath, re, zipfile
import xml.etree.ElementTree as ET
from urllib.parse import unquote

TOO_BIG = 300 * 1024 * 1024          # of text inside one file: a damaged or hostile ZIP can claim far more
MOST_ROWS = 5000                     # of one sheet
MOST_COLUMNS = 61                    # the rest are counted, so the note says they're missing
PICTURE = "It's a picture, so there's no text to read. Ask your AI to look at it and type it up as a .md note."
OLD_OFFICE = "That's an older Office format. Open it and save it as {}, then drop that in."
APPLE = "Open it, choose File > Export To > {}, and drop that in."
WHY = {**dict.fromkeys((".png", ".jpg", ".jpeg", ".heic", ".gif", ".webp", ".tif", ".tiff", ".bmp"), PICTURE),
       ".doc": OLD_OFFICE.format(".docx"), ".ppt": OLD_OFFICE.format(".pptx"), ".xls": OLD_OFFICE.format(".xlsx"),
       ".pages": APPLE.format("Word"), ".key": APPLE.format("PowerPoint"), ".numbers": APPLE.format("Excel"),
       ".gdoc": "That's only a link to Google Docs. In Google Docs choose File > Download > Word, and drop that in.",
       ".gslides": "That's only a link to Google Slides. In Google Slides choose File > Download > PowerPoint, and drop that in.",
       ".gsheet": "That's only a link to Google Sheets. In Google Sheets choose File > Download > Excel, and drop that in.",
       **dict.fromkeys((".apkg", ".colpkg"), "In your flashcard app, export the deck as plain text (.txt), and drop that in."),
       **dict.fromkeys((".mp3", ".m4a", ".wav", ".mp4", ".mov"), "Lacuna can't listen to recordings. If your app can make a transcript (.vtt, .srt or .txt), drop that in."),
       **dict.fromkeys((".mobi", ".azw", ".azw3"), "Lacuna can't open Kindle books. If you own it as EPUB or PDF, drop that in."),
       ".zip": "Unzip it, and drop in the files inside."}


def why_not(ext):
    return WHY.get(ext, f"Lacuna can't read {ext or 'this'} files. Export it as PDF or text, or ask your AI to turn it into a .md note.")


class Locked(ValueError):
    """The file has a password or copy protection. Says what to do."""


# ---------------------------------------------------------------- helpers

def text_of(path):
    """A plain-text file as text, whether it was saved as UTF-8, UTF-16 or an older Windows encoding."""
    raw = path.read_bytes()
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16", errors="replace").replace("\r\n", "\n")
    try:
        text = raw.decode("utf-8-sig")
    except ValueError:
        text = raw.decode("cp1252", errors="replace")
    return text.replace("\r\n", "\n")


def opened(path):
    if path.read_bytes()[:8] == b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1":      # Office wraps a file with a password this way
        raise Locked("it has a password, or is an older Office file. Open it, save a copy without the password, and drop that in.")
    z = zipfile.ZipFile(path)
    if sum(i.file_size for i in z.infolist() if i.filename.lower().endswith((".xml", ".rels", ".html", ".xhtml", ".htm", ".opf"))) > TOO_BIG:
        raise Locked("there's too much text in it. Split it into smaller files.")
    return z


def tree(z, name):
    raw = z.read(name)
    if b"<!ENTITY" in raw:                        # no Office file has these; one that does is a trap
        raise ValueError("unexpected XML")
    root = ET.fromstring(raw)
    for e in list(root.iter()):                          # a second copy of the same words, kept for older programs
        for c in [c for c in e if tag(c) == "Fallback"]:
            e.remove(c)
    return root


def tag(e):
    return e.tag.rsplit("}", 1)[-1] if isinstance(e.tag, str) else ""


def attr(e, name):
    return next((v for k, v in e.attrib.items() if k.rsplit("}", 1)[-1] == name), "")


def links(z, part):
    """{relationship id: file} for one part of an Office file."""
    rels = posixpath.join(posixpath.dirname(part), "_rels", posixpath.basename(part) + ".rels")
    if rels not in z.namelist():
        return {}
    return {r.get("Id"): (posixpath.normpath(posixpath.join(posixpath.dirname(part), r.get("Target", ""))).lstrip("/")
                          if not r.get("Target", "").startswith("/") else r.get("Target").lstrip("/"), r.get("Type", ""))
            for r in tree(z, rels) if r.get("TargetMode") != "External"}


def table(rows):
    """Rows of cells as a Markdown table."""
    rows = [[" ".join(str(c).replace("|", "/").split()) for c in r] for r in rows]
    rows = [r for r in rows if any(r)]
    if not rows:
        return ""
    width = max(max(i for i, c in enumerate(r, 1) if c) for r in rows)       # columns that are empty all the way down go
    rows = [r[:width] for r in rows]
    full = [r + [""] * (width - len(r)) for r in rows]
    return "\n".join(["| " + " | ".join(full[0]) + " |", "|" + "---|" * width] + ["| " + " | ".join(r) + " |" for r in full[1:]])


# ---------------------------------------------------------------- raised text

DEEPEST = 20                         # powers of powers. A damaged file can claim thousands
UP, DOWN = "\ufdd0", "\ufdd1"       # put around raised text while a file is read. No real text has these two.
as_before = False                    # True reads the way v0.7.0 did, which lost what was raised: see both()
only_raised = False                  # True leaves out what v0.8.0 added (footnotes, diagrams, fractions, "<"), so two readings line up


def raised(text):
    """Raised text as plain text shows it: "9" is ^9, "-3" is ^-3 and "a b" is ^(a b)."""
    core = text.strip()
    if (not re.search(r"[^\W_\u00aa\u00ba]|[+\-\u2212\u2013]", core)        # a degree or trademark sign is a sign already
            or core.lower() in ("st", "nd", "rd", "th", "tm", "sm")
            or len(re.findall(r"[^\W\d_]{2,}", core)) > 3):               # a whole phrase is small print, not a power
        return text
    bare = re.fullmatch(r"[+\-\u2212\u2013]?\w+(\.\d+)?[+\-\u2212\u2013]?|[+\-\u2212\u2013]+", core)
    return text.replace(core, f"^{core}" if bare else f"^({core})", 1)


def settle(text):
    """Turn the marks around raised text into ^. Marks with no end are dropped."""
    if UP not in text:
        return text.replace(DOWN, "")
    if as_before:
        return text.replace(UP, "").replace(DOWN, "")
    parts = re.split(f"([{UP}{DOWN}])", text.replace(DOWN + UP, ""))       # one raised number is often typed in several pieces
    levels, last, deeper = [[]], [""], 0                 # what's been read at each level, and the last sign there
    for n, x in enumerate(parts):
        if x == UP:
            if len(levels) > DEEPEST:
                deeper += 1
            else:
                levels.append([])
                last.append("")
            continue
        if x == DOWN:
            if deeper:
                deeper -= 1
                continue
            if len(levels) == 1:
                continue
            high = "".join(levels.pop())
            last.pop()
            after = next((y for y in parts[n + 1:n + 9] if y and y not in (UP, DOWN)), "")
            x = stepped_up(high, last[-1], after[:2])
        if x:
            levels[-1].append(x)
            last[-1] = x[-1]
    return "".join(x for level in levels for x in level)


def stepped_up(text, before, after):
    """One raised piece between what stands beside it. Brackets keep it apart from a number that follows (10^(9)5), and
    where nothing comes before it, because Obsidian hides a "^word" that stands by itself."""
    if len(text) > 200:
        return text
    out = "\n".join(raised(x) for x in text.split("\n"))
    if before == "^":                                    # they typed the ^ themselves
        return out[1:] if out.startswith("^") else out
    if not before.strip() or (re.match(r"[.,]?\d", after) and re.search(r"[\d+\-\u2212\u2013]$", out)):
        return re.sub(r"^(\s*)\^([^(\s]\S*)", r"\1^(\2)", out)
    return out


def both(path):
    """(what an older note should say, what v0.7.0 and earlier made of the file). The two are the same when nothing in it is raised."""
    global as_before, only_raised
    convert = CONVERT[path.suffix.lower()]
    try:
        only_raised = True
        now = convert(path)
        if "^" not in now:
            return now, now
        as_before = True
        return now, convert(path)
    finally:
        as_before = only_raised = False


# ---------------------------------------------------------------- what can't be read

def left_out(things):
    """The first line of a note whose file holds something Lacuna can't read, so nobody takes the note for all of it."""
    return f"*Left out, look at the original: {', '.join(dict.fromkeys(things))}.*\n\n" if things and not only_raised else ""


# ---------------------------------------------------------------- slides

def is_raised(run):
    """Whether a piece of slide text sits above the line."""
    how = next((attr(x, "baseline") for x in run if tag(x) == "rPr"), "")
    try:
        return float(how.rstrip("%") or 0) > 0
    except ValueError:
        return False


def whole_number(x):
    return int(x) if x.isdecimal() and len(x) < 10 else 0


def line_of(e, up):
    """The text of one paragraph of a slide, with a fraction written (a)/(b). `up` holds the pieces that are raised."""
    if tag(e) == "t":
        return UP + (e.text or "") + DOWN if e in up else e.text or ""
    if tag(e) in ("br", "tab"):
        return " "
    parts = {tag(c): c for c in e} if tag(e) == "f" and not only_raised else {}
    if "num" in parts and "den" in parts:
        flat = any(tag(x) == "type" and attr(x, "val") == "noBar" for x in parts.get("fPr", ()))      # n over k: not a division
        return f"({line_of(parts['num'], up)}){' over ' if flat else '/'}({line_of(parts['den'], up)})"
    return "".join(line_of(c, up) for c in e)


def diagram(root):
    """The text of a SmartArt diagram, each point under the one it hangs from."""
    points = {attr(p, "modelId"): p for p in root.iter() if tag(p) == "pt" and attr(p, "type") in ("", "node", "asst", "doc")}
    under, inside = {}, set()
    for c in sorted((c for c in root.iter() if tag(c) == "cxn" and attr(c, "type") in ("", "parOf")), key=lambda c: whole_number(attr(c, "srcOrd"))):
        if attr(c, "srcId") in points and attr(c, "destId") in points:
            under.setdefault(attr(c, "srcId"), []).append(attr(c, "destId"))
            inside.add(attr(c, "destId"))
    out, seen = [], set()
    todo = [(k, 0) for k in reversed([*(k for k in points if k not in inside), *points])]
    while todo:
        k, depth = todo.pop()
        if k in seen:
            continue
        seen.add(k)
        said = " ".join(t for _, t in paragraphs(points[k])) if attr(points[k], "type") != "doc" else ""
        if said:
            out.append("  " * min(depth, 6) + "- " + said)
        todo += [(x, depth + bool(said)) for x in reversed(under.get(k, []))]
    return "\n".join(out)


def frame(e, z, rels, n, lost):
    """What a slide holds besides text and tables: a diagram's text, or the name of what can't be read."""
    for x in e.iter():
        if tag(x) == "relIds":
            part = rels.get(attr(x, "dm"), ("",))[0]
            try:
                said = diagram(tree(z, part)) if part in z.namelist() else ""
            except (ValueError, ET.ParseError):          # a damaged diagram mustn't cost them the slides
                said = ""
            if not said:
                lost.append(f"a diagram on slide {n}")
            return said
        if tag(x) in ("chart", "oleObj"):
            what = "chart" if tag(x) == "chart" else "embedded object"
            lost.append(f"a{'n' if what[0] == 'e' else ''} {what} on slide {n}")
            about = next((attr(c, "descr") or attr(c, "title") for c in e.iter() if tag(c) == "cNvPr"), "")
            return f"*{what.capitalize()}: {' '.join(about.split())}*" if about else ""
    return ""


def paragraphs(shape):
    out = []
    for p in shape.iter():
        if tag(p) == "p":
            up = {t for run in p.iter() if tag(run) == "sup" or (tag(run) in ("r", "fld") and is_raised(run)) for t in run.iter() if tag(t) == "t"}
            try:
                text = settle(line_of(p, up)).strip()
            except RecursionError:                       # only a damaged file nests this deep
                text = settle("".join(UP + (t.text or "") + DOWN if t in up else t.text or "" for t in p.iter() if tag(t) == "t")).strip()
            level = next((whole_number(attr(x, "lvl")) for x in p if tag(x) == "pPr"), 0)
            if text:
                out.append((level, text))
    return out


def from_pptx(path):
    with opened(path) as z:
        main = "ppt/presentation.xml"
        rels = links(z, main)
        order = [rels[r_id(e)][0] for e in tree(z, main).iter() if tag(e) == "sldId" and r_id(e) in rels]
        out, lost = [], []
        for n, part in enumerate(order, 1):
            slide, near = tree(z, part), links(z, part)
            title, body = "", []
            for shape in slide.iter():
                if tag(shape) == "tbl":
                    rows = [[" ".join(t for _, t in paragraphs(c)) for c in r if tag(c) == "tc"] for r in shape if tag(r) == "tr"]
                    body.append(table(rows))
                elif tag(shape) == "graphicFrame" and not only_raised:
                    body.append(frame(shape, z, near, n, lost))
                elif tag(shape) == "sp":
                    kind = next((attr(x, "type") for x in shape.iter() if tag(x) == "ph"), "")
                    text = paragraphs(shape)
                    if kind in ("sldNum", "dt", "ftr") or not text:
                        continue
                    if kind in ("title", "ctrTitle") and not title:
                        title = " ".join(t for _, t in text)
                    else:
                        body.append("\n".join("  " * lvl + "- " + t for lvl, t in text))
            notes = next((f for f, kind in near.values() if kind.endswith("/notesSlide")), None)
            if notes in z.namelist():
                said = [t for shape in tree(z, notes).iter() if tag(shape) == "sp"
                        and any(tag(x) == "ph" and attr(x, "type") == "body" for x in shape.iter()) for _, t in paragraphs(shape)]
                if said:
                    body.append("Speaker notes: " + " ".join(said))
            body = [b for b in body if b]
            if title or body:
                out.append("\n\n".join([f"## Slide {n}" + (f": {title}" if title else "")] + body))
        return left_out(lost) + "\n\n".join(out)


def r_id(e):
    return next((v for k, v in e.attrib.items() if k.endswith("}id")), "")


# ---------------------------------------------------------------- documents

# Arrows and signs Word inserts from its Symbol and Wingdings fonts, which have no plain-text form of their own.
SYMBOL_FONT = dict(zip("A3 A5 AB AC AD AE AF B0 B1 B3 B4 B9 BB D7 DB DC DD DE DF 44 53 57 61 62 63 64 65 67 6C 6D 70 73 74 77".split(),
                       "\u2264\u221e\u2194\u2190\u2191\u2192\u2193\u00b0\u00b1\u2265\u00d7\u2260\u2248\u22c5\u21d4\u21d0\u21d1\u21d2\u21d3"
                       "\u0394\u03a3\u03a9\u03b1\u03b2\u03c7\u03b4\u03b5\u03b3\u03bb\u03bc\u03c0\u03c3\u03c4\u03c9"))
WINGDINGS = dict(zip("DF E0 E1 E2 E8 EF F0 F1 F2 FB FC A7 6C".split(), "\u2190\u2192\u2191\u2193\u2192\u21d0\u21d2\u21d1\u21d3\u2717\u2713\u2022\u2022"))


def symbol(m):
    """One <w:sym>, as the sign it shows. One this doesn't know is marked, so "K \u2260 5" can't quietly become "K 5"."""
    char = re.search(r"w:char=[\"']([0-9A-Fa-f]{4})", m.group(0))
    font = re.search(r"w:font=[\"']([^\"']*)", m.group(0))
    code = char.group(1).upper() if char else "F0"
    if code[:2] not in ("F0", "00"):
        return chr(int(code, 16))
    table = WINGDINGS if font and "wingdings" in font.group(1).lower() else SYMBOL_FONT if font and "symbol" in font.group(1).lower() else {}
    return table.get(code[2:], "[symbol]")


WORD_RUN = re.compile(r"<w:pPr[ >].*?</w:pPr>|<w:rPrChange[ >].*?</w:rPrChange>|<w:r[ >]|</w:r>|<w:vertAlign [^>]*>|<w:rStyle [^>]*>|</?m:sup>", re.S)


def mark_raised(xml, styles):
    """Put the marks around each raised run of a Word file. `styles` are the text styles that raise."""
    if "superscript" not in xml and "<m:sup>" not in xml and not styles:
        return xml
    runs = []                                            # whether each run we're inside is raised: a text box sits in a run

    def step(m):
        x = m.group(0)
        if x in ("<m:sup>", "</m:sup>"):
            return x + UP if x == "<m:sup>" else DOWN + x
        if x == "</w:r>":
            return (DOWN if runs and runs.pop() else "") + x
        if x.startswith("<w:r") and x[4:] in (" ", ">"):
            runs.append(False)
        elif x.startswith(("<w:vertAlign", "<w:rStyle")) and runs:
            val = re.search(r"w:val=[\"']([^\"']*)", x)
            now = bool(val) and (val.group(1) == "superscript" if "vertAlign" in x else val.group(1) in styles)
            was, runs[-1] = runs[-1], now
            return x + (UP if now and not was else DOWN if was and not now else "")
        return x                                         # a paragraph's own settings, and how a run looked before an edit, say nothing

    return WORD_RUN.sub(step, xml)


def raising_styles(looks):
    """The text styles in a Word file that raise, by themselves or through the style they're based on."""
    high, based = {}, {}
    for m in re.finditer(r"<w:style (?:(?!</w:style>).)*", looks, re.S):
        name = re.search(r"w:styleId=[\"']([^\"']*)", m.group(0))
        how, on = re.search(r"<w:vertAlign w:val=[\"'](\w+)", m.group(0)), re.search(r"<w:basedOn w:val=[\"']([^\"']*)", m.group(0))
        if name:
            high[name.group(1)], based[name.group(1)] = how and how.group(1) == "superscript", on.group(1) if on else None
    return inherited(high, based)


def inherited(high, based):
    """Names whose style raises. None means the style doesn't say, so the one it's based on decides."""
    out = set()
    for name in high:
        now = name
        for _ in range(20):
            if high.get(now) is not None or not based.get(now):
                break
            now = based[now]
        if high.get(now):
            out.add(name)
    return out


WORD_FRACTION = re.compile(r"<m:f>|</m:f>|<m:type m:val=[\"']noBar[\"'] ?/>|</?m:num>|</?m:den>")
WORD_NOTE = re.compile(r"<w:(foot|end)noteReference (?:[^<>]*? )?w:id=[\"'](-?\d+)[\"'][^<>]*>")


def fractions(xml):
    """Write each fraction of a Word equation as (a)/(b), and n over k as (n) over (k)."""
    flat = []

    def step(m):
        x = m.group(0)
        if x == "<m:f>":
            flat.append(False)
        elif x == "</m:f>":
            del flat[-1:]
        elif x.startswith("<m:type"):
            flat[-1:] = [True]
        else:
            return {"<m:num>": "(", "</m:num>": ")", "<m:den>": " over (" if flat and flat[-1] else "/(", "</m:den>": ")"}[x]
        return ""

    return WORD_FRACTION.sub(step, xml) if "<m:num>" in xml else xml


def word_notes(xml, kind):
    """{a footnote's or endnote's number in the file: what it says}."""
    out = {}
    for x in xml.split(f"<w:{kind}note ")[1:]:
        head, _, body = x.partition(">")
        name = re.search(r"(?:^|\s)w:id=[\"'](-?\d+)[\"']", head)
        said, end, _ = body.partition(f"</w:{kind}note>")
        if name and end:
            out[name.group(1)] = said
    return out


def from_docx(path):
    with opened(path) as z:
        def part(name):
            return z.read(f"word/{name}.xml").decode("utf8", errors="ignore") if f"word/{name}.xml" in z.namelist() else ""

        xml, looks = z.read("word/document.xml").decode("utf8", errors="ignore"), part("styles")
        kept = {kind: word_notes(part(f"{kind}notes"), kind) for kind in ("foot", "end")}
    styles = raising_styles(looks) if "superscript" in looks else set()
    if only_raised:
        return word_text(xml, styles)
    order = {"foot": {}, "end": {}}

    def mark(m):
        if m.group(2) not in kept[m.group(1)]:
            return ""
        n = order[m.group(1)].setdefault(m.group(2), len(order[m.group(1)]) + 1)
        return f" [{'end ' if m.group(1) == 'end' else ''}{n}]"

    # A note's number is raised on the page. Here it's in brackets, so it can't pass for a power.
    xml = WORD_NOTE.sub(mark, re.sub(r"<w:rPr>(?:(?!</?w:rPr>).)*</w:rPr>\s*(?=<w:(?:foot|end)noteReference )", "", xml, flags=re.S))
    text = word_text(fractions(xml), styles)
    said = [f"{'Footnote' if kind == 'foot' else 'Endnote'} {n}: " + " ".join(word_text(fractions(kept[kind][k]), styles).split()) for kind in order for k, n in order[kind].items()]
    lost = [what for sign, what in (("<c:chart ", "a chart"), ("<o:OLEObject ", "an embedded object"), ("<dgm:relIds ", "a diagram")) if sign in xml]
    return left_out(lost) + text.rstrip() + ("\n\n" + "\n".join(said) if said else "") + "\n"


def word_text(xml, styles):
    """The text of one part of a Word file."""
    # Not what the page shows: deleted and moved-away words, link codes, and a second copy kept for older programs.
    xml = re.sub(r"<(w:delText|w:instrText|w:delInstrText|w:moveFrom|mc:Fallback)(?: [^>]*)?(?<!/)>.*?</\1>", "", xml, flags=re.S)
    xml = mark_raised(xml, styles)
    xml = re.sub(r"<w:tab/>|<w:tab [^>]*/>", " ", re.sub(r"<w:tabs>.*?</w:tabs>", "", xml, flags=re.S))
    xml = re.sub(r"<w:noBreakHyphen ?/>", "-", xml)
    xml = re.sub(r"<w:sym [^>]*>", symbol, xml)
    xml = re.sub(r"</w:p>|<w:br/>|<w:br [^>]*/>", "\n", xml)
    return settle(html.unescape(re.sub(r"<[^>]+>", "", xml)))


def from_odt(path):
    """OpenDocument text or slides: paragraphs, headings and tables."""
    with opened(path) as z:
        if "META-INF/manifest.xml" in z.namelist() and b"encryption-data" in z.read("META-INF/manifest.xml"):
            raise Locked("it has a password. Save a copy without it, and drop that in.")
        root = tree(z, "content.xml")
        looks = ([tree(z, "styles.xml")] if "styles.xml" in z.namelist() else []) + [root]
    high, based = {}, {}
    for e in (e for look in looks for e in look.iter() if tag(e) == "style"):          # the text's own styles come last, so they count
        how = next((attr(x, "text-position") for x in e if attr(x, "text-position")), "")
        high[attr(e, "name")], based[attr(e, "name")] = bool(re.match(r"super|[1-9]", how)) if how else None, attr(e, "parent-style-name")
    up = inherited(high, based)

    def text_in(e):
        s = words(e)
        return UP + s + DOWN if tag(e) == "span" and attr(e, "style-name") in up else s

    said = {"Footnote": [], "Endnote": []}

    def note(e):
        body = next((c for c in e if tag(c) == "note-body"), None)
        if only_raised or body is None:
            return ""
        kind = "Endnote" if attr(e, "note-class") == "endnote" else "Footnote"
        said[kind].append(" ".join(settle(" ".join(words(p) for p in body.iter() if tag(p) in ("p", "h"))).split()))
        return f" [{'end ' if kind == 'Endnote' else ''}{len(said[kind])}]"

    def words(e):
        s = e.text or ""
        for c in e:
            s += (" " if tag(c) in ("s", "tab") else "\n" if tag(c) == "line-break" else note(c) if tag(c) == "note" else text_in(c)) + (c.tail or "")
        return s

    out = []

    def walk(e, depth):
        for c in e:
            t = tag(c)
            if t == "h":
                out.append("#" * min(6, (whole_number(attr(c, "outline-level")) or 1) + 1) + " " + settle(words(c)).strip())
            elif t == "p":
                out.append(("  " * (depth - 1) + "- " if depth else "") + settle(words(c)).strip())
            elif t == "table":
                out.append(table([[" ".join(settle(words(p)) for p in cell.iter() if tag(p) in ("p", "h")) for cell in row if tag(cell) == "table-cell"]
                                  for row in c.iter() if tag(row) == "table-row"]))
            elif t == "page":
                out.append(f"## {attr(c, 'name') or 'Slide'}")
                walk(c, depth)
            elif t not in ("tracked-changes", "forms"):
                walk(c, depth + (t == "list"))

    walk(root, 0)
    notes = "\n".join(f"{kind} {n}: {x}" for kind, xs in said.items() for n, x in enumerate(xs, 1))
    return "\n\n".join(x for x in [*out, notes] if x.strip(" -#"))


RTF = re.compile(r"\\([a-z]{1,32})(-?\d{1,10})?[ ]?|\\'([0-9a-f]{2})|\\([^a-z])|([{}])|[\r\n]+|(.)", re.I | re.S)
RTF_SKIP = set("fonttbl colortbl stylesheet info pict object header footer headerl headerr headerf footerl footerr footerf generator listtable "
               "listoverridetable revtbl rsidtbl themedata colorschememapping datastore latentstyles xmlnstbl filetbl expandedcolortbl fldinst".split())
RTF_TEXT = {"par": "\n", "sect": "\n", "page": "\n", "line": "\n", "row": "\n", "cell": " | ", "tab": " ", "emdash": "\u2014", "endash": "\u2013",
            "bullet": "\u2022", "lquote": "\u2018", "rquote": "\u2019", "ldblquote": "\u201c", "rdblquote": "\u201d"}


def from_rtf(path):
    text = path.read_bytes().decode("latin-1")
    if not text.lstrip().startswith("{\\rtf"):
        raise ValueError("not RTF")
    page = re.search(r"\\ansicpg(\d+)", text)
    code = f"cp{page.group(1)}" if page else "cp1252"
    try:
        "".encode(code)
    except LookupError:
        code = "cp1252"
    out, stack, skip, uc, eat, raw, up = [], [], False, 1, 0, bytearray(), False

    def say(x):
        out.append(UP + x + DOWN if up else x)

    def flush():
        if raw:
            say(raw.decode(code, errors="replace"))
            raw.clear()

    for m in RTF.finditer(text):
        word, num, hexed, sign, brace, ch = m.groups()
        if hexed:
            if eat:
                eat -= 1
            elif not skip:
                raw.append(int(hexed, 16))               # two of these can make one character, so they're kept together
            continue
        flush()
        if brace == "{":
            stack.append((skip, uc, up))
        elif brace == "}":
            skip, uc, up = stack.pop() if stack else (False, 1, False)
        elif sign == "*":
            skip = True
        elif sign and not skip:
            say({"~": " ", "_": "-", "-": ""}.get(sign, sign if sign in "\\{}" else "\n" if sign in "\r\n" else ""))
        elif word:
            word = word.lower() if word.lower() in RTF_SKIP else word
            if word in RTF_SKIP:
                skip = True
            elif word in ("super", "sub", "nosupersub", "plain"):
                up = word == "super" and num != "0"
            elif word == "uc":
                uc = int(num or 1)
            elif word == "u" and num:
                if not skip:
                    say(chr(int(num) % 65536))
                eat = uc
            elif word in RTF_TEXT and not skip:
                out.append(RTF_TEXT[word])
        elif ch:
            if eat:
                eat -= 1
            elif not skip:
                say(ch)
    flush()
    whole = settle("".join(out)).encode("utf-16", "surrogatepass").decode("utf-16", "replace")      # emoji come as two halves
    return re.sub(r"\n{3,}", "\n\n", whole)


HIGHER = re.compile(r"(?<![\w-])(?:vertical-align:\s*(?:super|0?\.[2-9]\d*em|[3-9]px|[2-9]\d%)|top:\s*-0?\.[2-9]\d*em)", re.I)
INLINE = re.compile(r"<(/?)(sup|span|a|em|i|b|strong|small|font|u)\b([^>]*)>", re.I)
CLASSES = re.compile(r"\bclass\s*=\s*(?:\"([^\"]*)\"|'([^']*)'|([^\s>]+))", re.I)


def raising(css):
    """The classes a style sheet raises. Google Docs and LibreOffice save raised text this way, not as <sup>."""
    out = set()
    if not HIGHER.search(css):
        return out
    for rule in re.sub(r"/\*.*?(\*/|\Z)", " ", css, flags=re.S).split("}"):
        head, _, body = rule.rpartition("{")
        high = HIGHER.search(body)
        for one in head.rpartition("{")[2].split(",") if high or "vertical-align" in body else []:
            m = re.fullmatch(r"(?:sup|span|a|em|i|b|strong|small|font|u)?\.([\w-]+)", (re.split(r"[\s>+~]+", one.strip()) or [""])[-1])
            if m:                                        # only the thing styled, not what it's inside
                (out.add if high else out.discard)(m.group(1))
    return out


def mark_html(t, up):
    """Put the marks around what a web page raises: <sup>, a class in `up`, or a style of its own."""
    if not up and not HIGHER.search(t) and not re.search(r"(?i)<sup\b", t):
        return t
    stack = []                                           # (tag, whether it opened a mark, what raises the text in it)

    def step(m):
        name = m.group(2).lower()
        if m.group(1):
            at = next((i for i in range(len(stack) - 1, max(-1, len(stack) - 50), -1) if stack[i][0] == name), None)
            if at is None:
                return ""
            n = sum(x[1] for x in stack[at:])
            del stack[at:]
            return DOWN * n
        if m.group(3).endswith("/"):
            return ""
        said = CLASSES.search(m.group(3))
        classes = set((said.group(1) or said.group(2) or said.group(3) or "").split()) if said else set()
        own = "vertical-align" in m.group(3).lower()     # a tag's own style beats its class
        high = HIGHER.search(m.group(3)) or (up & classes and not own)
        inside = stack[-1][2] if stack else ""
        if name == "sup":                                # a power of a power is two steps up; a style and a <sup> are one
            stack.append((name, inside != "style", inside or "sup"))
        else:
            stack.append((name, bool(high) and not inside, inside or ("style" if high else "")))
        return UP if stack[-1][1] else ""

    t = INLINE.sub(step, t)
    return t


def equations(t):
    """Marks around the raised part of each equation, which is the second part of <msup> or the third of <msubsup>, and
    brackets around the two parts of a fraction: (a)/(b)."""
    if not re.search(r"(?i)msu(?:p|bsup)\b|mfrac\b", t):
        return t
    signs = {("msup", 2): (UP, DOWN), ("msubsup", 3): (UP, DOWN)}
    if not only_raised:
        signs.update({("mfrac", 1): ("(", ")"), ("mfrac", 2): ("/(", ")"), ("over", 1): ("(", ")"), ("over", 2): (" over (", ")")})
    out, at, stack = [], 0, []                           # stack: [tag, how many parts it has had, whether it is a raised part]
    for m in re.finditer(r"<(/?)(?:\w+:)?(\w+)([^<>]*?)(/?)>", t):
        name = m.group(2).lower()
        if m.group(1):
            if not stack or stack[-1][3] != name:
                continue
            part = stack.pop()[2]
            if part:
                out += [t[at:m.end()], part[1]]
                at = m.end()
        elif stack or name in ("msup", "msubsup", "mfrac"):
            part = None
            if stack:
                stack[-1][1] += 1
                part = signs.get((stack[-1][0], stack[-1][1]))
            if part and not m.group(4):
                out += [t[at:m.start()], part[0]]
                at = m.start()
            if not m.group(4):
                kind = "over" if name == "mfrac" and re.search(r"linethickness=[\"']0", m.group(3)) else name
                stack.append([kind, 0, part, name])
    return "".join(out) + t[at:]


def style_sheets(t):
    """What's inside each <style> of a web page."""
    low, at = t.lower(), 0
    while (at := low.find("<style", at)) >= 0:
        end = low.find("</style", at)
        if end < 0:
            return
        yield t[at:end].partition(">")[2]
        at = end


TAGS = set("""html head body title meta link base script style noscript template div span p br hr h1 h2 h3 h4 h5 h6 ul ol li dl dt dd table caption
    colgroup col thead tbody tfoot tr td th a abbr address article aside audio b bdi bdo big blockquote button canvas center cite code data datalist
    del details dfn dialog dir em embed fieldset figcaption figure font footer form frame frameset header hgroup i iframe img input ins kbd label
    legend main map mark marquee menu meter nav nobr object optgroup option output param picture pre progress q rp rt ruby s samp search section
    select small source strike strong sub summary sup svg textarea time track tt u var video wbr
    path g rect circle ellipse line polyline polygon text tspan defs use symbol image desc clippath lineargradient radialgradient stop marker
    math mi mn mo ms mtext mspace mrow mfrac msqrt mroot msup msub msubsup munder mover munderover mtable mtr mtd mstyle mpadded mphantom
    menclose mfenced merror semantics annotation""".split())
# A name is matched whole or not at all (?!...), so a long run of letters is quick. A setting's text may hold a "<", up to a length.
SETTING = r"""=\s*"[^"]{0,2000}"|=\s*'[^']{0,2000}'|=(?!\s*["'])|[^<>"'=]|"[^"<]*"|'[^'<]*'"""
OPENS = re.compile(r"<(?:[!?]|(/?)([A-Za-z][\w:.-]*)(?![\w:.-])((?:" + SETTING + r")*)>|(/?)([A-Za-z][\w:.-]*)(?![\w:.-])([^<>]*)>)?")


def real_tags(t):
    """A web page with every "<" that isn't a tag written as &lt;, so "Na <120 then >5" keeps its middle. A tag is one with
    a name web pages use, or one that is closed somewhere on the page."""
    closed = {x.lower() for x in re.findall(r"</([A-Za-z][\w:.-]*)\s*>", t)}

    out, at = [], 0
    while m := OPENS.search(t, at):
        out.append(t[at:m.start()])
        name, more, at = (m.group(2) or m.group(5) or "").lower(), m.group(3) or m.group(6) or "", m.end()
        known = name in TAGS or name in closed or ":" in name or "-" in name
        if not name and len(m.group(0)) > 1:
            out.append(m.group(0))
        # "a <b and c> d" is a comparison: real settings have an =, or the tag has none.
        elif not known or (len(name) == 1 and more.strip(" /\r\n\t") and "=" not in more):
            out.append("&lt;")
            at = m.start() + 1                           # what follows is text, and can hold a tag of its own
        else:
            out.append("<" + m.group(0)[1:-1].replace("<", "&lt;").replace(">", "&gt;") + ">")
    return "".join(out) + t[at:]


def from_html_text(t, up=()):
    up = set(up) | raising(" ".join(style_sheets(t)))
    t = re.sub(r"(?is)<(script|style|head)\b.*?</\1\s*>|<!--.*?-->", "", t)
    t = equations(mark_html(t if only_raised else real_tags(t), up))
    t = re.sub(r"(?i)<h([1-6])\b[^>]*>", lambda m: "\n\n" + "#" * min(6, int(m.group(1)) + 1) + " ", t)
    t = re.sub(r"(?i)<li\b[^>]*>", "\n- ", t)
    t = re.sub(r"(?i)</t[dh]>", " | ", t)
    t = re.sub(r"(?i)<br\s*/?>|</(p|li|h\d|tr|div)>", "\n", t)
    return re.sub(r"\n\s*\n\s*\n+", "\n\n", settle(html.unescape(re.sub(r"<[^>]+>", "", t)))).strip()


def from_html(path):
    return from_html_text(text_of(path))


def from_epub(path):
    """An e-book's chapters, in reading order."""
    with opened(path) as z:
        names = z.namelist()
        if {"META-INF/rights.xml", "META-INF/license.lcpl", "META-INF/sinf.xml"} & set(names):
            raise Locked("it's copy-protected, so Lacuna can't read it.")
        opf = next(attr(e, "full-path") for e in tree(z, "META-INF/container.xml").iter() if tag(e) == "rootfile")
        book = tree(z, opf)
        files = {e.get("id"): posixpath.normpath(posixpath.join(posixpath.dirname(opf), unquote(e.get("href", "")))) for e in book.iter() if tag(e) == "item"}
        up = raising("\n".join(z.read(n).decode("utf8", errors="replace") for n in names if n.lower().endswith(".css")))
        out = []
        for e in book.iter():
            if tag(e) == "itemref" and files.get(e.get("idref")) in names:
                out.append(from_html_text(z.read(files[e.get("idref")]).decode("utf8", errors="replace"), up))
    return "\n\n".join(x for x in out if x)


def from_captions(path):
    """A lecture transcript without its times and numbers. Lines a caption repeats are kept once."""
    out, last = [], ""
    # A caption is a block with a line of times; everything above that line, and any block without one, isn't speech.
    for block in re.split(r"\n\s*\n", text_of(path)):
        ls = [x.strip() for x in block.split("\n")]
        at = next((i for i, x in enumerate(ls) if "-->" in x), None)
        for i, x in enumerate(ls):
            if at is None or i <= at or "-->" in x or (x.isdigit() and "-->" in "".join(ls[i + 1:i + 2])):
                continue
            who = re.match(r"<v(?:\.[^ >]*)? ([^>]+)>", x)
            x = html.unescape(re.sub(r"</?[A-Za-z][^<>]*>|<[\d:.]+>", "", x)).strip()
            x = f"{who.group(1)}: {x}" if who else x
            if x and x != last:
                out.append(x)
                last = x
    # Sentences run across captions, so they're joined into paragraphs of a readable length.
    paras, now = [], ""
    for x in out:
        now = f"{now} {x}".strip()
        if len(now) > 500 and x[-1:] in ".?!":
            paras.append(now)
            now = ""
    return "\n\n".join(paras + ([now] if now else []))


# ---------------------------------------------------------------- spreadsheets

def from_xlsx(path):
    with opened(path) as z:
        names, main = z.namelist(), "xl/workbook.xml"
        book, rels = tree(z, main), links(z, main)
        shared = []
        if "xl/sharedStrings.xml" in names:
            shared = [plain_text(si) for si in tree(z, "xl/sharedStrings.xml") if tag(si) == "si"]
        dates = date_styles(z) if "xl/styles.xml" in names else set()
        start = dt.datetime(1904, 1, 1) if any(tag(e) == "workbookPr" and attr(e, "date1904") in ("1", "true") for e in book.iter()) else dt.datetime(1899, 12, 30)
        out = []
        for s in book.iter():
            if tag(s) != "sheet" or r_id(s) not in rels or attr(s, "state") in ("hidden", "veryHidden"):
                continue
            rows, more, wide = [], 0, 0
            for r in tree(z, rels[r_id(s)][0]).iter():
                if tag(r) != "row":
                    continue
                cells = {}
                for i, c in enumerate(x for x in r if tag(x) == "c"):
                    ref = re.match(r"[A-Z]+", c.get("r", ""))
                    cells[column(ref.group(0)) if ref else i] = value(c, shared, dates, start)
                if any(cells.values()):
                    if len(rows) < MOST_ROWS:
                        most = max(i for i, v in cells.items() if v)
                        last, wide = min(most, MOST_COLUMNS - 1), max(wide, most + 1 - MOST_COLUMNS)
                        rows.append([cells.get(i, "") for i in range(last + 1)])
                    else:
                        more += 1
            if rows:
                text = f"## {s.get('name', 'Sheet')}\n\n{table(rows)}"
                left = " and ".join(f"{n} more {what}" for n, what in ((more, "rows"), (wide, "columns")) if n > 0)
                out.append(text + (f"\n\n*{left} are only in the original.*" if left else ""))
    return "\n\n".join(out)


def plain_text(si):
    """The text of a cell, without the reading aids Japanese spreadsheets add."""
    out = ""
    for e in si:
        if tag(e) == "t":
            out += e.text or ""
        elif tag(e) == "r":
            text = "".join(t.text or "" for t in e if tag(t) == "t")
            up = any(tag(x) == "vertAlign" and attr(x, "val") == "superscript" for look in e if tag(look) == "rPr" for x in look)
            out += UP + text + DOWN if up else text
    return settle(out)


def column(letters):
    n = 0
    for c in letters:
        n = n * 26 + ord(c) - 64
    return n - 1


def date_styles(z):
    """Which cell styles show a number as a date."""
    root = tree(z, "xl/styles.xml")
    made = {attr(e, "numFmtId"): attr(e, "formatCode") for e in root.iter() if tag(e) == "numFmt"}

    def is_date(i):
        code = re.sub(r'"[^"]*"|\[[^\]]*\]|\\.', "", made.get(i, "")).lower()
        return i in made and bool(re.search(r"[yd]", code)) and "general" not in code or i in {str(n) for n in (*range(14, 18), 22)}

    xfs = next((e for e in root if tag(e) == "cellXfs"), [])
    return {str(n) for n, x in enumerate(xfs) if is_date(attr(x, "numFmtId"))}


def value(c, shared, dates, start):
    kind, v = c.get("t", "n"), next((x.text or "" for x in c if tag(x) == "v"), "")
    if kind == "s":
        return shared[int(v)] if v.isdigit() and int(v) < len(shared) else ""
    if kind == "inlineStr":
        return "".join(plain_text(x) for x in c if tag(x) == "is")
    if kind == "b":
        return {"1": "TRUE", "0": "FALSE"}.get(v, v)
    if kind == "n" and v:
        try:
            n = float(v)
            if c.get("s") in dates and 0 < n < 2958466:
                day = start + dt.timedelta(days=n)
                return day.date().isoformat() if n == int(n) else day.replace(second=0, microsecond=0).isoformat(" ", "minutes")
            return f"{n:.15g}"
        except (ValueError, OverflowError):
            return v
    return v


def from_table(path):
    text = text_of(path)
    head = text[:4000]
    mark = "\t" if path.suffix.lower() == ".tsv" or head.count("\t") > head.count(",") else ";" if head.count(";") > 2 * head.count(",") else ","
    rows = [r for r in csv.reader(io.StringIO(text), delimiter=mark) if any(c.strip() for c in r)]
    if not rows or max(len(r) for r in rows) > 20:
        return "```\n" + text + "\n```"
    return table(rows)


CONVERT = {**dict.fromkeys((".txt", ".text", ".markdown"), text_of), **dict.fromkeys((".csv", ".tsv"), from_table),
           **dict.fromkeys((".html", ".htm", ".xhtml"), from_html), **dict.fromkeys((".docx", ".docm"), from_docx),
           **dict.fromkeys((".pptx", ".pptm", ".ppsx"), from_pptx), **dict.fromkeys((".xlsx", ".xlsm"), from_xlsx),
           **dict.fromkeys((".odt", ".odp"), from_odt), ".rtf": from_rtf, ".epub": from_epub, **dict.fromkeys((".vtt", ".srt"), from_captions)}
