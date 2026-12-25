"""Reads the text out of the files students have, with nothing to install. System/ingest.py uses it.

  slides          .pptx .pptm .ppsx     each slide is a heading, with its tables and speaker notes
  documents       .docx .docm .odt .rtf .epub .html .txt .markdown
  spreadsheets    .xlsx .xlsm .csv .tsv each sheet is a table
  transcripts     .vtt .srt             captions without their times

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
    if b"<!ENTITY" in raw[:4000]:                        # no Office file has these; one that does is a trap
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


# ---------------------------------------------------------------- slides

def paragraphs(shape):
    out = []
    for p in shape.iter():
        if tag(p) == "p":
            text = "".join((t.text or "") if tag(t) == "t" else " " if tag(t) in ("br", "tab") else "" for t in p.iter()).strip()
            level = next((int(attr(x, "lvl") or 0) for x in p if tag(x) == "pPr"), 0)
            if text:
                out.append((level, text))
    return out


def from_pptx(path):
    with opened(path) as z:
        main = "ppt/presentation.xml"
        rels = links(z, main)
        order = [rels[r_id(e)][0] for e in tree(z, main).iter() if tag(e) == "sldId" and r_id(e) in rels]
        out = []
        for n, part in enumerate(order, 1):
            slide = tree(z, part)
            title, body = "", []
            for shape in slide.iter():
                if tag(shape) == "tbl":
                    rows = [[" ".join(t for _, t in paragraphs(c)) for c in r if tag(c) == "tc"] for r in shape if tag(r) == "tr"]
                    body.append(table(rows))
                elif tag(shape) == "sp":
                    kind = next((attr(x, "type") for x in shape.iter() if tag(x) == "ph"), "")
                    text = paragraphs(shape)
                    if kind in ("sldNum", "dt", "ftr") or not text:
                        continue
                    if kind in ("title", "ctrTitle") and not title:
                        title = " ".join(t for _, t in text)
                    else:
                        body.append("\n".join("  " * lvl + "- " + t for lvl, t in text))
            notes = next((f for f, kind in links(z, part).values() if kind.endswith("/notesSlide")), None)
            if notes in z.namelist():
                said = [t for shape in tree(z, notes).iter() if tag(shape) == "sp"
                        and any(tag(x) == "ph" and attr(x, "type") == "body" for x in shape.iter()) for _, t in paragraphs(shape)]
                if said:
                    body.append("Speaker notes: " + " ".join(said))
            body = [b for b in body if b]
            if title or body:
                out.append("\n\n".join([f"## Slide {n}" + (f": {title}" if title else "")] + body))
        return "\n\n".join(out)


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


def from_docx(path):
    with opened(path) as z:
        xml = z.read("word/document.xml").decode("utf8", errors="ignore")
    # Not what the page shows: deleted and moved-away words, link codes, and a second copy kept for older programs.
    xml = re.sub(r"<(w:delText|w:instrText|w:delInstrText|w:moveFrom|mc:Fallback)(?: [^>]*)?(?<!/)>.*?</\1>", "", xml, flags=re.S)
    xml = re.sub(r"<w:tab/>|<w:tab [^>]*/>", " ", re.sub(r"<w:tabs>.*?</w:tabs>", "", xml, flags=re.S))
    xml = re.sub(r"<w:noBreakHyphen ?/>", "-", xml)
    xml = re.sub(r"<w:sym [^>]*>", symbol, xml)
    xml = re.sub(r"</w:p>|<w:br/>|<w:br [^>]*/>", "\n", xml)
    return html.unescape(re.sub(r"<[^>]+>", "", xml))


def from_odt(path):
    """OpenDocument text or slides: paragraphs, headings and tables."""
    with opened(path) as z:
        if "META-INF/manifest.xml" in z.namelist() and b"encryption-data" in z.read("META-INF/manifest.xml"):
            raise Locked("it has a password. Save a copy without it, and drop that in.")
        root = tree(z, "content.xml")

    def words(e):
        s = e.text or ""
        for c in e:
            s += (" " if tag(c) in ("s", "tab") else "\n" if tag(c) == "line-break" else "" if tag(c) == "note" else words(c)) + (c.tail or "")
        return s

    out = []

    def walk(e, depth):
        for c in e:
            t = tag(c)
            if t == "h":
                out.append("#" * min(6, int(attr(c, "outline-level") or 1) + 1) + " " + words(c).strip())
            elif t == "p":
                out.append(("  " * (depth - 1) + "- " if depth else "") + words(c).strip())
            elif t == "table":
                out.append(table([[" ".join(words(p) for p in cell.iter() if tag(p) in ("p", "h")) for cell in row if tag(cell) == "table-cell"]
                                  for row in c.iter() if tag(row) == "table-row"]))
            elif t == "page":
                out.append(f"## {attr(c, 'name') or 'Slide'}")
                walk(c, depth)
            elif t not in ("tracked-changes", "forms"):
                walk(c, depth + (t == "list"))

    walk(root, 0)
    return "\n\n".join(x for x in out if x.strip(" -#"))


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
    out, stack, skip, uc, eat, raw = [], [], False, 1, 0, bytearray()

    def flush():
        if raw:
            out.append(raw.decode(code, errors="replace"))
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
            stack.append((skip, uc))
        elif brace == "}":
            skip, uc = stack.pop() if stack else (False, 1)
        elif sign == "*":
            skip = True
        elif sign and not skip:
            out.append({"~": " ", "_": "-", "-": ""}.get(sign, sign if sign in "\\{}" else "\n" if sign in "\r\n" else ""))
        elif word:
            word = word.lower() if word.lower() in RTF_SKIP else word
            if word in RTF_SKIP:
                skip = True
            elif word == "uc":
                uc = int(num or 1)
            elif word == "u" and num:
                if not skip:
                    out.append(chr(int(num) % 65536))
                eat = uc
            elif word in RTF_TEXT and not skip:
                out.append(RTF_TEXT[word])
        elif ch:
            if eat:
                eat -= 1
            elif not skip:
                out.append(ch)
    flush()
    whole = "".join(out).encode("utf-16", "surrogatepass").decode("utf-16", "replace")      # emoji come as two halves
    return re.sub(r"\n{3,}", "\n\n", whole)


def from_html_text(t):
    t = re.sub(r"(?is)<(script|style|head)\b.*?</\1\s*>|<!--.*?-->", "", t)
    t = re.sub(r"(?i)<h([1-6])\b[^>]*>", lambda m: "\n\n" + "#" * min(6, int(m.group(1)) + 1) + " ", t)
    t = re.sub(r"(?i)<li\b[^>]*>", "\n- ", t)
    t = re.sub(r"(?i)</t[dh]>", " | ", t)
    t = re.sub(r"(?i)<br\s*/?>|</(p|li|h\d|tr|div)>", "\n", t)
    return re.sub(r"\n\s*\n\s*\n+", "\n\n", html.unescape(re.sub(r"<[^>]+>", "", t))).strip()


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
        out = []
        for e in book.iter():
            if tag(e) == "itemref" and files.get(e.get("idref")) in names:
                out.append(from_html_text(z.read(files[e.get("idref")]).decode("utf8", errors="replace")))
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
            shared = ["".join(t.text or "" for t in plain_text(si)) for si in tree(z, "xl/sharedStrings.xml") if tag(si) == "si"]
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
    for e in si:
        if tag(e) == "t":
            yield e
        elif tag(e) == "r":
            yield from (t for t in e if tag(t) == "t")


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
        return "".join(t.text or "" for x in c if tag(x) == "is" for t in plain_text(x))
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
