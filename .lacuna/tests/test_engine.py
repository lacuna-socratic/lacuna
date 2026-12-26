"""Tests for the vault engine (System/). Run from the repo root: python3 -m unittest discover -s .lacuna/tests"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
TEMPLATE = REPO
SAMPLES = REPO / ".lacuna/samples"
# The repo's top level is the vault. These are the parts a student gets; dev files live in .lacuna/.
VAULT_ITEMS = ["AGENTS.md", "Dashboard.md", "Start Here.md", ".claude", ".obsidian",
               "Archive", "Inbox", "Library", "Sessions", "Sources", "System", "Tutor", "Weak Spots"]
# A developer may have run setup in their own copy; tests always start from a fresh vault.
STUDENT_FILES = ["System/config.json", "System/misses.csv", "System/exams.csv", "System/brief.md", "System/tidy-report.md",
                 "System/organize-log.csv", "System/organize-plan.csv", "System/review-queue.md", "System/tidy-keep.txt"]
TODAY = "2026-12-13"

sys.path.insert(0, str(TEMPLATE / "System"))
import lacuna  # noqa: E402


class Vault:
    """A throwaway copy of the vault template."""

    def __init__(self, demo=False):
        self.dir = Path(tempfile.mkdtemp(prefix="lacuna-test-"))
        skip = shutil.ignore_patterns("__pycache__", "apple-design", ".DS_Store")
        for name in VAULT_ITEMS:
            src = TEMPLATE / name
            if not src.exists():
                continue                     # Weak Spots and Archive are made when there's something to put in them
            if src.is_dir():
                shutil.copytree(src, self.dir / name, ignore=skip, dirs_exist_ok=True)
            else:
                shutil.copy(src, self.dir / name)
        for rel in STUDENT_FILES:
            (self.dir / rel).unlink() if (self.dir / rel).exists() else None
        for folder in ("Sources", "Inbox", "Sessions", "Weak Spots", "Archive", "Library"):
            for p in (self.dir / folder).iterdir() if (self.dir / folder).exists() else []:
                if not p.name.startswith((".", "_")):
                    shutil.rmtree(p) if p.is_dir() else p.unlink()
        if demo:
            shutil.copytree(SAMPLES / "Sources", self.dir / "Sources", dirs_exist_ok=True)
            for p in (SAMPLES / "Sessions").glob("*.md"):
                shutil.copy(p, self.dir / "Sessions")
            for p in (SAMPLES / "System").glob("*.csv"):
                shutil.copy(p, self.dir / "System")

    def run(self, script, *args, stdin=""):
        env = dict(os.environ, LACUNA_TODAY=TODAY)
        return subprocess.run([sys.executable, f"System/{script}", *args], cwd=self.dir, env=env,
                              input=stdin, capture_output=True, text=True, encoding="utf8")

    def read(self, rel):
        return (self.dir / rel).read_text(encoding="utf8")

    def close(self):
        shutil.rmtree(self.dir, ignore_errors=True)


class SetupTest(unittest.TestCase):
    def setUp(self):
        self.v = Vault()

    def tearDown(self):
        self.v.close()

    def test_defaults_make_a_working_vault(self):
        r = self.v.run("lacuna.py", "setup", "--defaults")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        cfg = json.loads(self.v.read("System/config.json"))
        self.assertIn("cardio", cfg["systems"])
        self.assertIn("ethics-safety", cfg["systems"])
        self.assertTrue(self.v.read("System/misses.csv").startswith("id,date,subject"))
        self.assertTrue(self.v.read("System/exams.csv").startswith("date,subject,exam"))
        self.assertIn("# Lacuna", self.v.read("Dashboard.md"))

    def test_answers_file(self):
        answers = self.v.dir / "answers.json"
        answers.write_text(json.dumps({"exam": "shelves", "shelves": ["im", "obgyn"], "ai_tool": "none"}))
        r = self.v.run("lacuna.py", "setup", "--answers", str(answers))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        cfg = json.loads(self.v.read("System/config.json"))
        self.assertEqual(cfg["ai_tool"], "none")
        self.assertEqual(cfg["subjects"], ["Internal Medicine", "OB-GYN"])
        self.assertFalse((self.v.dir / "Sources/Internal Medicine").exists(), "a folder is made with its first note")

    def test_no_setup_without_keyboard_says_so(self):
        r = self.v.run("lacuna.py")
        self.assertEqual(r.returncode, 1)
        self.assertIn("isn't set up yet", r.stdout)

    def test_hello_is_quiet_before_setup(self):
        r = self.v.run("lacuna.py", "hello")
        self.assertEqual(r.returncode, 0)

    def test_hello_sends_the_ai_to_chat_setup(self):
        r = self.v.run("lacuna.py", "hello")
        self.assertIn("lacuna-setup", r.stdout)
        self.assertNotIn("terminal", r.stdout)

    def test_hello_points_to_agents_md(self):
        self.assertIn("AGENTS.md", self.v.run("lacuna.py", "hello").stdout)
        self.assertEqual(self.v.run("lacuna.py", "setup", "--defaults").returncode, 0)
        self.assertIn("AGENTS.md", self.v.run("lacuna.py", "hello").stdout)

    def test_hello_in_a_developer_copy(self):
        (self.v.dir / ".lacuna").mkdir()
        (self.v.dir / ".lacuna/dev-mode").write_text("")
        r = self.v.run("lacuna.py", "hello")
        self.assertIn("developer copy", r.stdout)
        self.assertNotIn("not set up", r.stdout)


class MoveTest(unittest.TestCase):
    """The student may move or rename the vault folder at any time, so nothing may store a full path."""

    def setUp(self):
        self.v = Vault(demo=True)
        self.assertEqual(self.v.run("lacuna.py", "setup", "--defaults").returncode, 0)
        self.assertEqual(self.v.run("lacuna.py").returncode, 0)

    def tearDown(self):
        self.v.close()

    def test_no_full_path_is_saved(self):
        here = {str(self.v.dir), str(self.v.dir.resolve())}
        for p in self.v.dir.rglob("*"):
            if p.is_file() and p.suffix in {".md", ".json", ".csv", ".txt", ""}:
                text = p.read_text(encoding="utf8", errors="ignore")
                for h in here:
                    self.assertNotIn(h, text, f"{p.relative_to(self.v.dir)} saves the vault's full path")

    def test_vault_still_works_after_a_move(self):
        moved = Path(tempfile.mkdtemp(prefix="lacuna-moved-")) / "Renamed Vault"
        shutil.move(str(self.v.dir), str(moved))
        self.v.dir = moved
        try:
            r = self.v.run("lacuna.py")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("Built:", r.stdout)
        finally:
            shutil.rmtree(moved.parent, ignore_errors=True)


class LayoutTest(unittest.TestCase):
    """The repo's top level is the vault, so downloading Lacuna into a folder makes that folder the vault."""

    def test_setup_sentence_uses_the_counted_zip(self):
        """README and setup give the release ZIP (GitHub counts those downloads). The site repo checks its own copy."""
        zip_url = "https://github.com/lacuna-socratic/lacuna/releases/latest/download/lacuna.zip"
        self.assertIn(zip_url, (REPO / "README.md").read_text(encoding="utf8"))
        self.assertIn(zip_url, (REPO / ".claude/skills/lacuna-setup/SKILL.md").read_text(encoding="utf8"))
        release = (REPO / ".lacuna/scripts/release_history.py").read_text(encoding="utf8")
        self.assertIn('"lacuna/" + name', release)  # the sentence tells the AI to move the lacuna folder's contents up

    def test_vault_parts_are_at_the_top(self):
        for name in [n for n in VAULT_ITEMS if n not in ("Archive", "Weak Spots")]:   # made when needed
            self.assertTrue((REPO / name).exists(), name)
        self.assertTrue((REPO / ".claude/skills/lacuna-setup/SKILL.md").exists())
        self.assertTrue((REPO / "Tutor/Skills/project-instructions.md").exists())
        self.assertTrue((REPO / "Tutor/Skills/tutor.md").exists())
        self.assertFalse((REPO / "Tutor/Prompts").exists())  # moved to Tutor/Skills

    def test_hook_uses_no_full_path(self):
        hook = (REPO / ".claude/settings.json").read_text(encoding="utf8")
        self.assertIn("${CLAUDE_PROJECT_DIR}", hook)
        self.assertNotIn("/Users/", hook)

    def test_student_files_stay_out_of_git(self):
        if shutil.which("git") is None or not (REPO / ".git").exists():
            self.skipTest("not a git checkout")
        for rel in STUDENT_FILES + ["Sources/Cardiology/Notes.md", "Inbox/scan.pdf", "Sessions/2027-01-01 im.md",
                                    "Library/book.pdf", "Weak Spots/x.md", ".lacuna/dev-mode"]:
            r = subprocess.run(["git", "check-ignore", "-q", "--no-index", rel], cwd=REPO)
            self.assertEqual(r.returncode, 0, f"{rel} would be committed")


class ParseTest(unittest.TestCase):
    systems = {"cardio": ["Cardiovascular", 6, 12], "pregnancy": ["Pregnancy", 3, 7]}

    def test_guessed_with_confidence(self):
        kind, f = lacuna.parse_result("- GUESSED | hcm-preload | between two | unsure", self.systems)
        self.assertEqual(kind, "GUESSED")
        self.assertEqual(f["concept"], "hcm-preload")
        self.assertEqual(f["conf"], "unsure")

    def test_wrong_sure(self):
        kind, f = lacuna.parse_result("- WRONG | hcm-preload | picked a diuretic | sure", self.systems)
        self.assertEqual((kind, f["conf"]), ("WRONG", "sure"))

    def test_confidence_is_optional(self):
        kind, f = lacuna.parse_result("- CORRECT | hcm-preload | cold", self.systems)
        self.assertEqual((kind, f["conf"]), ("CORRECT", ""))

    def test_gap(self):
        kind, f = lacuna.parse_result("- GAP | heterotopic pregnancy", self.systems)
        self.assertEqual((kind, f["topic"]), ("GAP", "heterotopic pregnancy"))

    def test_new_rejects_unknown_system(self):
        kind, problem = lacuna.parse_result("- NEW | IM | kidney | aki-x | a → b | rule | knowledge", self.systems)
        self.assertIsNone(kind)
        self.assertIn("unknown system", problem)

    def test_new_rejects_unknown_error_type(self):
        kind, problem = lacuna.parse_result("- NEW | IM | cardio | aki-x | a → b | rule | sloppy", self.systems)
        self.assertIsNone(kind)
        self.assertIn("error type", problem)

    def test_bad_code_is_a_problem_not_silence(self):
        kind, problem = lacuna.parse_result("- CORRECT | Not A Code | x", self.systems)
        self.assertIsNone(kind)

    def test_pasted_line_without_dash(self):
        kind, f = lacuna.parse_result("CORRECT | hcm-preload | cold", self.systems)
        self.assertEqual(kind, "CORRECT")

    def test_ordinary_text_is_ignored(self):
        self.assertIsNone(lacuna.parse_result("Habit to change next time: slow down", self.systems))


class DemoDashboardTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v = Vault(demo=True)
        r = cls.v.run("lacuna.py", "setup", "--defaults")
        assert r.returncode == 0, r.stdout + r.stderr
        cls.dash = cls.v.read("Dashboard.md")

    @classmethod
    def tearDownClass(cls):
        cls.v.close()

    def test_check_is_clean(self):
        r = self.v.run("lacuna.py", "check")
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_guess_earns_no_credit(self):
        self.assertIn("Guessed and got it right:** 1", self.dash)

    def test_overconfident_lists_sure_and_wrong(self):
        section = self.dash.split("## Overconfident", 1)[1].split("\n## ", 1)[0]
        self.assertIn("HCM preload", section)
        self.assertIn("sure and wrong", section)

    def test_untested_systems_listed_biggest_first(self):
        section = self.dash.split("## Untested", 1)[1].split("\n## ", 1)[0]
        self.assertIn("Ethics", section)
        self.assertNotIn("Cardiovascular", section)
        self.assertLess(section.index("Ethics"), section.index("Biostatistics"))

    def test_notes_gaps_listed(self):
        self.assertIn("heterotopic pregnancy after ivf", self.dash)

    def test_weak_spot_pages_and_brief(self):
        self.assertTrue((self.v.dir / "Weak Spots/Cardiovascular.md").is_file())
        self.assertTrue((self.v.dir / "System/brief.md").is_file())


class MissesNoteTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v = Vault(demo=True)
        cls.v.run("lacuna.py", "setup", "--defaults")

    @classmethod
    def tearDownClass(cls):
        cls.v.close()

    def test_one_note_per_subject_grouped_by_block(self):
        note = self.v.read("Weak Spots/Internal Medicine misses.md")
        self.assertIn("Don't edit this page", note)
        self.assertIn("## Practice exam 1 (demo)", note)
        self.assertIn("[[Weak Spots/Renal, Urinary and Reproductive#", note)
        block = note.split("## Practice exam 1 (demo)", 1)[1].split("\n## ", 1)[0]
        qs = [line.split("|")[1].strip() for line in block.splitlines() if line.startswith("| ") and line.split("|")[1].strip().isdigit()]
        self.assertEqual(qs, sorted(qs, key=int))

    def test_dashboard_links_it(self):
        self.assertIn("[[Weak Spots/Internal Medicine misses|Internal Medicine]]", self.v.read("Dashboard.md"))

    def test_rebuilt_when_a_block_is_logged(self):
        import csv as _csv
        with open(self.v.dir / "System/misses.csv", "a", newline="", encoding="utf8") as f:
            _csv.writer(f).writerow(["t-q1", "2026-12-12", "Internal Medicine", "Practice exam 9 (test)", "1", "cardio",
                                     "new-test-topic", "a → b", "Cue: then act", "knowledge", "student", "1.0"])
        (self.v.dir / "Weak Spots/Internal Medicine misses.md").write_text("my edit", encoding="utf8")
        self.v.run("lacuna.py")
        note = self.v.read("Weak Spots/Internal Medicine misses.md")
        self.assertNotIn("my edit", note)
        self.assertLess(note.index("## Practice exam 9 (test)"), note.index("## Practice exam 1 (demo)"))


class StudentNotesInWeakSpotsTest(unittest.TestCase):
    """A rebuild replaces Lacuna's own pages and never deletes or overwrites a note the student put there."""

    def setUp(self):
        self.v = Vault(demo=True)
        self.v.run("lacuna.py", "setup", "--defaults")
        self.ws = self.v.dir / "Weak Spots"

    def tearDown(self):
        self.v.close()

    def rebuild(self):
        r = self.v.run("lacuna.py")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r.stdout

    def test_added_notes_stay(self):
        mine = {"My plan.md": "# My plan\n\nReview sodium.\n", "Empty.md": "", "Cardio list.md": "Cardiovascular\n"}
        for name, text in mine.items():
            (self.ws / name).write_text(text, encoding="utf8")
        (self.ws / "latin.md").write_bytes(b"caf\xe9")
        self.rebuild()
        self.rebuild()
        for name, text in mine.items():
            self.assertEqual((self.ws / name).read_text(encoding="utf8"), text)
        self.assertEqual((self.ws / "latin.md").read_bytes(), b"caf\xe9")

    def test_a_renamed_copy_of_a_page_stays(self):
        text = self.v.read("Weak Spots/Cardiovascular.md") + "\nmy own words\n"
        (self.ws / "Cardiovascular 1.md").write_text(text, encoding="utf8")
        self.rebuild()
        self.assertEqual(self.v.read("Weak Spots/Cardiovascular 1.md"), text)

    def test_a_note_with_a_page_name_is_renamed(self):
        for text in ("first", "second"):
            (self.ws / "Cardiovascular.md").write_text(text, encoding="utf8")
            self.assertIn("Cardiovascular (your note", self.rebuild())
        self.assertEqual(self.v.read("Weak Spots/Cardiovascular (your note).md"), "first")
        self.assertEqual(self.v.read("Weak Spots/Cardiovascular (your note 2).md"), "second")
        self.assertIn("% of the exam", self.v.read("Weak Spots/Cardiovascular.md"))

    def test_old_pages_from_every_version_go(self):
        old = {"Old area.md": "# Old area\n\n*About 5-10% of the exam. Most important first. This page rebuilds itself.*\n\n## X\n",
               "Old subject misses.md": "# Old subject misses\n\n*Generated by Lacuna from `System/misses.csv` and your tutoring logs. "
                                        "Don't edit this page: it is rebuilt every time a block is logged, and edits are lost.*\n"}
        for name, text in old.items():
            (self.ws / name).write_text(text, encoding="utf8")
        self.rebuild()
        for name in old:
            self.assertFalse((self.ws / name).exists(), name)

    def test_every_page_lacuna_writes_is_recognised(self):
        (self.v.dir / "Sources/stray.md").write_text("# stray\n", encoding="utf8")
        self.rebuild()
        pages = list(self.ws.glob("*.md"))
        self.assertIn("Not filed.md", [p.name for p in pages])
        for p in pages:
            self.assertTrue(lacuna.made_by_lacuna(p), p.name)
        self.assertNotIn("your note", self.rebuild())


class StatusTest(unittest.TestCase):
    """How a topic moves (.lacuna/docs/METHOD.md)."""

    def status(self, *events):
        """Events are (day of the month, kind); MISS is a practice exam miss."""
        import datetime as dt
        rows, results = [], []
        for day, kind in events:
            d = dt.date(2026, 11, day)
            if kind == "MISS":
                rows.append({"concept": "t", "d": d, "w": 1.0, "from": "form", "conf": "", "system": "cardio", "source": f"Exam {day}", "subject": "IM"})
            else:
                results.append({"concept": "t", "d": d, "kind": kind, "conf": ""})
        c = lacuna.concepts({"systems": {"cardio": ["Cardiovascular", 6, 12]}}, rows, results)[0]
        return c["status"], c["streak"]

    def test_one_exam_cannot_fix_a_topic(self):
        self.assertEqual(self.status((1, "MISS"), (5, "FORM-OK"), (5, "FORM-OK"), (5, "FORM-OK")), ("Retesting", 1))

    def test_fixed_needs_two_days_then_a_later_exam(self):
        self.assertEqual(self.status((1, "MISS"), (5, "CORRECT"), (8, "CORRECT"), (12, "FORM-OK")), ("Fixed", 3))
        self.assertEqual(self.status((1, "MISS"), (5, "CORRECT"), (8, "CORRECT"), (8, "FORM-OK")), ("Holding", 2))
        self.assertEqual(self.status((1, "MISS"), (5, "CORRECT"), (8, "FORM-OK")), ("Holding", 2))
        self.assertEqual(self.status((1, "MISS"), (5, "CORRECT"), (8, "CORRECT"), (12, "CORRECT")), ("Holding", 3))

    def test_order_within_the_exam_day_does_not_matter(self):
        for last in (["CORRECT", "FORM-OK"], ["FORM-OK", "CORRECT"]):
            self.assertEqual(self.status((1, "MISS"), (5, "CORRECT"), (8, "CORRECT"), *[(12, k) for k in last]), ("Fixed", 3))

    def test_later_exams_clear_did_not_transfer(self):
        missed_again = [(1, "MISS"), (5, "CORRECT"), (8, "MISS")]
        self.assertEqual(self.status(*missed_again)[0], "Didn't transfer")
        self.assertEqual(self.status(*missed_again, (12, "FORM-OK"), (12, "FORM-OK"))[0], "Didn't transfer")
        self.assertEqual(self.status(*missed_again, (12, "FORM-OK"), (20, "FORM-OK")), ("Holding", 2))
        self.assertEqual(self.status(*missed_again, (12, "CORRECT"), (20, "FORM-OK")), ("Holding", 2))
        self.assertEqual(self.status(*missed_again, (12, "FORM-OK"), (20, "FORM-OK"), (28, "FORM-OK")), ("Fixed", 3))

    def test_right_and_wrong_on_one_exam_is_a_miss(self):
        self.assertEqual(self.status((1, "MISS"), (1, "FORM-OK")), ("Open", 0))

    def test_right_on_the_day_it_was_missed_is_not_cold(self):
        for miss in ("MISS", "WRONG", "HINT", "GUESSED"):
            for right in ("CORRECT", "FORM-OK"):
                self.assertEqual(self.status((1, "MISS"), (5, miss), (5, right), (5, right)), ("Open", 0), (miss, right))
        self.assertEqual(self.status((1, "MISS"), (1, "CORRECT"), (2, "CORRECT"), (3, "FORM-OK")), ("Holding", 2))
        self.assertEqual(self.status((1, "MISS"), (5, "CORRECT"), (5, "WRONG"), (5, "CORRECT")), ("Open", 0))
        self.assertEqual(self.status((1, "MISS"), (5, "WRONG"), (6, "CORRECT")), ("Retesting", 1))

    def test_a_miss_reopens_a_fixed_topic(self):
        self.assertEqual(self.status((1, "MISS"), (5, "CORRECT"), (8, "CORRECT"), (12, "FORM-OK"), (20, "WRONG")), ("Open", 0))


class GapClearsTest(unittest.TestCase):
    def test_gap_clears_when_a_note_covers_it(self):
        v = Vault()
        try:
            v.run("lacuna.py", "setup", "--defaults")
            (v.dir / "Sessions/2026-12-12 im.md").write_text("- GAP | carotid sinus hypersensitivity\n")
            v.run("lacuna.py")
            self.assertIn("carotid sinus hypersensitivity", v.read("Dashboard.md"))
            (v.dir / "Sources/General").mkdir(parents=True, exist_ok=True)
            (v.dir / "Sources/General/Syncope.md").write_text(
                "# Syncope\n\n## Reflex\n- Carotid sinus hypersensitivity: an older patient who faints when turning the head.\n")
            v.run("lacuna.py")
            gaps = v.read("Dashboard.md").split("## Notes gaps", 1)
            self.assertTrue(len(gaps) == 1 or "carotid sinus" not in gaps[1].split("\n## ", 1)[0])
        finally:
            v.close()


class AbbreviationTest(unittest.TestCase):
    """With no synonym list and no "(DKA)" in the notes, the tutor adds other names after " | "."""

    def setUp(self):
        self.v = Vault()
        self.v.run("lacuna.py", "setup", "--defaults")
        (self.v.dir / "Sources/Endocrine").mkdir(parents=True, exist_ok=True)
        (self.v.dir / "Sources/Endocrine/Ketoacidosis.md").write_text(
            "# Diabetic ketoacidosis\n\n- Diabetic ketoacidosis: replace potassium before insulin when it is below 3.3.\n")

    def tearDown(self):
        self.v.close()

    def test_abbreviation_alone_misses_without_a_list(self):
        self.assertEqual(self.v.run("find.py", "DKA").returncode, 1)

    def test_any_name_finds_it(self):
        r = self.v.run("find.py", "DKA | diabetic ketoacidosis")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertRegex(r.stdout, r"(?m)^Sources/Endocrine/Ketoacidosis\.md:\d+")

    def test_gap_names_all_miss(self):
        r = self.v.run("find.py", "HHS | hyperosmolar hyperglycemic state")
        self.assertEqual(r.returncode, 1)
        self.assertIn("GAP | HHS | hyperosmolar hyperglycemic state", r.stdout)

    def test_old_abbreviation_gap_clears(self):
        (self.v.dir / "Sessions/2026-12-10 im.md").write_text("- GAP | DKA\n")
        (self.v.dir / "Sessions/2026-12-12 im.md").write_text("- GAP | DKA | diabetic ketoacidosis\n")
        r = self.v.run("lacuna.py")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        gaps = self.v.read("Dashboard.md").split("## Notes gaps", 1)
        self.assertTrue(len(gaps) == 1 or "DKA" not in gaps[1].split("\n## ", 1)[0])


class FindTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v = Vault(demo=True)
        cls.v.run("lacuna.py", "setup", "--defaults")

    @classmethod
    def tearDownClass(cls):
        cls.v.close()

    def test_cites_file_and_line(self):
        r = self.v.run("find.py", "SIADH normal saline")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        first = next(line for line in r.stdout.splitlines() if line.startswith("Sources/"))
        self.assertRegex(first, r"^Sources/Internal Medicine/Hyponatremia\.md:\d+")

    def test_says_when_notes_lack_it(self):
        r = self.v.run("find.py", "cyproheptadine serotonin syndrome")
        self.assertEqual(r.returncode, 1)
        self.assertIn("NOT IN YOUR NOTES", r.stdout)


class UnreadableNoteTest(unittest.TestCase):
    """One bad item in Sources/ mustn't stop search, saving, filing or the Dashboard."""

    def test_everything_still_runs(self):
        v = Vault(demo=True)
        self.addCleanup(v.close)
        v.run("lacuna.py", "setup", "--defaults")
        here = v.dir / "Sources/Internal Medicine"
        (here / "Folder.md").mkdir()
        (here / "Folder.md/Inside.md").write_text("# Inside\n\nquokka sign\n", encoding="utf8")
        bad = []
        try:
            (here / "gone.md").symlink_to(v.dir / "nowhere.md")
            bad.append("gone.md")
        except OSError:
            pass                                             # Windows may not allow links
        (here / "locked.md").write_text("x", encoding="utf8")
        (here / "locked.md").chmod(0)
        if not os.access(here / "locked.md", os.R_OK):       # an administrator can read it anyway
            bad.append("locked.md")
        for args in (("lacuna.py",), ("log.py", "im", "CORRECT | hcm-preload | cold"), ("find.py", "syncope"), ("find.py", "quokka sign"),
                     ("organize.py",), ("tidy.py", "check"), ("lacuna.py", "hello")):
            r = v.run(*args)
            self.assertNotIn("Traceback", r.stderr, args)
            self.assertNotIn("couldn't be rebuilt", r.stdout, args)
            if args[0] == "find.py":
                self.assertEqual(r.returncode, 0, args)
        for name in bad:
            self.assertIn(f"{name} can't be read", v.read("Dashboard.md"))
        self.assertNotIn("Folder.md can't", v.read("Dashboard.md"))
        (here / "locked.md").chmod(0o644)


class LogTest(unittest.TestCase):
    def setUp(self):
        self.v = Vault(demo=True)
        self.v.run("lacuna.py", "setup", "--defaults")

    def tearDown(self):
        self.v.close()

    def test_refuses_unknown_code(self):
        r = self.v.run("log.py", "im", "- CORRECT | made-up-topic | cold")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("NOTHING SAVED", r.stdout)
        self.assertFalse((self.v.dir / f"Sessions/{TODAY} im.md").exists())

    def test_saves_known_code(self):
        r = self.v.run("log.py", "im", "- CORRECT | hcm-preload | cold | sure")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("SAVED", r.stdout)
        self.assertIn("CORRECT | hcm-preload", self.v.read(f"Sessions/{TODAY} im.md"))

    def test_saving_updates_the_dashboard(self):
        before = self.v.read("Dashboard.md")
        r = self.v.run("log.py", "im", "WRONG | syncope-head-ct | picked head CT | sure")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        dash = self.v.read("Dashboard.md")
        self.assertNotEqual(dash, before)
        self.assertIn(f"[[Sessions/{TODAY} im|", dash)
        self.assertIn("[syncope-head-ct]", self.v.read("System/brief.md"))

    def test_the_shipped_dashboard_is_replaced_and_an_edited_one_kept(self):
        v = Vault()
        try:
            self.assertNotIn("NOTE", v.run("lacuna.py", "setup", "--defaults").stdout)
            self.assertNotIn("NOTE", v.run("lacuna.py").stdout)
        finally:
            v.close()
        v = Vault()
        try:
            (v.dir / "Dashboard.md").write_text(v.read("Dashboard.md") + "\nmy list\n", encoding="utf8")
            self.assertIn("NOTE", v.run("lacuna.py", "setup", "--defaults").stdout)
            self.assertIn("my list", v.read("Dashboard (your note).md"))
        finally:
            v.close()

    def test_another_tools_generated_dashboard_is_kept(self):
        v = Vault()
        try:
            (v.dir / "Dashboard.md").write_text("# My Vault\n\n*Updated Mon Dec 1, 2026. This page rebuilds itself; don't edit it.*\n\nmine\n", encoding="utf8")
            self.assertIn("NOTE", v.run("lacuna.py", "setup", "--defaults").stdout)
            self.assertIn("mine", v.read("Dashboard (your note).md"))
            self.assertNotIn("NOTE", v.run("lacuna.py").stdout)
        finally:
            v.close()

    def test_a_subject_no_file_can_be_named(self):
        for subject, name in (("OB/GYN", "OB-GYN"), ("a\\b: c?", "a-b- c"), ("../../out", "out"), ("Peds\nweek 1", "Peds week 1")):
            r = self.v.run("log.py", subject, "CORRECT | hcm-preload | cold")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn(f"Sessions/{TODAY} {name}.md", r.stdout)
            self.assertIn(f"[[Sessions/{TODAY} {name}|", self.v.read("Dashboard.md"))
        self.assertEqual([p for p in (self.v.dir / "Sessions").iterdir() if p.is_dir()], [])

    def test_answers_stranded_by_a_slash_are_read(self):
        """Before v0.6.2, "OB/GYN" was saved as a file in a folder of its own, which nothing read."""
        lost = self.v.dir / "Sessions/2026-12-11 OB/GYN.md"
        lost.parent.mkdir()
        text = ("# Session 2026-12-11 OB/GYN\n\nwhere: AI tutor\n\n"
                "- NEW | OB/GYN | pregnancy | previa-exam | digital exam → ultrasound first | Painless bleeding: no digital exam | knowledge\n")
        lost.write_text(text, encoding="utf8")
        (lost.parent / "2026-12-01 im.md").write_text("- WRONG | hcm-preload | a copy the student keeps\n", encoding="utf8")
        (lost.parent / "thoughts.md").write_text("no results here\n", encoding="utf8")
        r = self.v.run("lacuna.py")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("Built: 11 misses, 10 topics, 4 sessions.", r.stdout)
        self.assertIn("[previa-exam]", self.v.read("System/brief.md"))
        self.assertIn("[[Sessions/2026-12-11 OB/GYN|2026-12-11 OB/GYN]]", self.v.read("Dashboard.md"))
        self.assertEqual(self.v.run("log.py", "OB/GYN", "CORRECT | previa-exam | cold").returncode, 0)
        self.assertIn("**Retesting**", self.v.read("Weak Spots/Pregnancy, Childbirth and Postpartum.md"))
        self.assertEqual(lost.read_text(encoding="utf8"), text, "the old file is read, not changed")

    def test_a_failed_rebuild_still_says_saved(self):
        (self.v.dir / "Dashboard.md").unlink()
        (self.v.dir / "Dashboard.md").mkdir()                # can't be written
        r = self.v.run("log.py", "im", "CORRECT | hcm-preload | cold")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("SAVED 1", r.stdout)
        self.assertIn("couldn't be rebuilt", r.stdout)

    def test_new_code_then_use_it(self):
        r = self.v.run("log.py", "im",
                       "- NEW | Internal Medicine | cardio | carotid-sinus | tilt table → stop the trigger | Older patient faints turning the head: think carotid sinus | knowledge",
                       "- HINT | carotid-sinus | needed a nudge")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
