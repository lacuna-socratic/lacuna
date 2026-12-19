"""Tests for search layers: the student's own notes come first, but every note is still searched and gaps don't change."""
import json
import unittest

from test_engine import Vault  # also puts System/ on sys.path
import find  # noqa: E402

OUTLINE = """# Psych outline

## Lithium
- Lithium toxicity: coarse tremor and confusion; check the level and stop the drug.

## Endocrine crossover
- Diabetic ketoacidosis (DKA) can follow atypical antipsychotics.
"""

FORM = """# Form 2 review

## Lithium
- Missed: lithium toxicity after starting a thiazide.
"""

BOOK = """# Big review book

## Lithium
- Lithium toxicity is worse with dehydration, thiazides and NSAIDs.

## NMS
- Neuroleptic malignant syndrome: rigidity and fever; give dantrolene.

## Ketoacidosis
- Diabetic ketoacidosis: replace potassium before insulin.
"""

QUERIES = ["lithium toxicity", "dantrolene", "DKA", "serotonin syndrome cyproheptadine", "thiazide lithium", "heterotopic pregnancy"]


class LayersTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v = Vault()
        cls.v.run("lacuna.py", "setup", "--defaults")
        for rel, text in (("Sources/Psychiatry/Outlines/Psych.md", OUTLINE),
                          ("Sources/Psychiatry/Forms/Form 2.md", FORM),
                          ("Sources/Psychiatry/Books/Big Book.md", BOOK)):
            (cls.v.dir / rel).parent.mkdir(parents=True, exist_ok=True)
            (cls.v.dir / rel).write_text(text, encoding="utf8")

    @classmethod
    def tearDownClass(cls):
        cls.v.close()

    def find(self, *args):
        return self.v.run("find.py", *args)

    def set_layers(self, table):
        cfg = json.loads(self.v.read("System/config.json"))
        if table is None:
            cfg.pop("layers", None)
        else:
            cfg["layers"] = table
        (self.v.dir / "System/config.json").write_text(json.dumps(cfg), encoding="utf8")

    def test_setup_writes_the_layers(self):
        cfg = json.loads(self.v.read("System/config.json"))
        self.assertIn("outlines", cfg["layers"]["own"])
        self.assertIn("books", cfg["layers"]["reference"])

    def test_own_outline_comes_first(self):
        r = self.find("lithium toxicity")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        first = r.stdout.strip().splitlines()[0]
        self.assertIn("Outlines/Psych.md", first)
        self.assertIn("[your notes]", first)
        self.assertLess(r.stdout.index("Form 2.md"), r.stdout.index("Big Book.md"))

    def test_fact_only_in_a_raw_book_still_turns_up(self):
        r = self.find("dantrolene")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("Books/Big Book.md", r.stdout)
        self.assertIn("[reference]", r.stdout)

    def test_better_match_is_never_pushed_below_a_worse_one(self):
        # Only the form and the book have both words; the outline has "lithium" alone, so it can't come first.
        r = self.find("thiazide lithium")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertNotIn("Outlines", r.stdout.strip().splitlines()[0])

    def test_left_out_layers_are_still_named(self):
        r = self.find("lithium toxicity", "-n", "1")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("Also matches:", r.stdout)
        also = r.stdout.split("Also matches:", 1)[1]
        self.assertIn("Form 2.md", also)
        self.assertIn("Big Book.md", also)

    def test_dka_expands_in_every_layer(self):
        r = self.find("DKA", "-n", "5")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("Also searched: diabetic ketoacidosis", r.stdout)
        self.assertIn("Outlines/Psych.md", r.stdout)
        self.assertIn("Books/Big Book.md", r.stdout)

    def test_gap_decision_is_the_same_with_or_without_layers(self):
        def outcome():
            out = {}
            for q in QUERIES:
                r = self.find(q)
                gap = [x for x in r.stdout.splitlines() if "GAP |" in x]
                out[q] = (r.returncode, gap)
            return out
        with_layers = outcome()
        try:
            self.set_layers({"own": [], "middle": [], "reference": []})
            flat = outcome()
            self.set_layers(None)          # a vault set up before layers existed
            old = outcome()
        finally:
            self.set_layers(find.DEFAULT_LAYERS)
        self.assertEqual(with_layers, flat)
        self.assertEqual(with_layers, old)
        self.assertEqual(with_layers["heterotopic pregnancy"][0], 1)
        self.assertEqual(with_layers["dantrolene"][0], 0)

    def test_student_folder_names(self):
        try:
            # A student who keeps their own notes in a folder called "Books" can say so.
            self.set_layers({"own": ["Books"], "middle": [], "reference": ["Outlines"]})
            r = self.find("lithium toxicity", "-n", "5")
            self.assertIn("Big Book.md", r.stdout.strip().splitlines()[0])
        finally:
            self.set_layers(find.DEFAULT_LAYERS)


class LayerOfTest(unittest.TestCase):
    def test_folder_names(self):
        t = find.DEFAULT_LAYERS
        self.assertEqual(find.layer_of("Sources/Psychiatry/Outlines/a.md", t), "own")
        self.assertEqual(find.layer_of("Sources/Psychiatry/Psych Outlines/a.md", t), "own")
        self.assertEqual(find.layer_of("Sources/Psychiatry/Books/a.md", t), "reference")
        self.assertEqual(find.layer_of("Sources/Psychiatry/a.md", t), "middle")
        self.assertEqual(find.layer_of("Sources/Psychiatry/Lecture slides/a.md", t), "middle")
        # The deepest folder that matches decides.
        self.assertEqual(find.layer_of("Sources/Books/Outlines/a.md", t), "own")
        self.assertEqual(find.layer_of("Sources/Outlines/Books/a.md", t), "reference")
        # Whole words only: "Facebook" is not "book", and a subject named like a layer doesn't count.
        self.assertEqual(find.layer_of("Sources/Psychiatry/Facebook posts/a.md", t), "middle")
        self.assertEqual(find.layer_of("Sources/Outlines.md", t), "middle")

    def test_setup_answers_add_names(self):
        import lacuna
        cfg = lacuna.build_config({"layers": {"own": ["Class notes", "outlines"], "nonsense": ["x"]}})
        self.assertIn("Class notes", cfg["layers"]["own"])
        self.assertEqual(cfg["layers"]["own"].count("outlines"), 1)
        self.assertNotIn("nonsense", cfg["layers"])


class PageTest(unittest.TestCase):
    def test_page_marker_is_cited_not_searched(self):
        v = Vault()
        try:
            v.run("lacuna.py", "setup", "--defaults")
            (v.dir / "Sources/General").mkdir(parents=True, exist_ok=True)
            (v.dir / "Sources/General/Book.md").write_text(
                "# Book\n\n<!-- page 1 -->\nIntro text.\n\n<!-- page 2 -->\nTorsades: give magnesium.\n", encoding="utf8")
            r = v.run("find.py", "torsades magnesium")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("p. 2", r.stdout)
            self.assertNotIn("<!--", r.stdout)
            r = v.run("find.py", "page")
            self.assertEqual(r.returncode, 1, r.stdout)
        finally:
            v.close()


if __name__ == "__main__":
    unittest.main()
