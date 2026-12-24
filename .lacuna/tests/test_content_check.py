"""Tests for .lacuna/scripts/content_check.py. This file is exempt from the check itself."""
import hashlib
import importlib.util
import shutil
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
spec = importlib.util.spec_from_file_location("content_check", REPO / ".lacuna/scripts/content_check.py")
cc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cc)


class ContentCheckTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="lacuna-cc-"))
        self.saved = cc.ROOT
        cc.ROOT = self.root
        self.rules = cc.compiled()

    def tearDown(self):
        cc.ROOT = self.saved
        shutil.rmtree(self.root, ignore_errors=True)

    def problems(self, rel, text):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf8")
        return [x[2] for x in cc.check_file(rel, self.rules)]

    def test_clean_note_passes(self):
        self.assertEqual(self.problems(".lacuna/samples/Sources/x.md", "- **Syncope** → **NBS:** ECG\n"), [])

    def test_product_name_blocked_in_notes(self):
        self.assertIn("third-party product name", self.problems(".claude/skills/x/SKILL.md", "Paste your Kaplan explanation here"))

    def test_product_name_allowed_in_readme_and_site(self):
        self.assertEqual(self.problems("README.md", "Not affiliated with AMBOSS or NBME."), [])
        self.assertEqual(self.problems(".lacuna/docs/index.html", "works with NBME forms"), [])

    def test_a_name_that_may_appear_nowhere(self):
        saved, cc.NEVER_NAMED = cc.NEVER_NAMED, {hashlib.sha256(b"quillbank").hexdigest()}
        try:
            for rel in ("README.md", "a.md", ".lacuna/docs/x.md", ".lacuna/tests/test_content_check.py"):
                for text in ("a QuillBank export", "quill bank", "QUILL-BANK's notes"):
                    self.assertIn("name that stays out of Lacuna", self.problems(rel, text), (rel, text))
            self.assertEqual(self.problems("b.md", "a quill in the bank"), [])
        finally:
            cc.NEVER_NAMED = saved
        self.assertTrue(saved)

    def test_question_bank_markers(self):
        self.assertIn("question-bank export marker", self.problems("a.md", "Educational objective: blah"))
        self.assertIn("question-bank export marker", self.problems("b.md", "Correct answer: C"))
        self.assertIn("question-bank export marker", self.problems("c.txt", "#separator:tab"))
        self.assertIn("question-bank export marker", self.problems("d.md", "{{c1::SIADH}}"))

    def test_private_words_come_from_an_ignored_file(self):
        self.assertEqual(self.problems("a.md", "notes from Quillfern College"), [])
        words = self.root / cc.PRIVATE_WORDS
        words.parent.mkdir(parents=True, exist_ok=True)
        words.write_text("# my words\nquillfern college\nzephyrine\n", encoding="utf8")
        self.rules = cc.compiled()
        self.assertIn("private word", self.problems("a.md", "notes from Quillfern  College"))
        self.assertIn("private word", self.problems("LICENSE", "Copyright 2026 Zephyrine"))
        self.assertIn("private word", self.problems(".lacuna/tests/x.py", "zephyrine"))
        self.assertEqual(self.problems("b.md", "zephyrines"), [])

    def test_secrets(self):
        self.assertIn("secret or access key", self.problems("a.md", "key: sk-ant-api03-abcdefghijklmnop"))
        self.assertIn("secret or access key", self.problems("b.md", "token ghp_abcdefghijklmnopqrstuvwxyz123456"))
        self.assertIn("secret or access key", self.problems("c.md", "-----BEGIN OPENSSH PRIVATE KEY-----"))
        self.assertEqual(self.problems("d.md", "ask-ant colonies"), [])

    def test_full_paths(self):
        self.assertIn("full path on someone's computer", self.problems("a.md", "saved to /Users/someone/Documents/vault"))
        self.assertIn("full path on someone's computer", self.problems("b.md", "C:\\Users\\someone\\Documents"))
        self.assertEqual(self.problems("c.md", "the System/ folder"), [])

    def test_patient_details(self):
        self.assertIn("medical record number", self.problems("a.md", "MRN 123456"))
        self.assertIn("date of birth", self.problems("b.md", "DOB: 1/2/1990"))
        self.assertIn("patient identifier", self.problems("c.md", "Patient J. D. presented"))
        self.assertIn("phone number", self.problems("d.md", "call 555-123-4567"))

    def test_emails(self):
        self.assertIn("email address", self.problems("a.md", "write to someone@gmail.com"))
        self.assertEqual(self.problems("b.md", "user@example.com"), [])

    def test_more_products(self):
        for text in ("my Anki deck", "First Aid page 12", "a Lecturio video", "StatPearls says"):
            self.assertIn("third-party product name", self.problems("a.md", text), text)
        self.assertEqual(self.problems("b.md", "water moves by osmosis"), [])

    def test_allow_marker(self):
        self.assertEqual(self.problems("a.md", "MRN example  <!-- content-check: allow -->"), [])

    def test_blocked_file_types(self):
        for name in ("book.pdf", "deck.apkg", "notes.docx", "book.epub", "scores.xlsx", "export.zip"):
            self.assertTrue(cc.check_file(name, self.rules), name)

    def test_limited_file_types(self):
        for name in ("Sources/qbank.csv", "screenshot.png", "Inbox/clip.mp4"):
            self.assertTrue(cc.check_file(name, self.rules), name)
        for name in ("System/misses.csv", ".lacuna/samples/System/exams.csv", ".lacuna/docs/images/graph.png"):
            self.assertEqual(cc.check_file(name, self.rules), [], name)

    def test_medical_numbers_are_not_phone_numbers(self):
        self.assertEqual(self.problems("a.md", "limit to 8-10 mEq/L in 24 h; 1,500-3,500 mIU/mL"), [])


if __name__ == "__main__":
    unittest.main()
