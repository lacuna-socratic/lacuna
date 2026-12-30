"""Filing notes: guesses, the plan, moves, undo, links and subject pages. Everything here is made up."""
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_engine import Vault  # noqa: E402
import lacuna, organize  # noqa: E402

LAW = ["Contracts", "Torts", "Criminal Law", "Criminal Procedure", "Art Law"]
WIKI = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")


def digests(root):
    """{contents: how many files hold them} for every file the student made."""
    out = {}
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root).parts
        if p.is_file() and rel[0] not in ("System", "Weak Spots", "Dashboard.md", "Tutor", ".claude", ".obsidian", "Start Here.md", "AGENTS.md"):
            h = hashlib.sha256(p.read_bytes()).hexdigest()
            out[h] = out.get(h, 0) + 1
    return out


def tree(root):
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file() and p.parts[len(root.parts)] in ("Sources", "Inbox", "Old notes"))


def broken_links(root):
    out = []
    for page in [root / "Dashboard.md", *(root / "Weak Spots").glob("*.md")]:
        for target in WIKI.findall(page.read_text(encoding="utf8")):
            t = target.rstrip("\\")
            if not (root / (t + ".md")).exists():
                out.append(f"{page.name}: {t}")
    return out


class LawVault(unittest.TestCase):
    def setUp(self):
        self.v = Vault()
        self.addCleanup(self.v.close)
        self.setup_with(exam="other", exam_name="Bar exam", systems="custom", custom_systems=LAW)

    def setup_with(self, **answers):
        (self.v.dir / "a.json").write_text(json.dumps(answers), encoding="utf8")
        r = self.v.run("lacuna.py", "setup", "--answers", "a.json")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        (self.v.dir / "a.json").unlink()

    def put(self, rel, text="# A note\n\nWords.\n"):
        p = self.v.dir / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf8")
        return p

    def organize(self, *args):
        r = self.v.run("organize.py", *args)
        self.assertNotIn("Traceback", r.stderr)
        return r


class Guess(unittest.TestCase):
    def test_subject(self):
        for name, want in (("Contracts lecture", "Contracts"), ("contract_notes", "Contracts"), ("heart failure", None),
                           ("Criminal Procedure outline", "Criminal Procedure"), ("Torts and Contracts", None), ("TortsOutline", "Torts"),
                           ("lecture 4", None), ("art law", "Art Law")):
            self.assertEqual(organize.find_subject(name, LAW), want, name)
        med = list(organize.CLERKSHIPS)
        for name, want in (("psych outline", "Psychiatry"), ("Cardio", "Internal Medicine"), ("Family Medicine notes", "Family Medicine"),
                           ("Emergency medicine", "Emergency Medicine"), ("psych and neuro", None), ("time", None)):
            self.assertEqual(organize.find_subject(name, med), want, name)

    def test_kind(self):
        for name, want in (("Torts outline (merged)", "Outlines"), ("Practice Exam 3 Incorrects", "Practice Forms"), ("qbank incorrects", "Incorrects"),
                           ("Pathology textbook", "Books"), ("flashcards", "Decks"), ("slide deck", None), ("lecture 4", None),
                           ("my notes", "Outlines"), ("notes from the textbook", None), ("platform", None), ("Core Pass Layer", "Outlines")):
            self.assertEqual(organize.find_kind(name), want, name)

    def test_subjects_of_older_vaults(self):
        self.assertEqual(organize.subjects({"subjects": ["General"], "systems": {"a": ["Contracts", 1, 1], "b": ["A/B", 1, 1]}}), ["Contracts", "A-B"])
        self.assertEqual(organize.subjects({"subjects": ["Psychiatry", "General"], "systems": {}}), ["Psychiatry"])
        systems = organize.subjects({"subjects": ["General"], "systems": lacuna.STEP2_SYSTEMS})
        self.assertEqual(len(systems), 14)
        for name, want in (("cardio outline", "Cardiovascular"), ("psych", "Behavioral Health"), ("GI bleed notes", "Gastrointestinal"),
                           ("renal", "Renal, Urinary and Reproductive"), ("lecture 4", None)):
            self.assertEqual(organize.find_subject(name, systems), want, name)
        self.assertEqual(set(organize.ALIASES), set(organize.CLERKSHIPS) | set(systems), "every preset subject has its short names")

    def test_step_notes_by_system_or_subject(self):
        for answers, want in (({}, "Cardiovascular"), ({"folders": "system", "shelves": ["im"]}, "Cardiovascular"),
                              ({"folders": "subject"}, "Internal Medicine"), ({"shelves": ["im", "psych"]}, "Internal Medicine")):
            subs = lacuna.build_config(dict(answers, exam="step2"))["subjects"]
            self.assertEqual(organize.find_subject("cardio outline", subs), want, answers)


class TopicNames(LawVault):
    def topics(self, *names):
        self.setup_with(exam="other", exam_name="Exam", systems="custom", custom_systems=list(names))
        return {v[0]: k for k, v in json.loads(self.v.read("System/config.json"))["systems"].items()}

    def test_every_topic_gets_its_own_code(self):
        for names in (("循環器", "呼吸器", "腎臓"), ("C", "C++", "C#"), ("القلب", "الرئة"), ("🫀", "🧠"), ("内科 A", "外科 A")):
            codes = self.topics(*names)
            self.assertEqual(len(codes), len(names), codes)
            self.assertTrue(all(codes.values()), codes)
        self.assertEqual(list(self.topics("Torts", "Con Law", " torts ").values()), ["torts", "con-law"])

    def test_answers_and_pages_stay_apart(self):
        codes = self.topics("C", "C++", "C#", "循環器")
        self.assertEqual(self.topics("循環器", "C#", "C++", "C"), codes, "setup again, in another order, keeps each code")
        for i, (name, code) in enumerate(codes.items()):
            r = self.v.run("log.py", name, f"NEW | {name} | {code} | topic-{i} | a → b | rule {i} | knowledge")
            self.assertIn("SAVED", r.stdout)
            self.assertNotIn("couldn't", r.stdout)
        pages = [p.read_text(encoding="utf8") for p in (self.v.dir / "Weak Spots").glob("*.md")]
        for i in range(4):
            self.assertEqual(sum(f"> rule {i}\n" in p for p in pages), 1)
            self.assertEqual(sum(p.split("\n")[0].endswith(" misses") and f"rule {i} " in p for p in pages), 1)

    def test_a_file_that_could_be_either_waits(self):
        self.topics("C++", "C#")
        self.put("Inbox/C# lecture.md")
        self.assertIn("NEEDS A PLACE: C# lecture.md", self.v.run("ingest.py").stdout)
        self.organize("set", "Inbox/C# lecture.md", "C#")
        self.organize("apply", "--yes")
        self.assertTrue((self.v.dir / "Sources/C/C# lecture.md").exists())


class Setup(LawVault):
    def test_topics_are_subjects_and_no_empty_folders(self):
        cfg = json.loads(self.v.read("System/config.json"))
        self.assertEqual(cfg["subjects"], LAW)
        self.assertEqual([p.name for p in (self.v.dir / "Sources").iterdir() if p.is_dir()], [])
        empty = [p for p in self.v.dir.rglob("*") if p.is_dir() and not any(p.iterdir()) and "Weak Spots" in p.name]
        self.assertEqual(empty, [])

    def test_a_topic_with_a_slash(self):
        self.setup_with(exam="other", systems="custom", custom_systems=["Trusts/Wills", "Torts"])
        r = self.v.run("log.py", "Trusts/Wills".replace("/", "-"), "NEW | Trusts/Wills | trusts-wills | a-code | x → y | rule | knowledge")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(self.v.run("lacuna.py").returncode, 0)
        self.assertEqual(broken_links(self.v.dir), [])


class Inbox(LawVault):
    def test_sure_ones_are_filed_and_the_rest_wait(self):
        self.put("Inbox/Contracts outline.md")
        self.put("Inbox/torts practice exam 2.txt", "Question 1\n")
        self.put("Inbox/Contracts lecture.txt", "Offer\n")
        self.put("Inbox/notes (3).md")
        r = self.v.run("ingest.py")
        self.assertIn("Added Sources/Contracts/Contracts outline.md", r.stdout)
        self.assertTrue((self.v.dir / "Sources/Torts/torts practice exam 2.md").exists())
        self.assertTrue((self.v.dir / "Library/Torts/torts practice exam 2.txt").exists())
        self.assertIn("Added Sources/Contracts/Contracts lecture.md", r.stdout)
        self.assertIn("NEEDS A PLACE: notes (3).md", r.stdout)
        self.assertTrue((self.v.dir / "Inbox/notes (3).md").exists())
        self.assertFalse((self.v.dir / "Sources/General").exists())
        self.assertIn("Sources/Torts/torts practice exam 2.md", self.v.read("System/review-queue.md"))
        self.organize("undo")
        self.assertTrue((self.v.dir / "Inbox/torts practice exam 2.txt").exists())
        self.assertTrue((self.v.dir / "Inbox/Contracts outline.md").exists())
        self.assertNotIn("Sources/", self.v.read("System/review-queue.md"))

    def asked(self):
        return [x.split("logged yet: ")[1].split(" (say")[0] for x in self.v.read("Dashboard.md").splitlines() if "not logged yet" in x]

    def test_the_tutor_clears_notes_with_no_results(self):
        self.put("Inbox/Contracts outline.md")
        self.put("Inbox/torts practice exam 2.txt", "Question 1\n")
        out = self.v.run("ingest.py").stdout
        self.assertIn("NO RESULTS IN IT?", out)
        self.assertIn("ingest.py plain", out)
        self.v.run("lacuna.py")
        self.assertEqual(len(self.asked()), 2)           # nothing is hidden on a guess: the tutor looks first
        r = self.v.run("ingest.py", "plain", "Sources/Contracts/Contracts outline.md")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(self.asked(), ["Sources/Torts/torts practice exam 2.md"])       # and the Dashboard is up to date
        self.assertTrue((self.v.dir / "Sources/Contracts/Contracts outline.md").exists())

    def test_filing_asks_the_tutor_too(self):
        self.put("Inbox/notes (3).md")
        self.organize("set", "Inbox/notes (3).md", "Torts")
        self.assertIn("ingest.py plain", self.organize("apply", "--yes").stdout)

    def test_a_slip_in_a_name_clears_the_others(self):
        self.put("Inbox/Contracts outline.md")
        self.put("Inbox/Torts outline.md", "# Battery\n")
        self.v.run("ingest.py")
        r = self.v.run("ingest.py", "plain", "Sources/Contracts/Contract outline.md", "Sources/Torts/Torts outline.md")
        self.assertEqual(r.returncode, 1)
        self.assertIn("PROBLEM: Sources/Contracts/Contract outline.md", r.stdout)
        self.assertEqual(self.asked(), ["Sources/Contracts/Contracts outline.md"])

    def test_look_set_apply(self):
        self.put("Inbox/Lecture 4.txt", "Consideration is a bargained-for exchange.\n")
        self.put("Inbox/deep/folder/notes.md", "# Battery\n")
        out = self.organize("look").stdout
        self.assertIn("bargained-for", out)
        self.assertIn("# Battery", out)
        r = self.organize("set", "Inbox/Lecture 4.txt", "Contracts/Books", "Inbox/deep/folder/notes.md", "Torts/Outlines")
        self.assertIn("1 to Contracts", self.organize().stdout.replace("Sources/", ""))
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(self.organize("apply").returncode, 1)
        self.assertTrue((self.v.dir / "Inbox/Lecture 4.txt").exists(), "nothing moves without --yes")
        self.organize("apply", "--yes")
        self.assertTrue((self.v.dir / "Sources/Contracts/Books/Lecture 4.md").exists())
        self.assertTrue((self.v.dir / "Sources/Torts/notes.md").exists(), "a small subject stays flat")
        self.assertFalse((self.v.dir / "Inbox/deep").exists())

    def test_bad_places_are_refused(self):
        self.put("Inbox/x.md")
        for place in ("Chemistry/Outlines", "Torts/Misc", "../../etc/Outlines", ".."):
            r = self.organize("set", "Inbox/x.md", place)
            self.assertEqual(r.returncode, 1, place)
        self.assertEqual(self.organize("set", "../x.md", "Torts/Outlines").returncode, 1)
        self.assertEqual(self.organize("set", "Inbox/x.md", "Mixed").returncode, 0)
        self.organize("add-subject", "Chemistry")
        self.assertEqual(self.organize("set", "Inbox/x.md", "Chemistry/Outlines").returncode, 0)


class Moves(LawVault):
    def test_nothing_is_lost_or_changed(self):
        self.put("Sources/General/Torts outline.md", "# T\n\nold general\n")
        self.put("Sources/Offer contracts notes.md", "# O\n")
        self.put("Sources/loose.md", "# L\n")
        self.put("Old notes/Contracts outline.md", "# C\n")
        self.put("Old notes/pic.png", "not really a picture")
        self.put("Sources/Torts/Torts outline.md", "# already here\n")
        self.put("Code project/package.json", "{}")
        self.put("Code project/Torts outline.md", "# not a note\n")
        before, places = digests(self.v.dir), tree(self.v.dir)
        plan = self.organize().stdout
        self.assertIn("already has a note with that name", plan)
        self.assertNotIn("Code project", plan)
        self.assertEqual(tree(self.v.dir), places, "a plan changes nothing")
        self.organize("apply", "--yes")
        self.assertTrue((self.v.dir / "Sources/Contracts/Offer contracts notes.md").exists())
        self.assertTrue((self.v.dir / "Sources/Contracts/Contracts outline.md").exists())
        self.assertTrue((self.v.dir / "Sources/General/Torts outline.md").exists(), "never moved onto another note")
        self.assertTrue((self.v.dir / "Old notes/pic.png").exists())
        self.assertEqual(digests(self.v.dir), before)
        self.organize("undo")
        self.assertEqual(tree(self.v.dir), places)
        self.assertEqual(digests(self.v.dir), before)
        self.assertIn("Nothing to undo", self.organize("undo").stdout)

    def test_a_note_linked_by_its_path_stays(self):
        self.put("Sources/General/Torts outline.md", "# T\n")
        self.put("Sources/General/Contracts outline.md", "# C\n\n![x](pics/a.png)\n")
        self.put("Sources/General/pics/a.png", "x")
        self.put("Sources/Torts/Outlines/Hub.md", "See [[Sources/General/Torts outline#Duty|torts]] and [[Contracts outline]].\n")
        plan = self.organize().stdout
        self.assertIn("Torts outline.md: Sources/Torts/Outlines/Hub.md links to it", plan)
        self.assertIn("Contracts outline.md: it links to a file", plan)
        self.organize("apply", "--yes")
        self.assertTrue((self.v.dir / "Sources/General/Torts outline.md").exists())

    def test_undo_leaves_what_changed_since(self):
        self.put("Sources/General/Torts outline.md", "# T\n")
        self.put("Sources/General/Contracts outline.md", "# C\n")
        self.organize("apply", "--yes")
        (self.v.dir / "Sources/Torts/Torts outline.md").rename(self.v.dir / "Sources/Torts/Mine.md")
        self.put("Sources/General/Contracts outline.md", "# a new one\n")
        r = self.organize("undo")
        self.assertIn("isn't there any more", r.stdout)
        self.assertIn("something else is at", r.stdout)
        self.assertEqual(self.v.read("Sources/General/Contracts outline.md"), "# a new one\n")
        self.assertTrue((self.v.dir / "Sources/Contracts/Contracts outline.md").exists())

    def test_a_big_subject_is_sorted_by_kind(self):
        for i in range(organize.SPLIT_AT):
            self.put(f"Sources/Torts/Torts {'outline' if i % 2 else 'practice exam'} {i}.md", f"# {i}\n")
        self.put("Sources/Torts/Books/Big book.md", "# not counted\n")
        self.assertIn("Everything is filed", self.organize().stdout)
        self.put("Inbox/Torts lecture.md", "# one more\n")
        self.assertIn("Added", self.v.run("ingest.py").stdout)
        plan = self.organize().stdout
        self.assertIn("5 to Sources/Torts/Outlines/", plan)
        self.assertIn("5 to Sources/Torts/Practice Forms/", plan)
        self.assertIn("NOT SURE about 1", plan)
        before = digests(self.v.dir)
        self.organize("set", "Sources/Torts/Torts lecture.md", "Torts/Outlines")
        self.organize("apply", "--yes")
        self.assertEqual(digests(self.v.dir), before)
        self.assertIn("Everything is filed", self.organize().stdout)
        self.assertIn("**Outlines:**", self.v.read("Weak Spots/Torts misses.md"))

    def test_leave_is_remembered(self):
        self.put("Journal.md", "# dear diary\n")
        self.put("Sources/odd.md", "# odd\n")
        self.put("Inbox/groceries.md", "# eggs\n")
        self.organize("set", "Journal.md", "leave", "Sources/odd.md", "leave", "Inbox/groceries.md", "leave")
        self.organize("apply", "--yes")
        self.assertNotIn("aren't filed", self.v.run("lacuna.py").stdout)
        self.assertNotIn("isn't filed", self.v.read("Dashboard.md"))
        self.assertIn("you said to leave it", self.organize().stdout)
        self.assertNotIn("groceries", self.v.read("Dashboard.md"))
        self.assertIn("Inbox is empty", self.v.run("ingest.py").stdout)
        self.assertTrue((self.v.dir / "Inbox/groceries.md").exists())

    @unittest.skipUnless(shutil.which("git"), "needs git")
    def test_git_vault(self):
        (self.v.dir / ".gitignore").unlink() if (self.v.dir / ".gitignore").exists() else None
        self.put("Sources/General/Torts outline.md", "# T\n")
        git = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *a], cwd=self.v.dir, capture_output=True, text=True, encoding="utf8")
        git("init", "-q"); git("add", "-A"); git("commit", "-qm", "x")
        self.organize("apply", "--yes")
        self.assertIn("R  ", git("status", "--porcelain").stdout)

    def test_folders_the_student_named_count_as_filed(self):
        cfg = json.loads(self.v.read("System/config.json"))
        cfg["layers"]["own"].append("Class notes")
        (self.v.dir / "System/config.json").write_text(json.dumps(cfg), encoding="utf8")
        self.put("Sources/Torts/Class notes/w1.md")
        self.put("Sources/Torts/Forms/f1.md")
        self.assertIn("Everything is filed", self.organize().stdout)

    @unittest.skipIf(os.name == "nt", "symlinks need rights on Windows")
    def test_the_students_own_folders_count_as_filed(self):
        base = self.v.dir / "Sources"
        for n in range(12):
            for rel in (f"Torts/My summaries/deep/s{n}.md", f"Contracts/loose{n}.md", f"General/x/g{n}.md"):
                (base / rel).parent.mkdir(parents=True, exist_ok=True)
                (base / rel).write_text(f"# note {rel}\n\ntext {rel}\n", encoding="utf8")
        out = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, 'System'); import organize; print('\\n'.join(organize.unfiled_notes()))"],
                             cwd=self.v.dir, capture_output=True, text=True).stdout.splitlines()
        self.assertEqual(sorted({x.split("/")[1] for x in out}), ["Contracts", "General"])
        self.assertEqual(len(out), 24)
        self.v.run("lacuna.py")
        self.assertIn("**My summaries:**", self.v.read("Weak Spots/Torts misses.md"))

    def test_links_out_of_the_vault_are_not_followed(self):
        outside = Vault()
        self.addCleanup(outside.close)
        (outside.dir / "Torts outline.md").write_text("# outside\n", encoding="utf8")
        os.symlink(outside.dir, self.v.dir / "Elsewhere")
        os.symlink(outside.dir / "Torts outline.md", self.v.dir / "Inbox/Torts outline.md")
        self.organize("apply", "--yes")
        self.v.run("ingest.py")
        self.assertTrue((outside.dir / "Torts outline.md").exists())


class Links(LawVault):
    def log(self, *lines):
        r = self.v.run("log.py", "Torts", *lines)
        self.assertEqual(r.returncode, 0, r.stdout)
        return r

    def test_every_note_and_topic_is_linked_and_links_follow_moves(self):
        self.put("Sources/Torts/Outlines/Negligence.md", "# Negligence\n\n## Duty of care\n\nThe duty of care runs to foreseeable plaintiffs.\n")
        self.put("Sources/Torts/Books/Big Book.md", "# Big\n\n## Chapter 1\n\nduty of care, briefly.\n")
        self.put("Sources/Torts/Outlines/Odd #1 [draft].md", "# Odd\n\n## Battery\n\nbattery is contact\n")
        self.put("Sources/stray.md", "# Stray\n")
        self.log("NEW | Torts | torts | duty-of-care | a → b | rule | knowledge", "NEW | torts | torts | res-ipsa | a → b | rule | knowledge",
                 "NEW | Torts | torts | battery | a → b | rule | knowledge")
        self.v.run("lacuna.py")
        page = self.v.read("Weak Spots/Torts.md")
        self.assertIn("In your notes: [[Sources/Torts/Outlines/Negligence#Duty of care|Negligence: Duty of care]]", page)
        self.assertIn("No note found under this name.", page)
        self.assertIn("(Sources/Torts/Outlines/Odd%20%231%20%5Bdraft%5D.md)", page)
        subject = self.v.read("Weak Spots/Torts misses.md")
        for name in ("Negligence", "Big Book", "Odd%20"):
            self.assertIn(name, subject)
        self.assertIn("3 misses", subject, "torts and Torts share one page")
        self.assertIn("[[Sources/stray|stray]]", self.v.read("Weak Spots/Not filed.md"))
        self.assertEqual(broken_links(self.v.dir), [])
        shutil.move(self.v.dir / "Sources/Torts/Outlines/Negligence.md", self.v.dir / "Sources/Torts/Outlines/Renamed.md")
        self.assertTrue(broken_links(self.v.dir))
        self.v.run("lacuna.py")
        self.assertEqual(broken_links(self.v.dir), [])

    def test_a_subject_page_does_not_hide_a_gap(self):
        self.put("Sources/Torts/Outlines/Negligence.md", "# Negligence\n\nduty\n")
        self.log("GAP | rule against perpetuities")
        self.v.run("lacuna.py")
        self.v.run("lacuna.py")
        self.assertIn("rule against perpetuities", self.v.read("Dashboard.md"))

    def test_the_students_notes_are_never_edited(self):
        p = self.put("Sources/Torts/Outlines/Negligence.md", "# Negligence\r\n\r\nduty of care")
        before = p.read_bytes()
        self.log("NEW | Torts | torts | duty-of-care | a → b | rule | knowledge")
        self.v.run("lacuna.py")
        self.assertEqual(p.read_bytes(), before)

    def test_twin_codes(self):
        self.put("Sources/Torts/Outlines/N.md", "# N\n\nintentional infliction of emotional distress (IIED)\n")
        self.log("NEW | Torts | torts | iied-elements | a → b | rule | knowledge")
        r = self.log("NEW | Torts | torts | elements-iied | a → b | rule | knowledge")
        self.assertIn("looks like the topic already logged as iied-elements", r.stdout)
        self.assertIn("one topic under two codes", self.v.run("tidy.py", "check").stdout)

    def test_right_again_minutes_after_a_miss_is_not_a_cold_retest(self):
        self.log("NEW | Torts | torts | battery | a → b | rule | knowledge", "CORRECT | battery | right after teaching")
        page = self.v.read("Weak Spots/Torts.md")
        self.assertIn("**Open**", page)
        self.assertIn("next cold retest Dec 14, 2026", page)         # the day after TODAY


class Tidy(LawVault):
    def test_exact_copies_and_empty_folders(self):
        self.put("Sources/Torts/Outlines/A.md", "# same\n")
        self.put("Sources/Torts/Outlines/B.md", "# same\n")
        (self.v.dir / "Sources/General").mkdir(parents=True)
        out = self.v.run("tidy.py").stdout
        self.assertIn("Exact copies: Sources/Torts/Outlines/A.md and Sources/Torts/Outlines/B.md", out)
        self.assertFalse((self.v.dir / "Sources/General").exists())
        self.assertTrue((self.v.dir / "Sources/Torts/Outlines/B.md").exists())


if __name__ == "__main__":
    unittest.main()
