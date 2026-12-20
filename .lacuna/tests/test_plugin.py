"""The Claude Code plugin: its manifests, setup in an empty folder, the session hook, and /lacuna migrate.

Every test runs a copy of the plugin (the tracked files, as a plugin install copies them) on
throwaway folders, so nothing here touches this checkout. Run from the repo root:
python3 -m unittest discover -s .lacuna/tests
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
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO / "System"))
import update  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_update import STUDENT, release_folder  # noqa: E402

TODAY = "2026-12-20"


def tracked(into, leave_out=(".lacuna/site/",)):
    out = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"], cwd=REPO,
                         capture_output=True, text=True, check=True).stdout.split("\0")
    for rel in out:
        if rel and not rel.startswith(leave_out) and (REPO / rel).is_file():
            (into / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(REPO / rel, into / rel)
    return into


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def files(root):
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file())


def release_tags():
    out = subprocess.run(["git", "tag", "--list", "v*"], cwd=REPO, capture_output=True, text=True).stdout.split()
    return sorted(out, key=lambda t: tuple(int(x) for x in t[1:].split(".")))


class Plugin(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="lacuna-plugin-test-"))
        cls.plugin = tracked(cls.tmp / "plugin")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def lacuna(self, *args, cwd):
        env = {k: v for k, v in os.environ.items() if k not in ("LACUNA_VAULT", "CLAUDE_PROJECT_DIR")}
        env["LACUNA_TODAY"] = TODAY
        return subprocess.run([sys.executable, str(self.plugin / "bin/lacuna"), *args], cwd=cwd, env=env,
                              capture_output=True, text=True)

    def folder(self, name):
        d = self.tmp / name
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir()
        return d

    # ------------------------------------------------------------ manifests

    def test_manifests(self):
        plugin = json.loads((REPO / ".claude-plugin/plugin.json").read_text(encoding="utf8"))
        market = json.loads((REPO / ".claude-plugin/marketplace.json").read_text(encoding="utf8"))
        self.assertEqual(plugin["name"], "lacuna")
        self.assertEqual(plugin["version"], update.VERSION, "plugin.json and System/update.py must name the same version")
        self.assertEqual([p["name"] for p in market["plugins"]], ["lacuna"])
        self.assertEqual(market["plugins"][0]["source"], "./")
        for path in plugin["skills"]:
            self.assertTrue(path.startswith("./") and (REPO / path).is_dir(), path)
        hooks = json.loads((REPO / "hooks/hooks.json").read_text(encoding="utf8"))
        self.assertIn("${CLAUDE_PLUGIN_ROOT}/bin/lacuna", hooks["hooks"]["SessionStart"][0]["hooks"][0]["command"])
        for name in ("lacuna", "quiz", "log-misses", "import"):
            head = (REPO / "skills" / name / "SKILL.md").read_text(encoding="utf8").split("---")[1]
            self.assertIn(f"name: {name}\n", head)
        mode = subprocess.run(["git", "ls-files", "-s", "bin/lacuna"], cwd=REPO, capture_output=True, text=True).stdout
        if mode:
            self.assertTrue(mode.startswith("100755"), "bin/lacuna must be executable in git")

    def test_zip_leaves_the_plugin_out(self):
        """A vault from the ZIP must not look like the plugin, or its scripts would work on the wrong folder."""
        for rel in (".claude-plugin", "bin", "hooks", "skills"):
            r = subprocess.run(["git", "check-attr", "export-ignore", rel], cwd=REPO, capture_output=True, text=True)
            self.assertIn("export-ignore: set", r.stdout, rel)
        shipped = update.release_files(release_folder(self.folder("zip")))
        self.assertIn("System/vault.py", shipped)
        self.assertFalse([r for r in shipped if r.startswith((".claude-plugin/", "bin/", "hooks/", "skills/"))])

    # ------------------------------------------------------------ a new vault with the plugin

    def test_setup_in_an_empty_folder(self):
        vault = self.folder("new vault")
        before = {r: digest(self.plugin / r) for r in ("System/lacuna.py", "Tutor/Rules.md")}
        r = self.lacuna("setup", "--defaults", cwd=vault)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        for rel in ("System/config.json", "Start Here.md", "Tutor/Rules.md", "Tutor/Error Types.md", ".obsidian/app.json",
                    "Dashboard.md", "Sessions/_template.md"):
            self.assertTrue((vault / rel).exists(), rel)
        # Only the student's side lands in the folder: no engine, no skills, no rules file.
        for rel in ("System/lacuna.py", "System/find.py", "AGENTS.md", ".claude", "Tutor/Skills"):
            self.assertFalse((vault / rel).exists(), rel)
        self.assertFalse((self.plugin / "System/config.json").exists(), "setup wrote into the plugin")
        self.assertEqual(before, {r: digest(self.plugin / r) for r in before})

        r = self.lacuna("log", "im", "GAP | pheochromocytoma", cwd=vault)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue(list((vault / "Sessions").glob("* im.md")))
        (vault / "Sources/Internal Medicine").mkdir(parents=True, exist_ok=True)
        (vault / "Sources/Internal Medicine/Hyponatremia.md").write_text("# Hyponatremia\nCheck serum osmolality first.\n", encoding="utf8")
        r = self.lacuna("find", "hyponatremia", cwd=vault / "Sources")    # from a subfolder too
        self.assertIn("Hyponatremia.md", r.stdout, r.stderr)
        r = self.lacuna(cwd=vault)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("Built:", r.stdout)
        self.assertEqual(self.lacuna("where", "Tutor/Skills/tutor.md", cwd=vault).stdout.strip(),
                         str((self.plugin / "Tutor/Skills/tutor.md").resolve()))
        self.assertEqual(self.lacuna("where", "Tutor/Rules.md", cwd=vault).stdout.strip(),
                         str((vault / "Tutor/Rules.md").resolve()))

    def test_setup_refuses_the_plugin_folder(self):
        r = self.lacuna("setup", "--defaults", cwd=self.plugin)
        self.assertEqual(r.returncode, 1)
        self.assertFalse((self.plugin / "System/config.json").exists())

    def test_session_hook(self):
        r = self.lacuna("plugin-hello", cwd=self.folder("some other project"))
        self.assertEqual((r.returncode, r.stdout), (0, ""), "the hook must stay quiet outside a Lacuna vault")
        vault = self.folder("hook vault")
        self.lacuna("setup", "--defaults", cwd=vault)
        r = self.lacuna("plugin-hello", cwd=vault)
        self.assertIn("# Lacuna vault", r.stdout)
        self.assertIn("follow the Lacuna rules above", r.stdout)

    def test_update_points_to_the_plugin(self):
        r = self.lacuna("update", cwd=self.folder("update vault"))
        self.assertEqual(r.returncode, 0)
        self.assertIn("claude plugin update lacuna@lacuna-socratic", r.stdout)

    # ------------------------------------------------------------ /lacuna migrate

    def set_up_zip_vault(self, vault):
        r = subprocess.run([sys.executable, "System/lacuna.py", "setup", "--defaults"], cwd=vault, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        for rel, text in STUDENT.items():
            (vault / rel).parent.mkdir(parents=True, exist_ok=True)
            (vault / rel).write_text(text, encoding="utf8")
        return vault

    def test_migrate(self):
        vault = self.set_up_zip_vault(release_folder(self.folder("zip vault")))
        with open(vault / "Tutor/Rules.md", "a", encoding="utf8") as f:
            f.write("\n10. My own rule.\n")
        with open(vault / ".claude/skills/lacuna-tutor/SKILL.md", "a", encoding="utf8") as f:
            f.write("\nMy tweak.\n")
        mine = list(STUDENT) + ["System/config.json", "System/misses.csv", "Tutor/Rules.md", "Start Here.md",
                                ".obsidian/app.json", "Sessions/_template.md", ".claude/skills/lacuna-tutor/SKILL.md"]
        before = {r: digest(vault / r) for r in mine}
        everything = files(vault)

        self.assertIn("/lacuna migrate", self.lacuna("plugin-hello", cwd=vault).stdout)

        r = self.lacuna("migrate", "--check", cwd=vault)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("  - System/ (", r.stdout)
        print("\n" + r.stdout) if os.environ.get("SHOW") else None
        self.assertEqual(everything, files(vault), "--check changed something")

        r = self.lacuna("migrate", cwd=vault)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("Left in place because you changed them (delete any you no longer need) (1):\n  - .claude/skills/lacuna-tutor/SKILL.md", r.stdout)
        self.assertIn("Rebuilt the Dashboard: Built:", r.stdout)
        for rel in ("System/lacuna.py", "System/update.py", "System/vault.py", "System/release-history.json", "AGENTS.md",
                    "README.md", "Tutor/Skills/tutor.md", ".claude/skills/socratic-tutor/SKILL.md", ".claude/settings.json", ".lacuna"):
            self.assertFalse((vault / rel).exists(), rel)
        self.assertEqual(before, {r: digest(vault / r) for r in mine}, "migrate changed a student file")

        # The vault now runs from the plugin, and migrating again does nothing.
        self.assertEqual(self.lacuna("log", "im", "GAP | pheochromocytoma", cwd=vault).returncode, 0)
        self.assertIn("already uses the plugin", self.lacuna("migrate", cwd=vault).stdout)
        self.assertIn("# Lacuna vault", self.lacuna("plugin-hello", cwd=vault).stdout)

    def test_migrate_every_older_release(self):
        tags = release_tags()
        if not tags:
            self.skipTest("no release tags in this checkout")
        for tag in tags:
            with self.subTest(tag=tag):
                vault = self.folder(f"vault {tag}")
                raw = subprocess.run(["git", "archive", "--format=zip", f"refs/tags/{tag}"], cwd=REPO,
                                     capture_output=True, check=True).stdout
                (self.tmp / f"{tag}.zip").write_bytes(raw)
                with zipfile.ZipFile(self.tmp / f"{tag}.zip") as f:
                    f.extractall(vault)
                self.set_up_zip_vault(vault)
                kept = {r: digest(vault / r) for r in STUDENT}
                r = self.lacuna("migrate", cwd=vault)
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                self.assertFalse((vault / "System/lacuna.py").exists())
                self.assertNotIn("Left in place", r.stdout, "an untouched vault should migrate completely")
                self.assertEqual(kept, {r: digest(vault / r) for r in STUDENT})
                self.assertEqual(self.lacuna(cwd=vault).returncode, 0)

    def test_migrate_refuses_a_developer_copy(self):
        vault = self.set_up_zip_vault(release_folder(self.folder("dev copy")))
        (vault / ".lacuna/dev-mode").write_text("")
        self.assertEqual(self.lacuna("migrate", cwd=vault).returncode, 1)
        self.assertTrue((vault / "System/lacuna.py").exists())


if __name__ == "__main__":
    unittest.main()
