"""Tests for System/update.py: updating a vault from every past release keeps everything the student made.

Run from the repo root: python3 -m unittest discover -s .lacuna/tests
The tests that start from a real past release need the git tags (CI checks out with fetch-depth 0).
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO / "System"))
sys.path.insert(0, str(REPO / ".lacuna/scripts"))
import release_history  # noqa: E402
import update  # noqa: E402

TAGS = release_history.tags()
STUDENT = {
    "Sources/Internal Medicine/My outline.md": "# My outline\n- hyponatremia: check volume status first\n",
    "Inbox/to read.md": "later\n",
    "Library/_mine.txt": "an original I keep here\n",
    "Sessions/my scratch.txt": "a session aside\n",
    "Archive/old outline.md": "old\n",
    "System/synonyms.txt": "MI | myocardial infarction\n",
    "System/review-queue.md": "- a note to review\n",
    "Tutor/tutor-status-im.md": "status\n",
    ".claude/skills/my-own-skill/SKILL.md": "---\nname: my-own-skill\n---\n",
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def snapshot(root, rels):
    return {r: digest(root / r) for r in rels if (root / r).is_file()}


sys.path.insert(0, str(REPO / ".lacuna/scripts"))
from release_history import ZIP_LEAVES_OUT  # noqa: E402  what the release ZIP leaves out


def release_folder(into):
    """What the next release ZIP will hold: the working tree's tracked and new files, without the website."""
    out = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"], cwd=REPO,
                         capture_output=True, text=True, encoding="utf8", check=True).stdout.split("\0")
    for rel in out:
        if rel and not rel.startswith(ZIP_LEAVES_OUT) and (REPO / rel).is_file():
            (into / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(REPO / rel, into / rel)
    return into


def leave_out_like_the_zip(folder):
    """A tag's git archive holds the plugin's own parts (v0.4.0 on); the release ZIP leaves them out."""
    for part in ZIP_LEAVES_OUT:
        shutil.rmtree(folder / part.rstrip("/"), ignore_errors=True)


def run(script, *args, cwd):
    return subprocess.run([sys.executable, str(script), *args], cwd=cwd, capture_output=True, text=True, encoding="utf8",
                          env=dict(os.environ, LACUNA_TODAY="2026-12-19"))


def lacuna_backups(vault):
    return [d for d in (vault / "Archive").iterdir() if d.name.startswith("Lacuna update")]


class UpdateFromEveryRelease(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="lacuna-update-test-"))
        cls.release = release_folder(cls.tmp / "release")
        cls.zip = cls.tmp / "lacuna.zip"
        with zipfile.ZipFile(cls.zip, "w") as f:
            for rel, p in update.release_files(cls.release).items():
                f.write(p, "lacuna/" + rel)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def old_vault(self, tag):
        """A student's vault as that release's ZIP gave it, set up, with their own files in it."""
        vault = self.tmp / f"vault-{tag}"
        shutil.rmtree(vault, ignore_errors=True)
        raw = subprocess.run(["git", "archive", "--format=zip", f"refs/tags/{tag}"], cwd=REPO, capture_output=True, check=True).stdout
        z = self.tmp / f"{tag}.zip"
        z.write_bytes(raw)
        with zipfile.ZipFile(z) as f:
            f.extractall(vault)
        leave_out_like_the_zip(vault)
        r = run("System/lacuna.py", "setup", "--defaults", cwd=vault)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        with open(vault / "System/misses.csv", "a", encoding="utf8") as f:
            f.write("q1,2026-12-01,Internal Medicine,Form 1,1,cardio,hyponatremia-workup,A → C,check volume first,wrong-branch,me,1\n")
        for rel, text in STUDENT.items():
            (vault / rel).parent.mkdir(parents=True, exist_ok=True)
            (vault / rel).write_text(text, encoding="utf8")
        with open(vault / "Tutor/Rules.md", "a", encoding="utf8") as f:
            f.write("\n10. My own rule.\n")
        with open(vault / "System/find.py", "a", encoding="utf8") as f:
            f.write("\n# my tweak\n")
        return vault

    def test_every_release_updates_cleanly(self):
        if not TAGS:
            self.skipTest("no release tags in this checkout")
        for tag in TAGS:
            with self.subTest(tag=tag):
                vault = self.old_vault(tag)
                mine = list(STUDENT) + ["System/config.json", "System/misses.csv", "System/exams.csv", "Tutor/Rules.md"]
                before = snapshot(vault, mine)

                r = run(self.release / "System/update.py", "--vault", str(vault), cwd=self.tmp)
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                self.assertIn(f"{tag} to v{update.VERSION}", r.stdout)
                self.assertNotIn("PROBLEM", r.stdout)

                # Nothing the student made changed, and their edited rules were kept.
                self.assertEqual(snapshot(vault, mine), before)
                # Every Lacuna file now matches the release, except the ones they edit themselves.
                for rel in update.release_files(self.release):
                    if not update.protected(rel) and rel not in update.YOURS_TO_EDIT | update.GENERATED:
                        self.assertEqual(digest(vault / rel), digest(self.release / rel), rel)
                # Old files are gone: CLAUDE.md (before v0.1.2) and Tutor/Prompts (before v0.2.0).
                self.assertFalse((vault / "CLAUDE.md").exists())
                self.assertFalse((vault / "Tutor/Prompts").exists())
                self.assertTrue((vault / "Tutor/Skills/tutor.md").exists())
                self.assertTrue((vault / "System/update.py").exists())
                # Their changed engine file and the new rules are saved for them in Archive/.
                backups = lacuna_backups(vault)
                self.assertFalse((backups[0] / "Your changed copies/System/release-history.json").exists(), "nobody edited it")
                self.assertEqual(len(backups), 1)
                self.assertIn("# my tweak", (backups[0] / "Your changed copies/System/find.py").read_text(encoding="utf8"))
                self.assertEqual(digest(backups[0] / f"New in v{update.VERSION}/Tutor/Rules.md"),
                                 digest(self.release / "Tutor/Rules.md"))
                # The new engine reads the old setup's data.
                r = run("System/lacuna.py", cwd=vault)
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                self.assertIn("1 misses", r.stdout)

                # The empty folders older setups made are gone after a tidy, and filing their notes loses nothing.
                (vault / "Sources/General").mkdir(exist_ok=True)
                (vault / "Sources/General/psych outline.md").write_text("# mood\n", encoding="utf8")
                self.assertEqual(run("System/organize.py", "apply", "--yes", cwd=vault).returncode, 0)
                self.assertEqual((vault / "Sources/Behavioral Health/psych outline.md").read_text(encoding="utf8"), "# mood\n")
                self.assertIn("My outline", (vault / "Weak Spots/Internal Medicine misses.md").read_text(encoding="utf8"))
                run("System/tidy.py", cwd=vault)
                self.assertFalse((vault / "Sources/General").exists())
                self.assertEqual(run("System/organize.py", "undo", cwd=vault).returncode, 0)
                self.assertEqual(snapshot(vault, mine), before)

                # "update Lacuna" from the updated vault (through a ZIP) changes nothing and saves nothing more.
                r = run(vault / "System/update.py", "--zip", str(self.zip), cwd=vault)
                self.assertIn("up to date", r.stdout, r.stdout + r.stderr)
                self.assertEqual(len(lacuna_backups(vault)), 1)

    def test_updating_when_the_screen_uses_an_older_encoding(self):
        """As on Windows, where a symbol like "≤" in the release notes would otherwise stop the update partway."""
        vault = self.old_vault(TAGS[-1])
        r = subprocess.run([sys.executable, str(self.release / "System/update.py"), "--vault", str(vault)], cwd=self.tmp, capture_output=True,
                           env=dict(os.environ, PYTHONIOENCODING="cp1252", PYTHONUTF8="0"))
        self.assertEqual((r.returncode, r.stderr), (0, b""))
        self.assertIn("Rebuilt the Dashboard: Built", r.stdout.decode("utf8"))

    def test_check_changes_nothing(self):
        if not TAGS:
            self.skipTest("no release tags in this checkout")
        vault = self.old_vault(TAGS[0])
        rels = sorted(p.relative_to(vault).as_posix() for p in vault.rglob("*") if p.is_file())
        before = snapshot(vault, rels)
        r = run(self.release / "System/update.py", "--vault", str(vault), "--check", cwd=self.tmp)
        self.assertIn("checking only", r.stdout, r.stdout + r.stderr)
        self.assertEqual(snapshot(vault, rels), before)
        self.assertEqual(sorted(p.relative_to(vault).as_posix() for p in vault.rglob("*") if p.is_file()), rels)


class Rules(unittest.TestCase):
    def test_student_files_are_protected(self):
        for rel in ["Sources/Internal Medicine/My outline.md", "Inbox/to read.md", "Library/_mine.txt" + "/x",
                    "Sessions/2026-12-10 im.md", "Weak Spots/Cardio.md", "Archive/old.md", "System/config.json",
                    "System/misses.csv", "System/synonyms.txt", "Sources/IM/_sub.md"]:
            self.assertTrue(update.protected(rel), rel)
        for rel in ["Sources/.gitkeep", "Inbox/_What to drop here.md", "Sessions/_template.md", "System/find.py", "AGENTS.md"]:
            self.assertFalse(update.protected(rel), rel)

    def test_refuses_a_developer_copy(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            (tmp / ".lacuna").mkdir()
            (tmp / ".lacuna/dev-mode").write_text("")
            out = StringIO()
            with redirect_stdout(out):
                self.assertEqual(update.run_update(REPO, tmp, check=True), 1)
            self.assertIn("git", out.getvalue())
        finally:
            shutil.rmtree(tmp)

    def test_refuses_an_unsafe_zip(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            with zipfile.ZipFile(tmp / "bad.zip", "w") as f:
                f.writestr("../escape.txt", "x")
            with self.assertRaises(ValueError):
                update.unpack(tmp / "bad.zip", tmp / "out")
            self.assertFalse((tmp.parent / "escape.txt").exists())
        finally:
            shutil.rmtree(tmp)

    def test_version_matches_changelog(self):
        top = next(l for l in (REPO / ".lacuna/CHANGELOG.md").read_text(encoding="utf8").splitlines() if l.startswith("## ["))
        self.assertIn(f"[{update.VERSION}]", top)

    def test_release_history_covers_every_tag(self):
        if not TAGS:
            self.skipTest("no release tags in this checkout")
        data = json.loads((REPO / "System/release-history.json").read_text(encoding="utf8"))
        earlier = [t for t in TAGS if t != f"v{update.VERSION}"]      # this version's own tag may exist already
        self.assertEqual(list(data["releases"]), earlier, "Run: python3 .lacuna/scripts/release_history.py")
        self.assertEqual(data, release_history.build())


if __name__ == "__main__":
    unittest.main()
