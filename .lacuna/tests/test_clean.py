"""Tests for clean.py: tidying a note converted from a PDF. The rule that matters most: never leave out a real page.
Every page here is made up for the test; none comes from a real book."""
import shutil
import unittest

from test_engine import Vault  # also puts System/ on sys.path
import clean  # noqa: E402
import ingest  # noqa: E402

FOOTER = "(c) 2026 Example Press. All rights reserved."
HEADER = "Example Review · Chapter {n}"


def content(n):
    return (f"Topic {n}\n"
            f"- A patient with finding {n} needs the first test before any treatment is started.\n"
            f"- The second step depends on the result of the first test and the vital signs.\n")


def book(middle=None, total=30):
    """Pages of a made-up book: cover, copyright, content with a running header and footer, then an index."""
    pages = ["Example Review\nSecond Edition\nA. Author",
             "Copyright (c) 2026 Example Press\nAll rights reserved. No part of this book may be copied.\nISBN 000-0-00-000000-0\nPrinted in Nowhere"]
    for n in range(3, total - 1):
        pages.append(f"{HEADER.format(n=n)}\n{content(n)}\n{FOOTER}\n{n}")
    index = "Index\n" + "\n".join(f"Finding {i}, {i}, {i + 40}" for i in range(1, 16))
    index2 = "\n".join(f"Treatment {i}, {i + 2}-{i + 4}" for i in range(1, 16))
    pages += [index, index2]
    if middle:
        for at, text in middle.items():
            pages[at] = text
    return list(enumerate(pages, 1))


def dropped(pages):
    return {n: reason for n, reason, _ in clean.plan(pages)[0]}


class PlanTest(unittest.TestCase):
    def test_finds_cover_copyright_and_index(self):
        d = dropped(book())
        self.assertEqual(d.get(1), "cover or title page")
        self.assertEqual(d.get(2), "copyright page")
        self.assertEqual(d.get(29), "book index")
        self.assertEqual(d.get(30), "book index")
        self.assertEqual(set(d), {1, 2, 29, 30})

    def test_running_header_footer_and_page_numbers(self):
        _, found, example = clean.plan(book())
        lines = set(example.values())
        self.assertIn(FOOTER, lines)
        self.assertTrue(any(x.startswith("Example Review · Chapter") for x in lines))
        self.assertTrue(any(x.isdigit() for x in lines))

    def test_copyright_footer_on_every_page_drops_no_page(self):
        # The footer names the copyright and "all rights reserved" on every page: that is a footer, not a copyright page.
        d = dropped(book())
        self.assertFalse(any(3 <= n <= 28 for n in d))

    def test_short_page_with_one_table_is_kept(self):
        table = "Drug        Level       Note\nLithium     0.6-1.2     narrow range\nDigoxin     0.5-0.9     check potassium"
        self.assertNotIn(15, dropped(book({14: table})))

    def test_short_table_near_the_front_is_not_a_cover(self):
        table = "Lab      Normal\nSodium   135-145\nPotassium   3.5-5.0"
        self.assertNotIn(2, dropped(book({1: table})))

    def test_short_formula_page_near_the_front_is_not_a_cover(self):
        self.assertNotIn(3, dropped(book({2: "Key formula\nA-a gradient = PAO2 - PaO2"})))

    def test_short_page_with_a_sentence_is_kept(self):
        page = "Never give potassium-free fluids to a patient whose potassium is already falling fast."
        self.assertNotIn(2, dropped(book({1: page})))
        self.assertNotIn(16, dropped(book({15: page})))

    def test_section_title_at_the_top_of_one_page_is_kept(self):
        pages = book({9: "Acid-base disorders\n" + content(10)})
        _, found, _ = clean.plan(pages)
        self.assertNotIn(clean.key("Acid-base disorders"), found)

    def test_blank_and_page_number_only_pages(self):
        d = dropped(book({10: "", 11: "   12  "}))
        self.assertEqual(d.get(11), "blank")
        self.assertEqual(d.get(12), "blank")

    def test_social_media_page(self):
        page = "Follow us!\nInstagram: @examplereview\nYouTube: Example Review\nTikTok: @examplereview"
        self.assertEqual(dropped(book({26: page})).get(27), "social media page")

    def test_one_mention_of_a_platform_is_kept(self):
        page = "A teaching video on YouTube shows the maneuver, but the exam asks for the next step after it."
        self.assertNotIn(27, dropped(book({26: page})))

    def test_lab_table_at_the_back_is_not_an_index(self):
        labs = "\n".join(f"Lab value {i}    {i}.0-{i + 1}.5" for i in range(15))
        d = dropped(book({27: labs, 28: labs}))
        self.assertNotIn(28, d)
        self.assertNotIn(29, d)

    def test_index_needs_its_heading(self):
        no_heading = "\n".join(f"Finding {i}, {i}, {i + 40}" for i in range(1, 16))
        d = dropped(book({28: no_heading, 29: no_heading}))
        self.assertNotIn(29, d)
        self.assertNotIn(30, d)

    def test_index_like_page_in_the_front_half_is_kept(self):
        index = "Index\n" + "\n".join(f"Finding {i}, {i}, {i + 40}" for i in range(1, 16))
        self.assertNotIn(6, dropped(book({5: index})))

    def test_short_book_has_no_headers(self):
        pages = [(1, "Line A\nfact one is here"), (2, "Line A\nfact two is here"), (3, "Line A\nfact three")]
        self.assertEqual(clean.headers(pages), {})


class ApplyTest(unittest.TestCase):
    def note(self, pages):
        return clean.join("# Example\n\n*Converted from `Example.pdf`.*", pages)

    def test_apply_leaves_out_planned_pages_and_keeps_facts(self):
        new, record = clean.apply(self.note(book()))
        _, kept = clean.split(new)
        self.assertEqual([n for n, _ in kept], list(range(3, 29)))
        self.assertIn("left out pages 1-2, 29-30", record)
        self.assertNotIn(FOOTER, new)
        self.assertNotIn("Example Review · Chapter", new)
        for n in range(3, 29):
            self.assertIn(f"finding {n} needs the first test", new)

    def test_keep_and_keep_headers(self):
        new, record = clean.apply(self.note(book()), keep=[2, 29], keep_headers=True)
        _, kept = clean.split(new)
        self.assertIn(2, [n for n, _ in kept])
        self.assertIn(29, [n for n, _ in kept])
        self.assertIn(FOOTER, new)

    def test_second_run_changes_nothing(self):
        once, _ = clean.apply(self.note(book()))
        twice, record = clean.apply(once)
        self.assertIsNone(record)
        self.assertEqual(once, twice)


class BulletTest(unittest.TestCase):
    def test_split_bullet_is_joined(self):
        text = "• Replace potassium before\n  insulin when it is low\n• Next point."
        self.assertEqual(clean.join_bullets(text), "- Replace potassium before insulin when it is low\n- Next point.")

    def test_new_sentence_and_table_are_not_joined(self):
        text = "- First point ends here.\nanother line\n- Item\nDrug    Dose    Note"
        out = clean.join_bullets(text).splitlines()
        self.assertIn("another line", out)
        self.assertIn("Drug    Dose    Note", out)

    def test_capitalized_line_is_not_joined(self):
        self.assertEqual(clean.join_bullets("- An item\nHeading Below").splitlines(), ["- An item", "Heading Below"])


class CommandTest(unittest.TestCase):
    def setUp(self):
        self.v = Vault()
        self.v.run("lacuna.py", "setup", "--defaults")
        self.rel = "Sources/General/Example.md"
        (self.v.dir / self.rel).parent.mkdir(parents=True, exist_ok=True)
        (self.v.dir / self.rel).write_text(clean.join("# Example", book()), encoding="utf8")
        (self.v.dir / "Library/General").mkdir(parents=True, exist_ok=True)
        (self.v.dir / "Library/General/Example.pdf").write_bytes(b"%PDF-1.4 original")

    def tearDown(self):
        self.v.close()

    def test_plan_changes_nothing(self):
        before = self.v.read(self.rel)
        r = self.v.run("clean.py", self.rel)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("CLEAN-UP PLAN", r.stdout)
        self.assertIn("copyright page", r.stdout)
        self.assertIn("--yes", r.stdout)
        self.assertEqual(self.v.read(self.rel), before)

    def test_yes_with_keep(self):
        r = self.v.run("clean.py", self.rel, "--yes", "--keep", "1-2")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("TIDIED", r.stdout)
        _, kept = clean.split(self.v.read(self.rel))
        self.assertEqual([n for n, _ in kept], list(range(1, 29)))
        self.assertEqual((self.v.dir / "Library/General/Example.pdf").read_bytes(), b"%PDF-1.4 original")

    def test_refuses_anything_outside_sources(self):
        for target in ("Library/General/Example.pdf", "System/config.json", "../outside.md"):
            r = self.v.run("clean.py", target, "--yes")
            self.assertNotEqual(r.returncode, 0, target)
            self.assertIn("NOTHING CHANGED", r.stdout)
        self.assertEqual((self.v.dir / "Library/General/Example.pdf").read_bytes(), b"%PDF-1.4 original")

    def test_bad_keep_changes_nothing(self):
        before = self.v.read(self.rel)
        r = self.v.run("clean.py", self.rel, "--yes", "--keep", "two")
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(self.v.read(self.rel), before)


def tiny_pdf(pages):
    """A minimal PDF with one text line per page line, written by hand so the test needs nothing installed."""
    objs = ["<< /Type /Catalog /Pages 2 0 R >>", None, "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    kids = []
    for text in pages:
        lines = text.splitlines() or [" "]
        ops = "BT /F1 11 Tf 14 TL 50 750 Td " + " ".join(
            "(" + x.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") + ") Tj T*" for x in lines) + " ET"
        objs.append(f"<< /Length {len(ops)} >>\nstream\n{ops}\nendstream")
        content_id = len(objs)
        objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents {content_id} 0 R "
                    f"/Resources << /Font << /F1 3 0 R >> >> >>")
        kids.append(f"{len(objs)} 0 R")
    objs[1] = f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(kids)} >>"
    out, offsets = "%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offsets.append(len(out.encode("latin-1")))
        out += f"{i} 0 obj\n{o}\nendobj\n"
    xref = len(out.encode("latin-1"))
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n" + "".join(f"{x:010d} 00000 n \n" for x in offsets)
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n"
    return out.encode("latin-1")


def can_read_pdf():
    if shutil.which("pdftotext"):
        return True
    try:
        import pypdf  # noqa: F401
        return True
    except ImportError:
        return False


@unittest.skipUnless(can_read_pdf(), "needs pdftotext or pypdf, like a student's computer")
class IngestPdfTest(unittest.TestCase):
    def test_pdf_gets_page_marks_and_a_plan_but_loses_nothing(self):
        v = Vault()
        try:
            v.run("lacuna.py", "setup", "--defaults")
            pages = [t.replace("·", "-") for _, t in book(total=12)]
            original = tiny_pdf(pages)
            (v.dir / "Inbox/Psych Book.pdf").write_bytes(original)
            r = v.run("ingest.py")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("CLEAN-UP PLAN for Sources/Behavioral Health/Books/Psych Book.md", r.stdout)
            note = v.read("Sources/Behavioral Health/Books/Psych Book.md")
            _, marked = clean.split(note)
            self.assertEqual(len(marked), 12)
            self.assertIn("ISBN", note)                     # nothing is left out before the student says OK
            self.assertEqual((v.dir / "Library/Behavioral Health/Psych Book.pdf").read_bytes(), original)
            r = v.run("find.py", "finding 5 first test")
            self.assertIn("p. 5", r.stdout)
        finally:
            v.close()


class MarkPagesTest(unittest.TestCase):
    def test_marks_each_page(self):
        text = ingest.mark_pages(["one", "", "• three\n  continued"])
        self.assertEqual(text, "<!-- page 1 -->\none\n\n<!-- page 2 -->\n\n\n<!-- page 3 -->\n- three continued")

    def test_all_blank_is_no_text(self):
        self.assertEqual(ingest.mark_pages(["", "  "]), "")


if __name__ == "__main__":
    unittest.main()
