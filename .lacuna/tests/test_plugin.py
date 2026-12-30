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
import lacuna  # noqa: E402
import update  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_update import STUDENT, release_folder  # noqa: E402

TODAY = "2026-12-20"
TOOLS = ("find", "log", "ingest", "clean", "tidy", "migrate", "update", "guard", "organize")


def tracked(into, leave_out=()):
    out = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"], cwd=REPO,
                         capture_output=True, text=True, encoding="utf8", check=True).stdout.split("\0")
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
    out = subprocess.run(["git", "tag", "--list", "v*"], cwd=REPO, capture_output=True, text=True, encoding="utf8").stdout.split()
    return sorted(out, key=lambda t: tuple(int(x) for x in t[1:].split(".")))


class Plugin(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="lacuna-plugin-test-"))
        cls.plugin = tracked(cls.tmp / "plugin")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def lacuna(self, *args, cwd, stdin=None):
        """Run one of the plugin's scripts in a folder, as the plugin's skills and hooks do: `find ...` runs
        System/find.py, anything else (setup, plugin-hello, no argument) runs System/lacuna.py."""
        env = {k: v for k, v in os.environ.items() if k not in ("LACUNA_VAULT", "CLAUDE_PROJECT_DIR")}
        env["LACUNA_TODAY"] = TODAY
        tool, rest = (args[0], args[1:]) if args and args[0] in TOOLS else ("lacuna", args)
        return subprocess.run([sys.executable, str(self.plugin / "System" / f"{tool}.py"), *rest], cwd=cwd, env=env,
                              input=stdin, capture_output=True, text=True, encoding="utf8")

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
        self.assertIn('python3 "${CLAUDE_PLUGIN_ROOT}/System/lacuna.py" plugin-hello',
                      hooks["hooks"]["SessionStart"][0]["hooks"][0]["command"])
        self.assertIn('python3 "${CLAUDE_PLUGIN_ROOT}/System/guard.py"', hooks["hooks"]["Stop"][0]["hooks"][0]["command"])
        self.assertFalse((REPO / "bin").exists(), "claude.ai refuses plugins with a bin/ folder")
        for name in ("lacuna", "quiz", "log-misses", "import"):
            head = (REPO / "skills" / name / "SKILL.md").read_text(encoding="utf8").split("---")[1]
            self.assertIn(f"name: {name}\n", head)

    def test_zip_leaves_the_plugin_out(self):
        """A vault from the ZIP must not look like the plugin, or its scripts would work on the wrong folder."""
        for attrs in REPO.rglob(".gitattributes"):
            if "node_modules" not in attrs.parts:
                self.assertNotIn("export-ignore", attrs.read_text(encoding="utf8"), "the plugin directory refuses export-ignore")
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
                    "Dashboard.md", "Inbox/_What to drop here.md", "AGENTS.md"):
            self.assertTrue((vault / rel).exists(), rel)
        # Only the student's side lands in the folder: no engine, no skills, nothing empty.
        for rel in ("System/lacuna.py", "System/find.py", ".claude", "Tutor/Skills", "Sources", "Library", "Archive", "Weak Spots", "Sessions"):
            self.assertFalse((vault / rel).exists(), rel)
        self.assertEqual([d for d in vault.rglob("*") if d.is_dir() and not any(d.iterdir())], [])
        rules, full = (vault / "AGENTS.md").read_text(encoding="utf8"), (REPO / "AGENTS.md").read_text(encoding="utf8")
        for n in range(1, 8):
            line = next(x for x in full.splitlines() if x.startswith(f"{n}. **"))
            self.assertIn(line, rules, "the short rules come from AGENTS.md")
        self.assertLess(len(rules.split()), 500)
        self.assertNotIn(str(self.tmp), rules)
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

    def test_setup_keeps_every_file_already_there(self):
        """A folder can already have files with the names Lacuna uses. None may be lost or changed."""
        vault = self.folder("lived-in folder")
        starter = [p.relative_to(self.plugin).as_posix() for p in self.plugin.rglob("*") if p.is_file()
                   and p.relative_to(self.plugin).as_posix() in lacuna.vault.STARTER]
        self.assertEqual(sorted(starter), sorted(lacuna.vault.STARTER))
        made = ["AGENTS.md", "CLAUDE.md", "README.md", "System/brief.md", "System/misses.csv", "System/exams.csv", "Weak Spots/Not filed.md"]
        for n, rel in enumerate(starter + made):
            (vault / rel).parent.mkdir(parents=True, exist_ok=True)
            (vault / rel).write_text(f"theirs {n}\n", encoding="utf8")
        (vault / "Dashboard (your note).md").write_text("theirs too\n", encoding="utf8")
        before = sorted(digest(vault / r) for r in files(vault))
        r = self.lacuna("setup", "--defaults", cwd=vault)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("your note there is now Dashboard (your note 2).md", r.stdout)
        self.assertIn("your note there is now System/brief (your note).md", r.stdout)
        for _ in range(2):
            after = [digest(vault / r) for r in files(vault)]
            self.assertEqual([d for d in before if d not in after], [], "a file of theirs was changed or lost")
            self.assertIn("# Lacuna", (vault / "Dashboard.md").read_text(encoding="utf8"))
            self.assertNotIn("your note", self.lacuna(cwd=vault).stdout)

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
        self.assertIn(f"LACUNA PLUGIN FOLDER: {self.plugin.resolve()}", r.stdout)

    def test_other_projects_are_left_alone(self):
        """v0.5.0 took any folder with a System/config.json for a vault."""
        other = self.folder("other project")
        (other / "System").mkdir()
        (other / "Inbox").mkdir()
        (other / "Inbox/Psych outline.md").write_text("# theirs\n", encoding="utf8")
        (other / "Dashboard.md").write_text("theirs\n", encoding="utf8")
        for config in ('{"exams": [], "systems": {"a": ["A", 12]}, "names": {}}', '{"port": 80}', "not json"):
            (other / "System/config.json").write_text(config, encoding="utf8")
            before = {r: digest(other / r) for r in files(other)}
            hello = self.lacuna("plugin-hello", cwd=other)
            self.assertEqual((hello.returncode, hello.stdout), (0, ""), config)
            for args in ((), ("setup", "--defaults"), ("ingest",), ("tidy",), ("organize", "apply", "--yes"), ("organize", "undo"),
                         ("log", "im", "GAP | x")):
                self.assertEqual(self.lacuna(*args, cwd=other).returncode, 1, args)
            quiz = [("user", "quiz me"), ("skill", "lacuna:quiz")] + [("user", "B")] * 4
            self.assertIsNone(self.guard(self.transcript("other", *quiz), other))
            self.assertEqual(before, {r: digest(other / r) for r in files(other)})

    def test_a_typo_in_the_settings_is_reported(self):
        vault = self.folder("typo vault")
        self.lacuna("setup", "--defaults", cwd=vault)
        text = (vault / "System/config.json").read_text(encoding="utf8")
        (vault / "System/config.json").write_text(text.replace('"version": 1,', '"version": 1'), encoding="utf8")
        for args in (("plugin-hello",), ()):
            r = self.lacuna(*args, cwd=vault)
            self.assertIn("config.json", r.stdout, args)
            self.assertNotIn("Traceback", r.stderr, args)

    def test_the_students_own_rules_file_is_kept(self):
        vault = self.folder("own rules")
        (vault / "AGENTS.md").write_text("mine\n", encoding="utf8")
        self.lacuna("setup", "--defaults", cwd=vault)
        self.assertEqual((vault / "AGENTS.md").read_text(encoding="utf8"), "mine\n")
        (vault / "AGENTS.md").unlink()
        self.lacuna(cwd=vault)
        made = (vault / "AGENTS.md").read_text(encoding="utf8")
        self.lacuna(cwd=vault)
        self.assertEqual((vault / "AGENTS.md").read_text(encoding="utf8"), made)
        (vault / "AGENTS.md").write_text(made + "8. My own rule.\n", encoding="utf8")
        self.lacuna(cwd=vault)
        self.assertIn("8. My own rule.", (vault / "AGENTS.md").read_text(encoding="utf8"))

    def test_update_points_to_the_plugin(self):
        r = self.lacuna("update", cwd=self.folder("update vault"))
        self.assertEqual(r.returncode, 0)
        self.assertIn("claude plugin update lacuna@<marketplace>", r.stdout)

    # ------------------------------------------------------------ /lacuna migrate

    def set_up_zip_vault(self, vault):
        r = subprocess.run([sys.executable, "System/lacuna.py", "setup", "--defaults"], cwd=vault, capture_output=True, text=True, encoding="utf8")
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

        self.assertIn("move this vault onto the plugin", self.lacuna("plugin-hello", cwd=vault).stdout)

        r = self.lacuna("migrate", "--check", cwd=vault)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("  - System/ (", r.stdout)
        print("\n" + r.stdout) if os.environ.get("SHOW") else None
        self.assertEqual(everything, files(vault), "--check changed something")

        r = self.lacuna("migrate", cwd=vault)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("Left in place because you changed them (delete any you no longer need) (1):\n  - .claude/skills/lacuna-tutor/SKILL.md", r.stdout)
        self.assertIn("Rebuilt the Dashboard: Built:", r.stdout)
        for rel in ("System/lacuna.py", "System/update.py", "System/vault.py", "System/organize.py", "System/release-history.json",
                    "README.md", "Tutor/Skills/tutor.md", ".claude/skills/socratic-tutor/SKILL.md", ".claude/settings.json", ".lacuna"):
            self.assertFalse((vault / rel).exists(), rel)
        self.assertEqual(before, {r: digest(vault / r) for r in mine}, "migrate changed a student file")
        self.assertIn("Written by Lacuna", (vault / "AGENTS.md").read_text(encoding="utf8"))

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
                for part in (".claude-plugin", "hooks", "skills", ".lacuna/site"):  # what the release ZIP leaves out
                    shutil.rmtree(vault / part, ignore_errors=True)
                self.set_up_zip_vault(vault)
                kept = {r: digest(vault / r) for r in STUDENT}
                # The student only says "move to the plugin" or "update Lacuna": the session note tells the AI how.
                hint = self.lacuna("plugin-hello", cwd=vault)
                self.assertIn("move this vault onto the plugin", hint.stdout, hint.stdout + hint.stderr)
                self.assertIn('migrate.py" --check', hint.stdout)
                self.assertIn("update Lacuna", hint.stdout)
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


    # ------------------------------------------------------------ the hooks' own commands
    def bin_with(self, names, broken=()):
        """A folder where Python answers only to these names, and `broken` names exist but fail
        (on Windows, `python3` is often a stand-in that only points to the Microsoft Store)."""
        base = self.folder("bin " + "-".join((*names, "x", *broken)))
        if os.name != "nt":
            for name in (*names, *broken):
                shim = base / name
                shim.write_text("#!/bin/sh\n" + (f'exec "{sys.executable}" "$@"\n' if name in names else "exit 49\n"))
                shim.chmod(0o755)
            return str(base)
        subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(base / "v")], check=True, capture_output=True)
        scripts = base / "v/Scripts"
        real = (scripts / "python.exe").read_bytes()
        for old in scripts.glob("p*.exe"):
            old.unlink()
        for name in names:
            (scripts / f"{name}.exe").write_bytes(real)
        root = Path(os.environ["SystemRoot"])
        for name in broken:
            shutil.copy(root / "System32/where.exe", scripts / f"{name}.exe")
        return os.pathsep.join(map(str, (scripts, root / "System32", root / "System32/WindowsPowerShell/v1.0")))

    def shells(self):
        """The shells Claude Code runs a hook in: sh on Mac and Linux; Git Bash, or PowerShell without it, on Windows."""
        if os.name != "nt":
            return {"sh": ["/bin/sh", "-c"]}
        found = {"PowerShell": ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command"]}
        git = shutil.which("git")
        for up in Path(git).resolve().parents if git else ():       # git.exe can sit in Git/cmd or deeper
            if (up / "bin/bash.exe").exists():
                found["Git Bash"] = [str(up / "bin/bash.exe"), "-c"]
        return found

    def test_hooks_find_python_under_any_name(self):
        vault = self.folder("hook vault")
        self.lacuna("setup", "--defaults", cwd=vault)
        hooks = json.loads((REPO / "hooks/hooks.json").read_text(encoding="utf8"))["hooks"]
        start, stop = (hooks[k][0]["hooks"][0]["command"] for k in ("SessionStart", "Stop"))
        home = json.loads((REPO / ".claude/settings.json").read_text(encoding="utf8"))["hooks"]["SessionStart"][0]["hooks"][0]["command"]
        transcript = self.transcript("hook", ("skill", "lacuna:quiz"), *[("user", "B")] * 5)
        event = json.dumps({"transcript_path": str(transcript), "cwd": str(vault), "stop_hook_active": False})
        env = {k: v for k, v in os.environ.items() if k != "LACUNA_VAULT"}
        for names, broken in ((["python3"], []), (["python"], []), (["py"], []), (["py"], ["python3", "python"])):
            path = self.bin_with(names, broken)
            for shell, run in self.shells().items():
                def hook(command, **where):
                    for key, folder in where.items():      # Claude Code fills these in and also sets them
                        command = command.replace("${%s}" % key, str(folder))
                    return subprocess.run([*run, command], cwd=vault, input=event, capture_output=True, text=True,
                                          encoding="utf8", errors="replace", env={**env, "PATH": path, **{k: str(v) for k, v in where.items()}})
                with self.subTest(shell=shell, names=names, broken=broken):
                    r = hook(start, CLAUDE_PLUGIN_ROOT=self.plugin)
                    self.assertEqual(r.stdout.count("LACUNA PLUGIN FOLDER: "), 1, r.stdout[-300:] + r.stderr)
                    self.assertEqual(r.returncode, 0, r.stderr)
                    r = hook(stop, CLAUDE_PLUGIN_ROOT=self.plugin)
                    self.assertEqual((r.returncode, r.stdout.count('"decision"')), (0, 1), r.stdout + r.stderr)
                    self.assertEqual(json.loads(r.stdout)["decision"], "block")
                    r = hook(home, CLAUDE_PROJECT_DIR=self.plugin)
                    self.assertEqual((r.returncode, r.stdout.count("Lacuna vault: ")), (0, 1), r.stdout + r.stderr)

    # ------------------------------------------------------------ the save guard (Stop hook)

    def transcript(self, name, *turns):
        """A Claude Code transcript: ("user", text), ("skill", name), ("bash", command, what it printed) or ("assistant", text)."""
        lines = []
        for n, (kind, value, *said) in enumerate(turns):
            if kind == "user":
                lines.append({"type": "user", "message": {"role": "user", "content": value}})
            elif kind == "assistant":
                lines.append({"type": "assistant", "message": {"content": [{"type": "text", "text": value}]}})
            else:
                tool = {"skill": ("Skill", {"skill": value}), "bash": ("Bash", {"command": value})}[kind]
                lines.append({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": f"t{n}", "name": tool[0], "input": tool[1]}]}})
                lines.append({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": f"t{n}", "content": [{"type": "text", "text": (said or ["ok"])[0]}]}]}})
        path = self.tmp / f"{name}.jsonl"
        path.write_text("\n".join(json.dumps(x) for x in lines) + "\n", encoding="utf8")
        return path

    def guard(self, transcript, cwd, active=False):
        data = {"transcript_path": str(transcript), "cwd": str(cwd), "stop_hook_active": active, "hook_event_name": "Stop"}
        r = self.lacuna("guard", cwd=cwd, stdin=json.dumps(data))
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)["reason"] if r.stdout.strip() else None

    def test_save_guard(self):
        vault = self.folder("guard vault")
        self.lacuna("setup", "--defaults", cwd=vault)
        quiz = [("user", "quiz me on hyponatremia"), ("skill", "lacuna:lacuna-tutor"), ("assistant", "First question...")]
        answers = [("user", "B"), ("assistant", "Why?"), ("user", "because of volume"), ("assistant", "Next..."), ("user", "C")]
        # Three answers since tutoring started and nothing saved: Claude is asked to save.
        reason = self.guard(self.transcript("unsaved", *quiz, *answers), vault)
        self.assertIn("answered 3 times", reason)
        # Saved after the second answer: only one is waiting, so it may stop.
        saved = quiz + answers[:3] + [("bash", 'python3 System/log.py im "WRONG | hypovolemic-hyponatremia | x"', "SAVED 1 line(s) to Sessions/2026-12-13 im.md")] + answers[3:]
        self.assertIsNone(self.guard(self.transcript("saved", *saved), vault))
        # A save that was refused isn't a save, and neither is reading the instructions.
        for said in ('{"saved": false, "problems": ["subject is missing"]}', "usage: python3 System/record.py", '[{"saved": true}, {"saved": false}]'):
            tried = quiz + answers[:3] + [("bash", "python3 System/record.py", said)] + answers[3:]
            self.assertIn("answered 3 times", self.guard(self.transcript("refused", *tried), vault), said)
        kept = quiz + answers[:3] + [("bash", "python3 System/record.py", '{\n "saved": true,\n "id": "x:5"}')] + answers[3:]
        self.assertIsNone(self.guard(self.transcript("kept", *kept), vault))
        # Settling a topic or a link saves no answer.
        for said in ('{"saved": true, "topic": "av-node"}', '{"saved": true}'):
            other = quiz + answers[:3] + [("bash", "python3 System/record.py", said)] + answers[3:]
            self.assertIn("answered 3 times", self.guard(self.transcript("other", *other), vault), said)
        exam = quiz + answers[:3] + [("bash", "python3 System/record.py", '{"saved": true, "misses": 2, "score": true}')] + answers[3:]
        self.assertIsNone(self.guard(self.transcript("exam", *exam), vault))
        # It asks once: when Claude is already continuing because of it, it lets the stop through.
        self.assertIsNone(self.guard(self.transcript("unsaved", *quiz, *answers), vault, active=True))
        # No tutoring, or not a Lacuna vault: never in the way.
        chat = [("user", "hi"), ("assistant", "hello"), ("user", "what's on my dashboard"), ("user", "ok"), ("user", "thanks")]
        self.assertIsNone(self.guard(self.transcript("chat", *chat), vault))
        self.assertIsNone(self.guard(self.transcript("unsaved", *quiz, *answers), self.folder("not a vault")))
        # /quiz typed as a command starts tutoring too.
        typed = [("user", "<command-name>/lacuna:quiz</command-name>"), ("assistant", "Q1")] + answers
        self.assertIn("answered 3 times", self.guard(self.transcript("typed", *typed), vault))


if __name__ == "__main__":
    unittest.main()
