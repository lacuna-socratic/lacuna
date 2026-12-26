"""Tests for the search index (System/.search-index): it may only change how fast a search is, never what it finds."""
import io
import json
import os
import random
import subprocess
import sys
import tarfile
import tempfile
import unittest
import zlib
from pathlib import Path

from test_engine import REPO, Vault

ASK = """import sys, json, importlib.util
from pathlib import Path
sys.path.insert(0, 'System')
spec = importlib.util.spec_from_file_location('find', sys.argv[1]); find = importlib.util.module_from_spec(spec); spec.loader.exec_module(find)
find.ROOT = Path('.').resolve(); find.CONFIG = find.ROOT / 'System/config.json'; find.SYNONYM_FILES = (find.ROOT / 'System/synonyms.txt',)
out = []
for q, where in json.loads(sys.stdin.read()):
    out.append([find.search_any(q, where, 10), find.also_searched(q), find.covered(q)])
print(json.dumps(out))"""
WORDS = ("sodium potassium SSRIs nephritis edema Ringer's non-sustained hypo-osmolar heart failure loop diuretics stones aldosterone renin "
         "ketoacidosis insulin glucose the of and in with café naïve β-blocker p53 T4 x² 37.5 MI RA").split()


class IndexTest(unittest.TestCase):
    def setUp(self):
        self.v = Vault(demo=True)
        self.addCleanup(self.v.close)
        self.v.run("lacuna.py", "setup", "--defaults")
        self.file = self.v.dir / "System/.search-index"
        self.r = random.Random(5)

    def note(self, rel):
        def line():
            return " ".join(self.r.choices(WORDS, k=9))
        pick = [line, line, line, lambda: "## " + line(), lambda: "", lambda: "<!-- page 3 -->",
                lambda: "seen in diabetic ketoacidosis (DKA) and rheumatoid arthritis (RA)", lambda: "RA (refractory anemia) too"]
        p = self.v.dir / "Sources" / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("\n".join(self.r.choice(pick)() for _ in range(80)), encoding="utf8")
        return p

    def ask(self, engine, queries):
        r = subprocess.run([sys.executable, "-c", ASK, str(engine)], cwd=self.v.dir, input=json.dumps(queries), capture_output=True, text=True, encoding="utf8")
        self.assertEqual(r.stderr, "")
        return json.loads(r.stdout)

    def test_same_answers_as_v070_whatever_happens_to_the_notes(self):
        raw = subprocess.run(["git", "archive", "v0.7.0", "System/find.py"], cwd=REPO, capture_output=True)
        if raw.returncode:
            self.skipTest("needs the release tags")
        old = tempfile.TemporaryDirectory()
        self.addCleanup(old.cleanup)
        with tarfile.open(fileobj=io.BytesIO(raw.stdout)) as t:
            t.extractall(old.name)
        queries = [["RA", None], ["DKA | insulin", "Renal"], ["syncope", None], ["", None]]
        queries += [[" ".join(self.r.choices(WORDS, k=self.r.randint(1, 4))), self.r.choice([None, None, "Renal"])] for _ in range(96)]
        ps = [self.note(f"{s}/{k}/n{i}.md") for i, (s, k) in enumerate([("Renal", "Books"), ("Renal", "Outlines"), ("Cardiology", "x")] * 4)]

        (self.v.dir / "Sources/Renal/only a heading.md").write_text("# Medullary sponge kidney (MSK)\n", encoding="utf8")
        queries += [["MSK", None], ["medullary sponge kidney", None]]

        def same(what):
            now = self.ask(self.v.dir / "System/find.py", queries)
            self.assertEqual(now, self.ask(old.name + "/System/find.py", queries), what)
        same("first search")
        self.assertTrue(self.file.exists())
        same("second search, from the index")
        self.note("Renal/new.md")
        same("a note added")
        stamp, text = ps[0].stat(), ps[0].read_text(encoding="utf8")
        ps[0].write_text(text.replace("sodium", "insulin").replace("renin", "stone"), encoding="utf8")
        os.utime(ps[0], ns=(stamp.st_atime_ns, stamp.st_mtime_ns))       # a sync tool can put the old time back
        same("a note edited, with its old date")
        ps[1].rename(self.v.dir / "Sources/Cardiology/moved.md")
        same("a note moved")
        ps[2].unlink()
        same("a note deleted")

    def test_a_broken_index_is_made_again(self):
        q = [["syncope", None], ["hyponatremia", None]]
        engine = self.v.dir / "System/find.py"
        good = self.ask(engine, q)
        made = self.file.read_bytes()
        for bad in (b"", b"not an index", made[:100]):
            self.file.write_bytes(bad)
            self.assertEqual(self.ask(engine, q), good)
            self.assertEqual(self.file.read_bytes(), made)
        whole = json.loads(zlib.decompress(made))
        for wrong in ([], {}, "x", 5, {"a": 1}, [[], []], [["x"], []], [[["a", "b"]], [1]], [[["a", 1]], ["x"]]):
            self.file.write_bytes(zlib.compress(json.dumps(dict(whole, notes={k: wrong for k in whole["notes"]})).encode()))
            self.assertEqual(self.ask(engine, q), good, wrong)
            self.file.write_bytes(zlib.compress(json.dumps(dict(whole, notes=wrong)).encode()))
            self.assertEqual(self.ask(engine, q), good, wrong)
        self.file.write_bytes(zlib.compress(b"[" * 200000))
        self.assertEqual(self.ask(engine, q), good)
        self.file.unlink()
        self.file.mkdir()                                # it can't be written: the search still works
        self.assertEqual(self.ask(engine, q), good)

    def test_a_subject_search_keeps_the_rest(self):
        self.note("Renal/a.md")
        self.note("Cardiology/b.md")
        engine = self.v.dir / "System/find.py"
        self.ask(engine, [["sodium", None]])
        size = self.file.stat().st_size
        self.note("Renal/c.md")
        self.ask(engine, [["sodium", "Renal"]])
        self.assertGreater(self.file.stat().st_size, size)

    def test_it_is_a_private_file(self):
        if os.name == "posix":
            self.ask(self.v.dir / "System/find.py", [["sodium", None]])
            self.assertEqual(self.file.stat().st_mode & 0o077, 0)            # it holds the words of their notes
        self.assertIn("System/.search-index", (REPO / ".gitignore").read_text(encoding="utf8"))
        import migrate
        import update
        self.assertIn("System/.search-index", update.STUDENT_FILES)
        self.assertIn("System/.search-index", migrate.STUDENT_FILES)


if __name__ == "__main__":
    unittest.main()
