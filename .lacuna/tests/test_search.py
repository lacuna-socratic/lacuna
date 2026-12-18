"""Tests for find.py's other names: the synonym lists, abbreviations the notes spell out, and looser spellings."""
import unittest

from test_engine import Vault  # also puts System/ on sys.path
import find  # noqa: E402

NOTE = """# Endocrine emergencies

## DKA
- Diabetic ketoacidosis: replace potassium before insulin when it is below 3.3.

## Fluids
- Give Ringer's lactate in large volumes early.

## Arrhythmia
- Nonsustained VT on telemetry needs an echocardiogram.

## Overdose
- SSRIs in overdose are usually benign alone.

## Syncope
- Carotid sinus hypersensitivity (CSH) causes fainting when the neck is turned.
"""


class SearchNamesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v = Vault()
        cls.v.run("lacuna.py", "setup", "--defaults")
        (cls.v.dir / "Sources/Endocrine").mkdir(parents=True, exist_ok=True)
        (cls.v.dir / "Sources/Endocrine/Emergencies.md").write_text(NOTE, encoding="utf8")

    @classmethod
    def tearDownClass(cls):
        cls.v.close()

    def find(self, *args):
        return self.v.run("find.py", *args)

    def test_abbreviation_finds_full_term(self):
        r = self.find("DKA")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("Also searched: diabetic ketoacidosis", r.stdout)
        self.assertIn("Sources/Endocrine/Emergencies.md:", r.stdout)

    def test_full_term_finds_abbreviation(self):
        short = self.v.dir / "Sources/Endocrine/Short.md"
        short.write_text("# Short\n\n- PE: anticoagulate unless unstable.\n", encoding="utf8")
        try:
            r = self.find("pulmonary embolism")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("Short.md", r.stdout)
        finally:
            short.unlink()

    def test_spelled_out_abbreviation_is_learned(self):
        r = self.find("CSH")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("Also searched: carotid sinus hypersensitivity", r.stdout)

    def test_apostrophe_plural_and_prefix(self):
        for q in ("Ringers lactate", "SSRI overdose", "non-sustained VT"):
            r = self.find(q)
            self.assertEqual(r.returncode, 0, q + ": " + r.stdout + r.stderr)

    def test_everyday_word_is_not_an_abbreviation(self):
        self.assertNotIn("leukemia", self.find("all").stdout)
        self.assertIn("leukemia", self.find("ALL").stdout)

    def test_two_meanings_search_both_but_are_never_added(self):
        out = self.find("MS").stdout
        self.assertIn("mitral stenosis", out)
        self.assertIn("multiple sclerosis", out)
        self.assertNotIn("MS", self.find("mitral stenosis").stdout.split("\n", 1)[0])

    def test_miss_logs_every_name(self):
        r = self.find("TTP")
        self.assertEqual(r.returncode, 1)
        self.assertIn("GAP | TTP | thrombotic thrombocytopenic purpura", r.stdout)

    def test_personal_list(self):
        mine = self.v.dir / "System/my-synonyms.txt"
        mine.write_text("# mine\nkalemia fix | potassium before insulin\n", encoding="utf8")
        try:
            r = self.find("kalemia fix")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("Also searched: potassium before insulin", r.stdout)
        finally:
            mine.unlink()

    def test_old_abbreviation_gap_clears_on_its_own(self):
        log = self.v.dir / "Sessions/2026-12-10 im.md"
        log.write_text("- GAP | DKA\n", encoding="utf8")
        try:
            r = self.v.run("lacuna.py")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            gaps = self.v.read("Dashboard.md").split("## Notes gaps", 1)
            self.assertTrue(len(gaps) == 1 or "DKA" not in gaps[1].split("\n## ", 1)[0])
        finally:
            log.unlink()


class SpelledOutTest(unittest.TestCase):
    def test_pairs(self):
        pairs = set(find.spelled_out(
            "Treat **diabetic ketoacidosis (DKA)** first. SSPE (subacute sclerosing panencephalitis) is late. "
            "Seen on day 3 (CT) and in the (ICU)."))
        self.assertIn(("DKA", "diabetic ketoacidosis"), pairs)
        self.assertIn(("SSPE", "subacute sclerosing panencephalitis"), pairs)
        self.assertFalse(any(s in ("CT", "ICU") for s, _ in pairs))

    def test_starter_list_parses(self):
        groups = find.read_lists()
        self.assertGreater(len(groups), 100)
        self.assertTrue(all(len(g) > 1 for g in groups))


if __name__ == "__main__":
    unittest.main()
