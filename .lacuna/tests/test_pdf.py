"""Tests for raised numbers in PDFs (System/pdftext.py): 10 with a raised 9 must never read as 109, and a right number must never change."""
import importlib.util
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from test_engine import REPO, Vault

sys.path.insert(0, str(REPO / "System"))
import pdftext  # noqa: E402

UP, LOW = (8, 4.5), (8, -2)                               # (size, how far above the line)


def pdf(*pages, rise=False):
    """A PDF in Courier, where every sign is 0.6 wide. A page is a list of lines, or a tuple of
    columns that are, and a line is a list of texts or (text, (size, height))."""
    objs, kids = ["<< /Type /Catalog /Pages 2 0 R >>", ""], []
    objs.append("<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>")
    for lines in pages:
        ops = ["BT"]
        for left, top, line in [(60.0 + 260 * c, 740 - (14 if isinstance(lines, tuple) else 24) * n, line) for c, column in enumerate(lines if isinstance(lines, tuple) else (lines,)) for n, line in enumerate(column)]:
            x, y = left, top
            if rise:
                ops.append(f"1 0 0 1 {x} {y} Tm")
            for part in line if isinstance(line, list) else [line]:
                text, (size, high) = part if isinstance(part, tuple) else (part, (12, 0))
                safe = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
                ops.append(f"/F1 {size} Tf {high} Ts ({safe}) Tj" if rise else f"/F1 {size} Tf 1 0 0 1 {x:.2f} {y + high} Tm ({safe}) Tj")
                x += 0.6 * size * len(text)
        stream = "\n".join(ops + ["ET"])
        objs.append(f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream")
        objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 3 0 R >> >> /Contents {len(objs)} 0 R >>")
        kids.append(f"{len(objs)} 0 R")
    objs[1] = f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(kids)} >>"
    out, at = "%PDF-1.4\n", []
    for n, o in enumerate(objs, 1):
        at.append(len(out))
        out += f"{n} 0 obj\n{o}\nendobj\n"
    start = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n" + "".join(f"{x:010} 00000 n \n" for x in at)
    return (out + f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n").encode("latin-1")


# Git for Windows brings a pdftotext of its own, which can't say where words sit. It isn't the one tested here.
READERS = [name for name, there in (("pdftotext", shutil.which("pdftotext") and pdftext.gives_places()), ("pypdf", importlib.util.find_spec("pypdf"))) if there]


@unittest.skipUnless(READERS, "needs pdftotext or pypdf, like a student's computer")
class RaisedPdfTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def read(self, *pages, reader=None, **how):
        path = Path(self.tmp.name) / "a.pdf"
        path.write_bytes(pdf(*pages, **how))
        with mock.patch.object(pdftext.shutil, "which", (lambda x: None) if reader == "pypdf" else shutil.which):
            return pdftext.read(path)

    def each(self, *pages, want, unsure=()):
        for reader in READERS:
            with self.subTest(reader=reader):
                got, left = self.read(*pages, reader=reader)
                self.assertEqual([" ".join(x.split()) for x in got[0].splitlines() if x.strip()], want)
                self.assertEqual(left, list(unsure))

    def test_a_raised_number_keeps_its_place(self):
        self.each([["Platelets below 150 x 10", ("9", UP), "/L are low"], ["Hydrogen 10", ("-3", UP), " M"], ["Na", ("+", UP), " and Ca", ("2+", UP), " fall"], ["Area 5 m", ("2", UP)]],
                  want=["Platelets below 150 x 10^9/L are low", "Hydrogen 10^-3 M", "Na^+ and Ca^2+ fall", "Area 5 m^2"])

    def test_a_raised_number_in_several_pieces(self):
        self.each([["d", ("-", UP), ("0", UP), (".", UP), ("5", UP), " kg"], ["x", ("a", UP), (".", UP), " end"]], want=["d^-0.5 kg", "xa. end"])

    def test_a_right_number_never_changes(self):
        lines = ["Room 109/L and 105 mg", ["H", ("2", LOW), "O and CO", ("2", LOW), " here"], ["The 1", ("st", UP), " dose"], ["Dose ", ("5 mg", (8, 0)), " now"]]
        self.each(lines, want=["Room 109/L and 105 mg", "H2O and CO2 here", "The 1st dose", "Dose 5 mg now"])

    def test_the_same_signs_raised_and_not(self):
        """109/L stands twice on the page and only one is a power."""
        self.each([["Platelets were 10", ("9", UP), "/L today"], "Ward 109/L is closed"], want=["Platelets were 10^9/L today", "Ward 109/L is closed"])

    def test_a_fraction_is_not_a_power(self):
        for reader in READERS:
            got, _ = self.read([["Give 1", ("1", UP), "/", ("2", LOW), " cups"]], reader=reader)
            self.assertNotIn("^", got[0])

    def test_two_numbers_that_cannot_be_told_apart_are_named(self):
        """The same words round both, and only one raised: neither is changed, and the note says to look."""
        if "pdftotext" in READERS:
            got, left = self.read([["about 10", ("9", UP), " per litre"], "about 109 per litre"], reader="pdftotext")
            self.assertNotIn("^", got[0])
            self.assertEqual(left, [(1, "10^9")])

    def test_a_real_number_is_never_marked_for_one_that_was_split(self):
        """pdftotext can put a space inside the raised number and glue a sign to a real one, so there's one 109 on each side."""
        def gap(size):
            return " ", (size / 0.6, 0)
        for page in ([["Count was 10", gap(0.6), ("9", UP), " per litre"], ["HR in room 109", gap(0.6), "%", " today"]],
                     [["Count was 10", gap(1.0), ("9", UP), " per litre"], ["HR in room 109", gap(1.0), "%", " today"]],
                     [["Count was 10", ("9", (8, 7)), " per litre"], ["Dose for ward 109", ("a", UP), " today"]]):
            for reader in READERS:
                with self.subTest(reader=reader, page=page):
                    got, _ = self.read(page, reader=reader)
                    self.assertNotIn("^", next(x for x in got[0].splitlines() if "ward" in x or "room" in x))

    def test_columns_do_not_stop_a_raised_number(self):
        if "pdftotext" in READERS:
            page = [["Platelets 10", ("9", UP), "/L low          Sodium 140 is fine"], ["Second line here          Room 12 is closed"]]
            self.assertIn("10^9/L", self.read(page, reader="pdftotext")[0][0])

    def test_two_columns_with_the_same_words_beside_a_number(self):
        """pdftotext gives the places column by column and the text row by row, so the word before a number differs."""
        page = (["Dose of heparin", "105 units per day", "then recheck"], ["Positive urine culture", ["10", ("5", UP), " units per mL"], "clean catch"])
        for reader in READERS:
            with self.subTest(reader=reader):
                got, _ = self.read(page, reader=reader)
                self.assertIn("105 units per day", got[0])
                self.assertIn("10^5 units per mL", got[0])
        for page in ([["Culture of 10", (" ", (1.5, 0)), ("9", UP), (" ", (1.5, 0)), "/L now"], "of 109 beds"], ["of 109 beds", ["of 10", (" ", (1.5, 0)), ("9", UP), " beds"]]):
            for reader in READERS:
                self.assertIn("of 109 beds", self.read(page, reader=reader)[0][0])

    def test_a_raised_fraction_in_pieces(self):
        for parts in (("1", "/", "2"), ("1/", "2"), ("1", "/2")):
            for reader in READERS:
                with self.subTest(reader=reader, parts=parts):
                    got, left = self.read([["Give 1", *((x, UP) for x in parts), " cups"]], reader=reader)
                    self.assertNotIn("^", got[0])
                    self.assertEqual(left, [(1, "11/2")])

    def test_a_fraction_raised_whole_is_named_not_made_a_power(self):
        for reader in READERS:
            with self.subTest(reader=reader):
                got, left = self.read([["Give 1", ("1/2", UP), " cups"]], reader=reader)
                self.assertNotIn("^", got[0])
                self.assertEqual(left, [(1, "11/2")])

    def test_many_words_in_one_column_are_quick(self):
        import time
        words = [w for i in range(12000) for w in ((10.0, i * 0.06, 20.0, i * 0.06 + 0.05, "10"), (20.0, i * 0.06 - 0.01, 24.0, i * 0.06 + 0.02, "9"))]
        start = time.monotonic()
        pdftext.joined(words)
        self.assertLess(time.monotonic() - start, 3)

    def test_raised_by_the_text_rise_setting(self):
        """Word and TeX move the line; some programs use a setting that pypdf doesn't report."""
        lines = [["Platelets 10", ("9", UP), "/L"], ["Room 109/L stays"]]
        if "pdftotext" in READERS:
            got, left = self.read(lines, reader="pdftotext", rise=True)
            self.assertIn("10^9/L", got[0])
            self.assertIn("Room 109/L", got[0])
            self.assertEqual(left, [])
        if "pypdf" in READERS:
            got, left = self.read(lines, reader="pypdf", rise=True)
            self.assertIn("Room 109/L", got[0])
            self.assertTrue("10^9/L" in got[0] or left == [(1, "109/L")], (got, left))

    def test_each_page_by_itself(self):
        got, _ = self.read(["Room 109/L"], [["Count 10", ("9", UP), "/L"]], ["Room 109/L"])
        self.assertEqual([("^" in p) for p in got], [False, True, False])


@unittest.skipUnless(READERS, "needs pdftotext or pypdf, like a student's computer")
class ImportTest(unittest.TestCase):
    def setUp(self):
        self.v = Vault()
        self.addCleanup(self.v.close)
        self.v.run("lacuna.py", "setup", "--defaults")

    @unittest.skipUnless("pdftotext" in READERS, "needs pdftotext")
    def test_a_pdftotext_that_cannot_give_places(self):
        """Like the one in Git for Windows: use pypdf, or say in the note that raised numbers may be lost."""
        import ingest
        path = self.v.dir / "counts.pdf"
        path.write_bytes(pdf([["Platelets 10", ("9", UP), "/L"]]))
        real = pdftext.poppler
        with mock.patch.object(pdftext, "gives_places", lambda: False), mock.patch.object(pdftext, "poppler", lambda p, how: "" if how == "-bbox" else real(p, how)):
            with mock.patch.dict(sys.modules, {"pypdf": None}):
                got = ingest.from_pdf(path)
                self.assertIn("Platelets 109/L", got)
                self.assertIn("can't tell a raised number", got)
            if "pypdf" in READERS:
                got = ingest.from_pdf(path)
                self.assertIn("Platelets 10^9/L", got)
                self.assertNotIn("can't tell", got)
            with self.assertRaises(LookupError):         # an older note can't be checked, and must not be called fine
                ingest.both(path)

    def test_a_new_note_has_the_raised_number(self):
        (self.v.dir / "Inbox/Cardiovascular counts.pdf").write_bytes(pdf([["Platelets 10", ("9", UP), "/L"]]))
        self.assertIn("Added", self.v.run("ingest.py").stdout)
        self.assertIn("Platelets 10^9/L", self.v.read("Sources/Cardiovascular/Cardiovascular counts.md"))

    def test_an_older_note_is_named_and_corrected_on_a_yes(self):
        """Also one v0.7.1 had looked at, when PDFs weren't checked."""
        import json
        lib = self.v.dir / "Library/Cardiovascular/Counts.pdf"
        lib.parent.mkdir(parents=True)
        lib.write_bytes(pdf([["Platelets 10", ("9", UP), "/L"], "Room 109/L"], ["Page two"]))
        note = self.v.dir / "Sources/Cardiovascular/Counts.md"
        note.parent.mkdir(parents=True)
        pages = [p.replace("^", "") for p in pdftext.read(lib)[0]]
        import ingest
        note.write_text("# Counts\n\n*Converted from `Counts.pdf` (original in Library/Cardiovascular/). Pictures and layout don't carry over.*\n\n"
                        + ingest.mark_pages(pages).strip() + "\n", encoding="utf8")
        at = note.stat()
        (self.v.dir / "System/.reread.json").write_text(json.dumps({"Sources/Cardiovascular/Counts.md": [at.st_size, at.st_mtime_ns, "fine", ""]}), encoding="utf8")
        self.assertIn("Counts.md", self.v.run("lacuna.py").stdout)
        out = self.v.run("ingest.py", "reread", "--yes").stdout
        self.assertIn("Fixed 1 line", out)
        text = note.read_text(encoding="utf8")
        self.assertIn("Platelets 10^9/L", text)
        self.assertIn("Room 109/L", text)
        self.assertNotIn("Counts.md", self.v.run("lacuna.py").stdout)


if __name__ == "__main__":
    unittest.main()
