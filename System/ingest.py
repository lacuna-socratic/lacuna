#!/usr/bin/env python3
"""Turns each new file in Inbox/ into a Markdown note in Sources/. Uses no AI, so it costs nothing.

  python3 System/ingest.py
  python3 System/ingest.py reread [--yes | --no]     older notes that lost a raised number
  python3 System/ingest.py plain "NOTE" ["NOTE" ...]  new notes with no exam results or misses in them: stop asking about them

- A .md file moves to Sources/<Subject>/ (a book or deck to its Books/ or Decks/ folder).
- PowerPoint, Word, Excel, OpenDocument, RTF, EPUB, web page, text, CSV and transcript (.vtt, .srt) files have
  their text copied into a note there, and the original moves to Library/<Subject>/ (kept out of git).
  System/formats.py reads them, with nothing to install.
- A PDF is converted if your computer has `pdftotext` (Poppler) or the `pypdf` Python package.
  Otherwise it stays in Inbox with a note on how to add one. Each page starts with a <!-- page N -->
  line, so search can cite the page, and bullets the PDF split over two lines are joined back.
  Then it prints a CLEAN-UP PLAN: the cover, copyright, social-media, blank and index pages and the
  running headers it could leave out. Nothing is left out until the student says OK and your AI runs
  python3 System/clean.py "<note>" --yes. The original PDF is never changed.
- Anything else (pictures, flashcard decks, older Office files) stays in Inbox, and it says what to do instead.
The subject comes from the file's name ("psych outline", "Contracts lecture"). A file whose name doesn't say it stays in Inbox and is listed as NEEDS A PLACE: System/organize.py helps your AI place it.
Every move is logged, so "undo the last organize" can put it back.
Each new note is listed in System/review-queue.md so your AI can log any scores or misses in it.

Until v0.7.1, and in a PDF until v0.8.0, a raised 9 after 10 was read as 109. System/lacuna.py names the notes that still have such a line, by reading
the originals in Library/ again. "reread --yes" corrects those lines, only after the student has said yes and only in a note
nobody has edited. In the others it shows the lines, for the student to decide.
"reread --no" leaves them and stops asking. What was checked is kept in System/.reread.json, so each file is read once.
"""
import collections, contextlib, hashlib, json, os, re, shutil, sys, time, unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vault import ROOT  # noqa: E402  the vault: this folder's parent, or with the plugin the folder you're in
import clean, formats, organize, pdftext, vault  # noqa: E402


def from_pdf(p):
    """The PDF's text with each page marked, so search can cite pages and clean.py can tidy them. None without a reader."""
    got = pdftext.read(p)
    if got is None:
        return None
    pages, unsure = got
    check = ", ".join(dict.fromkeys(f"{x} on page {n}" for n, x in unsure))
    if pdftext.blind():
        return ("*This computer's PDF reader can't tell a raised number from a plain one, so 10^9 may read as 109 here. "
                "Check numbers against the page.*\n\n" + mark_pages(pages)) if any(t.strip() for t in pages) else ""
    return (f"*Check against the page, because a raised number here may have lost its place: {check}.*\n\n" if check else "") + mark_pages(pages)


def both(p):
    """(what an older note should say, what an older version made of the file)."""
    if p.suffix.lower() != ".pdf":
        return formats.both(p)
    if pdftext.shutil.which("pdftotext") and not pdftext.gives_places():       # the two readings wouldn't line up
        raise LookupError(p.name)
    now, old = pdftext.read(p), pdftext.read(p, raised=False)
    if now is None or old is None:
        raise LookupError(p.name)
    return mark_pages(now[0]), mark_pages(old[0])


def mark_pages(pages):
    """Join PDF pages into one text, each starting with <!-- page N -->, with split bullets joined back."""
    if not any(t.strip() for t in pages):
        return ""
    return "\n\n".join(f"<!-- page {n} -->\n{clean.join_bullets(t).strip()}" for n, t in enumerate(pages, 1))


CONVERT = {**formats.CONVERT, ".pdf": from_pdf}


def free(path):
    """This path, with a number if something has it, or still waits on the queue under it (moved by hand before it was logged)."""
    n, out, listed = 2, path, {nfc(x) for x in on_queue(read_queue())}
    while out.exists() or nfc(organize.rel_of(out)) in listed:
        out = path.with_name(f"{path.stem} {n}{path.suffix}")
        n += 1
    return out


class CantRead(ValueError):
    pass


def convert(p, folder, batch):
    """Turn one file into a note in `folder`, keep the original in Library/<Subject>/, and return the note's path."""
    ext, sub = p.suffix.lower(), folder.relative_to(ROOT / "Sources").parts[0]
    if ext not in CONVERT:
        raise CantRead(formats.why_not(ext))
    try:
        text = CONVERT[ext](p)
    except formats.Locked as e:
        raise CantRead(str(e))
    except Exception as e:                               # a damaged file stays put; it mustn't stop the others
        raise CantRead(f"couldn't read it ({e.__class__.__name__}). Export it again as PDF or text.")
    if not text or not text.strip():
        raise CantRead("no text found. " + ("Install pdftotext (Mac: brew install poppler) or run: python3 -m pip install pypdf. If it's a scan, ask your AI to transcribe it into a .md note." if ext == ".pdf" else "Is it a scan? Ask your AI to transcribe it into a .md note."))
    dest, lib = free(folder / (p.stem + ".md")), free(ROOT / "Library" / sub / p.name)
    dest.parent.mkdir(parents=True, exist_ok=True)
    organize.log_move(batch, "note", "", organize.rel_of(dest))
    dest.write_text(f"# {p.stem}\n\n*Converted from `{p.name}` (original in Library/{sub}/). Pictures and layout don't carry over.*\n\n{text.strip()}\n", encoding="utf8")
    try:
        organize.move(p, lib, batch, "original")
    except (OSError, ValueError):
        dest.unlink()                                    # the file never left Inbox, so don't leave a second copy
        raise
    return organize.rel_of(dest)


QUEUE = ROOT / "System/review-queue.md"
SETTLED = ROOT / "System" / ".settled.json"


def nfc(x):
    return unicodedata.normalize("NFC", x)                # a Mac can write é as two signs


def fingerprint(p):
    """Names a file by what it says, so another one with the same name isn't taken for it."""
    return hashlib.sha256(p.read_bytes()).hexdigest()[:16]


def read_queue():
    text = QUEUE.read_text(encoding="utf8", errors="replace") if QUEUE.exists() else ""
    text = text or "# Review queue\n\nNew notes to check for scores or misses. Your AI clears each line once it's logged.\n\n"
    return text if text.endswith("\n") else text + "\n"


def on_queue(text):
    return [x[2:].strip() for x in text.splitlines() if x.startswith("- ")]


def read_settled():
    """(fingerprints of the files that need no more asking, {note on the queue: fingerprint of the file it came from})."""
    try:
        kept = json.loads(SETTLED.read_text(encoding="utf8"))
        done, came = kept["done"], kept["from"]
        return ([x for x in done if isinstance(x, str)] if isinstance(done, list) else [],
                {k: v for k, v in came.items() if isinstance(v, str)} if isinstance(came, dict) else {})
    except (OSError, ValueError, KeyError, TypeError):
        return [], {}


def write_settled(done, came):
    """False when it can't be saved: then a file filed again is asked about again, and nothing else is lost."""
    try:
        SETTLED.write_text(json.dumps({"done": done, "from": came}, indent=1) + "\n", encoding="utf8")
        return True
    except OSError:
        return False


def queue(added):
    """List new notes in System/review-queue.md, for the AI to check for scores and misses. `added` is {note: fingerprint of
    the file it came from}: one that was settled while it waited in Inbox is left out."""
    done, came = read_settled()
    new = {note: mark for note, mark in added.items() if mark not in done}
    if not new:
        return
    text = read_queue() + "".join(f"- {note}\n" for note in new)
    QUEUE.write_text(text, encoding="utf8")
    listed = set(on_queue(text))
    write_settled(done, {k: v for k, v in {**came, **new}.items() if k in listed})
    print("NO RESULTS IN IT? The Dashboard asks the student to log each new note until you settle it. If a note has no exam results or misses "
          f"in it (read its first lines if the name doesn't say), run: {vault.command('ingest')} plain \"<note>\" \"<note>\". "
          "Log the others with the lacuna-sync skill.")


def came_from(p):
    """The fingerprint of the file a note was made from, or of the note itself. None when it could be one of several."""
    made = made_from(p.read_text(encoding="utf8", errors="ignore")) if p.suffix.lower() == ".md" else None
    marks = {fingerprint(x) for x in (originals(*made) or [p] if made else [p])}
    return marks.pop() if len(marks) == 1 else None


def settle(file):
    """This file's results are saved, or it has none: stop asking about it, now and if it's filed later or again.
    `file` is a path on the queue, or a file in Inbox/ or Sources/. Returns what went wrong, or ""."""
    rel, root = nfc(str(file)).strip().replace("\\", "/"), nfc(ROOT.as_posix()).rstrip("/") + "/"
    rel = os.path.normpath(rel[len(root):] if rel.startswith(root) else rel).replace("\\", "/")
    text, (done, came) = read_queue(), read_settled()
    listed = on_queue(text)
    line = next((x for x in listed if nfc(x) == rel), None)
    if sum(nfc(x) == rel for x in listed) > 1:
        return "it's on the queue twice, so two files had this name. Find the other in Sources, log what it holds, then take both lines out of System/review-queue.md"
    path, mark = ROOT / (line or rel), came.get(line)
    try:
        there = rel.startswith(("Inbox/", "Sources/")) and path.is_file()
        if not line and not there:
            return "there's no such file in Inbox or Sources, or on the queue. Send its path as System/review-queue.md lists it"
        if not mark and there:
            mark = came_from(path)
    except (OSError, ValueError):                         # locked, or a name no file can have
        if not line:
            return "it can't be read"
    off = {x for x in listed if x == line or mark and came.get(x) == mark}      # the same file, wherever its note was moved to
    lost = [x for x in listed if not (ROOT / x).exists()]
    if not off and mark not in done and lost and rel.startswith("Sources/"):
        return f"it isn't on the queue under that name. If it's one of these, moved or renamed by hand, take that line out of System/review-queue.md: {', '.join(lost)}"
    marks = {mark, fingerprint(path)} if rel.startswith("Inbox/") and there else {mark}      # a converted note put back there is filed as it is
    done += sorted(marks - {None, *done})
    kept = write_settled(done, {k: v for k, v in came.items() if k not in off})
    if off:
        QUEUE.write_text("".join(x + "\n" for x in text.splitlines() if not (x.startswith("- ") and x[2:].strip() in off)), encoding="utf8")
    return "" if off or kept else "System/.settled.json can't be written, so it may be asked about again"


def plain(files):
    """Notes with nothing to log."""
    if not files:
        print("PROBLEM: name the notes, as the queue lists them: ingest.py plain \"Sources/...\"")
        return 1
    with vault.one_at_a_time():
        wrong = {f: why for f, why in ((f, settle(f)) for f in files) if why}
    print(f"Settled {len(files) - len(wrong)} note(s).")
    for f, why in wrong.items():
        print(f"PROBLEM: {f}: {why}")
    organize.rebuild()
    return int(bool(wrong))


# ---------------------------------------------------------------- notes made before raised numbers were kept

REREAD = ROOT / "System" / ".reread.json"
MADE_FROM = re.compile(r"^\*Converted from `([^`/\\]+)` \(original in Library/([^/\\\n]+)/\)", re.M)
CAN_RAISE = {ext for ext, how in formats.CONVERT.items() if how not in (formats.text_of, formats.from_table, formats.from_captions)} | {".pdf"}


def lines_of(text):
    """A note's lines, whichever computer ended them."""
    return re.split(r"\r\n|\r|\n", text)


def made_from(text):
    """(the original's name, its subject), from the line at the top of a note made from a file, or None."""
    m = MADE_FROM.search("\n".join(lines_of(text)))
    return m.groups() if m else None


def originals(name, sub):
    """The files in Library/ a note with this line could be from: a second one with the same name was given a number."""
    first = ROOT / "Library" / sub / name
    numbered = re.compile(re.escape(nfc(first.stem)) + r"( \d+)?" + re.escape(first.suffix))
    return sorted(p for p in first.parent.iterdir() if numbered.fullmatch(nfc(p.name)) and p.is_file()) if first.parent.is_dir() else []


def lost_in(text):
    """({line: what it should say}, [(line, what the original has)]) for one note, from the file in Library/ it was made from.
    LookupError when that can't be read.

    Only a note nobody has edited, word for word what an older version wrote, is in the first: then there is no doubt. In any
    other, a number may be the student's own, or the note may belong to a second file with the same name (it was given a
    number, and notes get renamed), so the lines that could be wrong are in the second, for them to look at."""
    name, sub = made_from(text)
    files = originals(name, sub)
    if not files:
        raise LookupError(name)
    got = [[[x.strip() for x in t.strip().split("\n")] for t in read_both(p)] for p in files]
    if all(now == old for now, old in got):
        return {}, []
    mine = [x.strip() for x in lines_of(text)]
    top = next(i for i, x in enumerate(mine) if MADE_FROM.match(x)) + 1
    while top < len(mine) and not mine[top]:
        top += 1
    end = len(mine)
    while end > top and not mine[end - 1]:
        end -= 1
    whole = [[x.strip() for x in as_now(p).strip().split("\n")] for p in files]
    if mine[top:end] in whole and not any(old == mine[top:end] != now for now, old in got):      # made by this version, which keeps every raised number
        return {}, []
    exact = [now for now, old in got if old == mine[top:end]]
    if exact and all(now == exact[0] for now in exact):
        return {top + i: b for i, (a, b) in enumerate(zip(mine[top:end], exact[0])) if a != b}, []
    near = max(range(len(got)), key=lambda i: (len(set(mine) & {*got[i][0], *got[i][1]}), got[i][0] != got[i][1]))
    return {}, suspects(mine, got[near], set(whole[near]))


def suspects(mine, read, right):
    """[(line, what the original has)] for lines of an edited note that may have lost a raised number. `right` are the lines
    as this version reads them, footnotes and diagrams included."""
    def numbers(x):
        return set(re.findall(r"(?<!\d)(?:\d+[-\u2212\u2013]\d+|\d{2,})(?!\d)", x))

    here, whole, lost, fine = collections.Counter(mine), {}, {}, set()
    for a, b in zip(read[1], read[0]):
        if a == b:
            fine |= numbers(a)
        elif here[b] > 0:                                # this one is right already
            here[b] -= 1
        else:
            whole.setdefault(a, b)
            for x in numbers(a) - numbers(b):
                lost.setdefault(x, []).append((set(re.findall(r"[^\W\d_]{2,}", a)), b))
    out = []
    for n, x in enumerate(mine):
        if x in right and x not in whole:
            continue
        words = set(re.findall(r"[^\W\d_]{2,}", x))
        # The same line, or one of theirs with that number: not when it also stands in the original as it is, unless the words fit.
        found = whole.get(x) or next((b for d in sorted(numbers(x) & set(lost)) for ws, b in lost[d][:50] if d not in fine or ws & words), None)
        if found:
            out.append((n, found))
    return out


def read_both(p):
    """(what a file says, what an older version made of it)."""
    try:
        return both(p)
    except Exception as e:                               # locked or damaged since
        raise LookupError(p.name) from e


def as_now(p):
    """What this version makes of a file."""
    try:
        return CONVERT[p.suffix.lower()](p) or ""
    except Exception as e:
        raise LookupError(p.name) from e


def look_again(seconds=None, left_too=False):
    """(notes with a line that lost a raised number, notes that couldn't be checked, what's known about every note). Reads
    each original once. With a time limit, the rest wait for next time. A note is left out once the student has said no,
    unless left_too."""
    try:
        kept = json.loads(REREAD.read_text(encoding="utf8"))
        kept = {k: v for k, v in kept.items() if isinstance(v, list) and [type(x) for x in v] == [int, int, str, str]} if isinstance(kept, dict) else {}
    except (OSError, ValueError):
        kept = {}
    until, seen, wrong, unread = time.monotonic() + (seconds or 1e9), {}, [], []
    here = set(organize.notes())
    refused = {v[3] for k, v in kept.items() if v[2] == "leave" and k not in here}           # the note was renamed or moved since
    for rel in sorted(here):
        path, was = ROOT / rel, kept.get(rel)
        try:
            mark = [path.stat().st_size, path.stat().st_mtime_ns]
            if was and (was[:2] == mark and was[2:] != ["fine", ""] or was[2] == "leave"):     # v0.7.1 wrote "" for a PDF
                seen[rel] = was
            else:
                with open(path, encoding="utf8", errors="replace") as f:
                    of = made_from(f.read(20000))
                if not of or Path(of[0]).suffix.lower() not in CAN_RAISE:
                    seen[rel] = [*mark, "fine", "-"]
                elif "/".join(of) in refused:
                    seen[rel] = [*mark, "leave", "/".join(of)]
                elif time.monotonic() < until:
                    lost = any(lost_in(path.read_text(encoding="utf8", errors="replace")))
                    seen[rel] = [*mark, "wrong" if lost else "fine", "/".join(of)]
        except (OSError, LookupError):                   # can't be checked now, so it's looked at again next time
            unread.append(rel)
            continue
        if rel in seen and seen[rel][2] in ("wrong", "leave" if left_too else "wrong"):
            wrong.append(rel)
    if seen != kept:
        keep(seen)
    return wrong, unread, seen


def keep(seen):
    new = REREAD.with_name(f"{REREAD.name}.{os.getpid()}")
    try:
        new.write_text(json.dumps(seen, ensure_ascii=False) + "\n", encoding="utf8")
        os.replace(new, REREAD)
        return True
    except OSError:
        with contextlib.suppress(OSError):
            new.unlink()
        return False


def lost_numbers():
    """One line for the AI when notes still have a raised number that was lost, or ""."""
    wrong, _, _ = look_again(seconds=2)
    if not wrong:
        return ""
    more = f" and {len(wrong) - 5} more" if len(wrong) > 5 else ""
    return (f"ASK THE STUDENT: an older version of Lacuna lost raised numbers when it made {len(wrong)} of their notes, so 10^9 may read as 109: "
            f"{', '.join(wrong[:5])}{more}. Until it's fixed, check any number from there. Offer to correct them from the original files; in notes the student has edited, it only shows which lines to check. "
            f"On a yes, run: {vault.command('ingest')} reread --yes  On a no: {vault.command('ingest')} reread --no")


def reread(argv):
    wrong, unread, seen = look_again(left_too="--no" not in argv)
    for rel in unread:
        print(f"COULDN'T CHECK: {rel}. The file it was made from isn't in Library/, or can't be read")
    if not wrong:
        print("No other note has a line that lost a raised number." if unread else "No note has a line that lost a raised number.")
        return 0
    if "--no" in argv:
        ok = keep({k: [*v[:2], "leave", v[3]] if k in wrong else v for k, v in seen.items()})
        print(f"Left as they are: {', '.join(wrong)}. " + ("I won't ask about them again." if ok else "This couldn't be written down, so I'll ask again."))
        return 0
    yes, left = "--yes" in argv, 0
    for rel in wrong:
        path = (ROOT / rel).resolve()                    # a note can be a link to a file kept elsewhere
        try:
            text = path.read_bytes().decode("utf8", errors="surrogateescape")
            todo, by_hand = lost_in(text)
        except (OSError, LookupError):
            print(f"PROBLEM: {rel} or its original can't be read now")
            continue
        lines = re.split(r"(\r\n|\r|\n)", text)          # every other one is how the line ends
        left += len(todo)
        if yes and todo:
            for n, right in todo.items():
                lines[2 * n] = lines[2 * n].replace(lines[2 * n].strip(), right, 1)
            new = path.with_name(f".{path.name}.{os.getpid()}")
            try:
                new.write_bytes("".join(lines).encode("utf8", errors="surrogateescape"))
                shutil.copymode(path, new)
                os.replace(new, path)
            except OSError as e:
                with contextlib.suppress(OSError):
                    new.unlink()
                print(f"PROBLEM: {rel} couldn't be changed ({e.strerror or e})")
                continue
            print(f"Fixed {len(todo)} line{'s' if len(todo) != 1 else ''} in {rel}")
        elif todo:
            print(f"{rel}: {len(todo)} line(s)")
            for n in sorted(todo)[:3]:
                print(f"  line {n + 1}: {show(lines[2 * n])}\n    should be: {show(todo[n])}")
        for n, right in by_hand:
            print(f"CHECK BY HAND: {rel} line {n + 1}: {show(lines[2 * n])}\n    the original has: {show(right)}")
        if yes and by_hand:                              # they've been told, so it isn't raised every session
            seen[rel] = [path.stat().st_size, path.stat().st_mtime_ns, "leave", seen[rel][3]]
            keep(seen)
    if left and not yes:
        print(f"Nothing is changed yet. If the student says yes, run: {vault.command('ingest')} reread --yes")
    return 0


def show(line):
    return line.strip().encode("utf8", "replace").decode("utf8")[:160]


def clean_up_plans(added):
    for d in added:
        head, pages = clean.split((ROOT / d).read_text(encoding="utf8", errors="ignore"))
        if pages:
            drop, found, example = clean.plan(pages)
            if drop or found:
                print()
                print("\n".join(clean.describe(d, pages, drop, found, example)))


def main(argv=()):
    if vault.not_a_vault():
        print(vault.not_a_vault())
        return 1
    if argv[:1] == ["reread"]:
        return reread(argv[1:])
    if argv[:1] == ["plain"]:
        return plain(argv[1:])
    inbox = ROOT / "Inbox"
    subs, batch = organize.subjects(), organize.new_batch()
    done, left, unsure, marks = [], [], [], {}
    for p in [inbox / name for name in organize.waiting()]:
        if p.is_symlink():
            continue
        if p.is_dir():
            unsure.append(f"{p.name}/ (a folder)")
            continue
        ext = p.suffix.lower()
        if ext != ".md" and ext not in CONVERT:
            left.append(f"{p.name}: {formats.why_not(ext)}")
            continue
        sub, kind = organize.guess(f"Inbox/{p.name}", subs)
        big = organize.big_subjects(organize.notes())
        if not sub or (not kind and organize.needs_kind(sub, big)):
            unsure.append(p.name + (f"  (subject: {sub})" if sub else "") + (f"  (kind: {kind})" if kind else ""))
            continue
        folder = organize.home(sub, kind, big)
        try:
            mark = fingerprint(p)
            if ext == ".md":
                dest = free(folder / p.name)
                organize.move(p, dest, batch)
                done.append(organize.rel_of(dest))
            else:
                done.append(convert(p, folder, batch))
            marks[done[-1]] = mark
        except (OSError, ValueError) as e:
            left.append(f"{p.name}: {e}")
    for d in done:
        print("Added", d)
    queue(marks)
    clean_up_plans(done)
    for x in left:
        print("LEFT IN INBOX:", x)
    for x in unsure:
        print("NEEDS A PLACE:", x)
    if unsure:
        print(f"Next: {vault.command('organize')} look, then place each one and show the student the plan before moving anything.")
    if not done and not left and not unsure:
        print("Inbox is empty.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
