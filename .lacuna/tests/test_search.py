"""Tests for find.py's other names: the student's synonym list, abbreviations the notes spell out, and looser spellings."""
import unittest
from pathlib import Path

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


LIST = """# my other names
DKA | diabetic ketoacidosis
PE | pulmonary embolism
VT | ventricular tachycardia
SSRI | selective serotonin reuptake inhibitor
ALL | acute lymphoblastic leukemia
MS | multiple sclerosis
MS | mitral stenosis
TTP | thrombotic thrombocytopenic purpura
"""


class SearchNamesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v = Vault()
        cls.v.run("lacuna.py", "setup", "--defaults")
        (cls.v.dir / "Sources/Endocrine").mkdir(parents=True, exist_ok=True)
        (cls.v.dir / "Sources/Endocrine/Emergencies.md").write_text(NOTE, encoding="utf8")
        (cls.v.dir / "System/synonyms.txt").write_text(LIST, encoding="utf8")

    @classmethod
    def tearDownClass(cls):
        cls.v.close()

    def find(self, *args):
        return self.v.run("find.py", *args)

    def test_looking_only_near_brackets_finds_the_same_terms(self):
        """before_brackets() is a faster way to run LONG_SHORT over a whole note: it must find exactly the same."""
        import random
        bits = ["diabetic", "ketoacidosis", "(DKA)", "DKA", "(", ")", "\n", "\r\n", "\t", "3alpha", "x-ray", "Ringer's", "(VT)", "\u00e9", "1st",
                "non-sustained ventricular tachycardia (VT)", "one two three four five six seven eight nine ten (OT)", "\u00a0"]
        pick = random.Random(1)
        for _ in range(3000):
            text = "".join(pick.choice(bits) + pick.choice([" ", " ", "", "  "]) for _ in range(pick.randint(1, 30)))
            self.assertEqual([m.span() for m in find.before_brackets(text)], [m.span() for m in find.LONG_SHORT.finditer(text)], repr(text))

    def test_a_name_list_is_worked_out_once(self):
        """A rebuild looks up every topic. Working the names out again for each one made a save take seconds."""
        from unittest import mock
        groups = [["VT", "ventricular tachycardia"], ["PE", "pulmonary embolism"]]
        with mock.patch.dict(find._cache, {"groups": groups}, clear=True), mock.patch.object(find, "ambiguous", wraps=find.ambiguous) as worked_out:
            for _ in range(20):
                self.assertEqual(find.expand("VT"), [["VT", "ventricular tachycardia"]])
            self.assertEqual(worked_out.call_count, 1)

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

    def test_learned_without_a_list(self):
        lst = self.v.dir / "System/synonyms.txt"
        lst.rename(lst.with_suffix(".off"))
        try:
            self.assertEqual(self.find("CSH").returncode, 0)
            self.assertNotIn("thrombotic", self.find("TTP").stdout)
        finally:
            lst.with_suffix(".off").rename(lst)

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

    def test_no_list_ships(self):
        root = Path(find.__file__).resolve().parent.parent
        self.assertIn("System/synonyms.txt", (root / ".gitignore").read_text(encoding="utf8").splitlines())


if __name__ == "__main__":
    unittest.main()
