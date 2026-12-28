"""Tests for saving (System/record.py): one line for every graded answer, one name per topic, corrections and practice exams."""
import csv
import json
import os
import re
import subprocess
import sys
import unicodedata
import unittest
from pathlib import Path

from test_engine import REPO, TODAY, Vault

DONE = dict(question="A cue: first step?", answer="B, because of the cue", why="Right reason", note="none", graded_by="a test")


class RecordCase(unittest.TestCase):
    def setUp(self):
        self.v = Vault(demo=True)
        self.v.run("lacuna.py", "setup", "--defaults")

    def tearDown(self):
        self.v.close()

    def save(self, entry, today=TODAY):
        env = dict(os.environ, LACUNA_TODAY=today)
        r = subprocess.run([sys.executable, "System/record.py"], cwd=self.v.dir, env=env, input=json.dumps(entry), capture_output=True,
                           text=True, encoding="utf8")
        self.assertEqual(r.stderr, "")
        return json.loads(r.stdout)

    def answer(self, topic, result, today=TODAY, **more):
        return self.save({"action": "answer", "subject": "im", "topic": topic, "result": result, "sure": "sure", **more}, today)

    def log(self, subject="im", day=TODAY):
        return self.v.read(f"Sessions/{day} {subject}.md")

    def status(self, code):
        """What the engine works out for a topic: (status, cold in a row, misses), or None."""
        out = subprocess.run([sys.executable, "-c", (
            "import sys, json; sys.path.insert(0, 'System'); import lacuna\n"
            "R = lacuna.read(lacuna.load_cfg())\n"
            "print(json.dumps({c['slug']: [c['status'], c['streak'], len(c['rows'])] for c in lacuna.concepts(lacuna.load_cfg(), R.misses, R.results, R.seen)}))")],
            cwd=self.v.dir, env=dict(os.environ, LACUNA_TODAY=TODAY), capture_output=True, text=True, encoding="utf8", check=True).stdout
        got = json.loads(out).get(code)
        return tuple(got) if got else None


NEW = dict(system="cardio", picked="tilt table → stop the trigger", rule="Faints turning the head: carotid sinus", reason="knowledge")


class LoggedFileTest(RecordCase):
    """A practice exam's file, once it's logged, isn't asked about again, whether it's filed before or after."""
    FORM = "Practice form 1 results.txt"

    def exam(self, **more):
        return self.save(dict(action="exam", subject="Internal Medicine", exam="Form 1", date=TODAY, kind="form", score=85, timed=True, looked_up=False, **more))

    def drop(self, text="17 of 20 right. Missed: Q4\n"):
        (self.v.dir / "Inbox" / self.FORM).write_text(text, encoding="utf8")

    def file_it(self):
        self.v.run("organize.py", "set", f"Inbox/{self.FORM}", "Cardiovascular")
        out = self.v.run("organize.py", "apply", "--yes").stdout
        self.assertIn("Moved 1 file", out)

    def asked(self):
        self.v.run("lacuna.py")
        return [x for x in self.v.read("Dashboard.md").splitlines() if "not logged yet" in x]

    def test_logged_and_then_filed(self):
        self.drop()
        got = self.exam(file=f"Inbox/{self.FORM}")
        self.assertTrue(got["saved"])
        self.assertNotIn("check", got)
        self.file_it()
        self.assertEqual(self.asked(), [])
        self.assertFalse((self.v.dir / "System/review-queue.md").exists())
        self.v.run("organize.py", "undo")                # back in Inbox, then filed again
        self.file_it()
        self.assertEqual(self.asked(), [])

    def test_filed_and_then_logged(self):
        self.drop()
        self.file_it()
        self.assertEqual(len(self.asked()), 1)
        note = next(self.v.dir.glob("Sources/**/Practice form 1 results.md")).relative_to(self.v.dir).as_posix()
        queue = self.v.dir / "System/review-queue.md"
        queue.write_text(queue.read_text(encoding="utf8") + "- Sources/Cardiovascular/other form 2.md\n", encoding="utf8")
        self.assertTrue(self.exam(file=note)["saved"])
        self.assertEqual([x for x in queue.read_text(encoding="utf8").splitlines() if x.startswith("- ")], ["- Sources/Cardiovascular/other form 2.md"])

    def queue(self, text=None):
        p = self.v.dir / "System/review-queue.md"
        if text is not None:
            p.write_text(text, encoding="utf8")
        return p.read_text(encoding="utf8").splitlines()

    def note(self):
        return next(self.v.dir.glob("Sources/**/Practice form 1 results.md"))

    def test_filed_logged_undone_and_filed_again(self):
        self.drop()
        self.file_it()
        self.exam(file=self.note().relative_to(self.v.dir).as_posix())
        self.v.run("organize.py", "undo")
        self.file_it()
        self.assertEqual(self.asked(), [])

    def test_a_queue_with_no_last_line_break(self):
        self.queue("- Sources/Cardiovascular/form 2.md")
        self.drop()
        self.exam(file=f"Inbox/{self.FORM}")
        self.assertEqual(self.queue()[0], "- Sources/Cardiovascular/form 2.md")
        self.queue("- Sources/Cardiovascular/form 2.md")
        self.file_it()
        self.assertEqual(self.queue()[0], "- Sources/Cardiovascular/form 2.md")

    def test_a_note_moved_by_hand_before_it_is_logged(self):
        self.drop()
        self.file_it()
        to = self.v.dir / "Sources/Respiratory" / self.note().name
        to.parent.mkdir()
        self.note().rename(to)
        self.assertEqual(len(self.asked()), 1)           # moving it doesn't make it logged
        self.assertNotIn("check", self.exam(file=to.relative_to(self.v.dir).as_posix()))
        self.assertEqual(self.asked(), [])

    def filed(self, *files):
        """Files put in Inbox and filed together: [(name, subject, text)]. The queue's lines afterwards."""
        places = []
        for name, sub, text in files:
            p = self.v.dir / "Inbox" / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf8")
            places += [f"Inbox/{name}", sub]
        self.v.run("organize.py", "set", *places)
        self.v.run("organize.py", "apply", "--yes")
        return self.lines()

    def lines(self):
        return [x[2:] for x in self.queue() if x.startswith("- ")]

    def plain(self, *notes):
        return self.v.run("ingest.py", "plain", *notes)

    def test_a_path_that_is_gone_clears_nothing(self):
        """The name it had in Inbox could be any of several notes by now."""
        self.filed((self.FORM, "Cardiovascular", "first\n"))
        before = self.filed((self.FORM, "Cardiovascular", "second\n"))
        self.assertEqual(len(before), 2)
        for name in (f"Inbox/{self.FORM}", self.FORM):
            self.assertIn("check", self.exam(file=name))
            self.assertEqual(self.lines(), before)

    def test_another_file_with_the_same_name_is_asked_about(self):
        self.drop()
        self.exam(file=f"Inbox/{self.FORM}")
        self.drop("12 of 20 right. Missed: Q9\n")
        self.file_it()
        self.assertEqual(len(self.asked()), 1)

    def test_two_files_with_one_name_are_told_apart(self):
        files = ("a/results.txt", "Cardiovascular", "Missed: Q4\n"), ("b/results.txt", "Cardiovascular", "An outline\n")
        second = next(x for x in self.filed(*files) if x.endswith("results 2.md"))
        self.assertIn("An outline", self.v.read(second))
        self.assertEqual(self.plain(second).returncode, 0)
        self.v.run("organize.py", "undo")
        left = self.filed(*files)
        self.assertEqual(len(left), 1)
        self.assertIn("Missed: Q4", self.v.read(left[0]))

    def test_settling_twice_leaves_a_moved_namesake(self):
        both = self.filed(("a/week 1.md", "Cardiovascular", "Missed: Q4\n"), ("b/week 1.md", "Respiratory", "An outline\n"))
        a, b = (next(x for x in both if s in x) for s in ("Cardiovascular", "Respiratory"))
        self.plain(b)
        to = self.v.dir / "Sources/Renal/week 1.md"
        to.parent.mkdir(exist_ok=True)
        (self.v.dir / a).rename(to)
        self.assertEqual(self.plain(b).returncode, 0)
        self.assertEqual(self.lines(), [a])

    def test_a_note_renamed_by_hand(self):
        for name in ("form 1 (3).md", "form 2 (3).txt"):
            line = self.filed((name, "Cardiovascular", f"17 of 20: {name}\n"))[0]
            to = (self.v.dir / line).with_name(name[:6] + ".md")
            (self.v.dir / line).rename(to)
            self.assertNotIn("check", self.exam(file=to.relative_to(self.v.dir).as_posix()))
            self.assertEqual(self.lines(), [])

    def test_a_note_moved_and_changed_by_hand_is_not_called_settled(self):
        line = self.filed(("form 1.md", "Cardiovascular", "17 of 20\n"))[0]
        to = (self.v.dir / line).with_name("mine.md")
        (self.v.dir / line).rename(to)
        to.write_text("17 of 20, and my notes\n", encoding="utf8")
        for _ in range(2):
            r = self.plain(to.relative_to(self.v.dir).as_posix())
            self.assertEqual(r.returncode, 1)
            self.assertIn(line, r.stdout)                # it names the line that may be this one
        self.assertEqual(self.lines(), [line])

    def test_a_name_still_on_the_queue_is_not_used_again(self):
        """The first was moved by hand before it was logged, so its name was free on the disk."""
        for name in ("results.txt", "scores.md"):
            first = self.filed((name, "Cardiovascular", f"Missed: Q4 {name}\n"))[0]
            to = self.v.dir / "Sources/Exams" / Path(first).name
            to.parent.mkdir(exist_ok=True)
            (self.v.dir / first).rename(to)
            both = self.filed((name, "Cardiovascular", f"An outline {name}\n"))
            self.assertEqual(len(set(both)), 2)
            self.assertEqual(self.plain(next(x for x in both if x != first)).returncode, 0)
            self.assertEqual(self.lines(), [first])
            got = self.exam(file=to.relative_to(self.v.dir).as_posix())
            if name.endswith(".md"):
                self.assertNotIn("check", got)
                self.assertEqual(self.lines(), [])
            else:                                        # two originals with one name: it says which line to look at, and never guesses
                self.assertIn(first, got["check"])
                self.assertEqual(self.lines(), [first])
                self.queue("")

    def test_an_accented_name_written_two_ways_is_one_name(self):
        nfd, nfc = (unicodedata.normalize(f, "résumé.md") for f in ("NFD", "NFC"))
        first = self.filed((nfd, "Cardiovascular", "Missed: Q4\n"))[0]
        to = self.v.dir / "Sources/Exams/mine.md"
        to.parent.mkdir(exist_ok=True)
        (self.v.dir / first).rename(to)
        second = next(x for x in self.filed((nfc, "Cardiovascular", "An outline\n")) if x != first)
        self.assertEqual(self.plain(second).returncode, 0)
        self.assertEqual(self.lines(), [first])

    def test_one_path_listed_twice_is_not_cleared(self):
        """An older version could list a second file under the first one's name."""
        line = self.filed(("form 1.md", "Cardiovascular", "17 of 20\n"))[0]
        q = self.v.dir / "System/review-queue.md"
        q.write_text(q.read_text(encoding="utf8") + f"- {line}\n", encoding="utf8")
        r = self.plain(line)
        self.assertEqual(r.returncode, 1)
        self.assertIn("twice", r.stdout)
        self.assertEqual(self.lines(), [line, line])

    def test_a_converted_note_put_back_in_inbox(self):
        line = self.filed((self.FORM, "Cardiovascular", "17 of 20\n"))[0]
        (self.v.dir / line).rename(self.v.dir / "Inbox/r.md")
        self.assertNotIn("check", self.exam(file="Inbox/r.md"))
        self.v.run("organize.py", "set", "Inbox/r.md", "Cardiovascular")
        self.v.run("organize.py", "apply", "--yes")
        self.assertEqual(self.lines(), [])

    def test_a_note_on_the_queue_that_is_gone_can_be_settled(self):
        line = self.filed(("form 1.md", "Cardiovascular", "17 of 20\n"))[0]
        (self.v.dir / line).unlink()
        self.assertEqual(self.plain(line).returncode, 0)
        self.assertEqual(self.lines(), [])

    def test_accents_typed_the_other_way(self):
        line = self.filed((unicodedata.normalize("NFD", "examén.md"), "Cardiovascular", "17 of 20\n"))[0]
        self.assertEqual(self.plain(unicodedata.normalize("NFC", line)).returncode, 0)
        self.assertEqual(self.lines(), [])

    def test_a_name_too_long_or_unreadable_stops_nothing(self):
        line = self.filed(("form 1.md", "Cardiovascular", "17 of 20\n"))[0]
        r = self.plain("Sources/" + "x" * 300 + ".md", line)
        self.assertEqual(r.returncode, 1)
        self.assertNotIn("Traceback", r.stderr)
        self.assertEqual(self.asked(), [])
        self.queue("- Sources/Cardiovascular/form 2.md\n")
        for name in ("Inbox/" + "y" * 300, "Inbox/a\0b", "Inbox/bad\udce9.txt", ["a"], {"x": 1}):
            got = self.exam(file=name)
            self.assertTrue(got["saved"])
            self.assertIn("check", got)
        self.assertEqual(self.lines(), ["Sources/Cardiovascular/form 2.md"])

    def test_a_damaged_list_of_settled_files_stops_nothing(self):
        kept = self.v.dir / "System/.settled.json"
        for bad in ("", "[1]", '{"done": 3, "from": []}', '{"done": [[1]], "from": {"a": [2]}}'):
            kept.write_text(bad, encoding="utf8")
            line = self.filed(("form 1.md", "Cardiovascular", "17 of 20\n"))[0]
            self.assertEqual(self.plain(line).returncode, 0, bad)
            self.assertEqual(self.lines(), [])
            (self.v.dir / line).unlink()
        kept.unlink()
        kept.mkdir()
        line = self.filed(("form 3.md", "Cardiovascular", "17 of 20\n"))[0]
        self.assertEqual(self.plain(line).returncode, 0)
        self.assertEqual(self.lines(), [])

    def test_an_update_never_replaces_the_list(self):
        sys.path.insert(0, str(REPO / "System"))
        import migrate, update
        self.assertIn("System/.settled.json", update.STUDENT_FILES)
        self.assertIn("System/.settled.json", migrate.STUDENT_FILES)

    def test_a_file_that_is_not_there_does_not_stop_the_save(self):
        for name in ("Inbox/nothing.txt", "../../outside.txt", "/etc/hosts"):
            got = self.exam(file=name)
            self.assertTrue(got["saved"])
            self.assertIn("check", got)
        self.assertFalse((self.v.dir / "System/review-queue.md").exists())

    def test_a_refused_exam_marks_nothing(self):
        self.drop()
        self.assertFalse(self.exam(file=f"Inbox/{self.FORM}", misses=[dict(q=1, topic="x")])["saved"])
        self.file_it()
        self.assertEqual(len(self.asked()), 1)


class FirstAnswerTest(unittest.TestCase):
    def test_a_guess_as_the_very_first_answer(self):
        v = Vault()                                      # no notes and no misses yet
        self.addCleanup(v.close)
        v.run("lacuna.py", "setup", "--defaults")
        r = subprocess.run([sys.executable, "System/record.py"], cwd=v.dir, env=dict(os.environ, LACUNA_TODAY=TODAY), capture_output=True, text=True, encoding="utf8",
                           input=json.dumps(dict(subject="im", topic="dka-fluids", system="endocrine", rule="Saline first", result="GUESSED", **DONE)))
        got = json.loads(r.stdout)
        self.assertTrue(got["saved"])
        self.assertNotIn("dashboard", got)
        self.assertIn("DKA fluids", v.read("Weak Spots/Endocrine.md"))


class ScoreOnlyTest(unittest.TestCase):
    def test_a_score_with_no_misses_shows(self):
        """The Dashboard used to say "No data yet" when the only thing logged was a practice exam score."""
        v = Vault()
        self.addCleanup(v.close)
        v.run("lacuna.py", "setup", "--defaults")
        self.assertIn("No data yet", v.read("Dashboard.md"))
        r = subprocess.run([sys.executable, "System/record.py"], cwd=v.dir, env=dict(os.environ, LACUNA_TODAY=TODAY), capture_output=True, text=True, encoding="utf8",
                           input=json.dumps(dict(action="exam", subject="psych", exam="Form 3", date=TODAY, kind="form", score=88, timed=True, looked_up=False)))
        self.assertTrue(json.loads(r.stdout)["saved"], r.stdout + r.stderr)
        page = v.read("Dashboard.md")
        self.assertNotIn("No data yet", page)
        self.assertIn("| Form 3 | form | 88 |", page)
        self.assertIn("No misses logged yet.", page)


class AnswerTest(RecordCase):
    def test_a_right_answer_on_a_topic_never_missed_is_kept(self):
        r = self.answer("dka-fluids", "CORRECT", system="endocrine", rule="DKA: saline before insulin", **DONE)
        self.assertTrue(r["saved"], r)
        self.assertIn("- SEEN | im | endocrine | dka-fluids | CORRECT | DKA: saline before insulin | sure", self.log())
        self.assertIn("## Right so far", self.v.read("Dashboard.md"))
        self.assertIn("DKA fluids", self.v.read("Dashboard.md"))
        self.assertIn("dka-fluids", self.v.read("System/brief.md"))
        self.assertEqual(self.status("dka-fluids"), ("No miss yet", 1, 0))
        self.assertNotIn("PROBLEM", self.v.run("lacuna.py").stdout)
        r = self.answer("dka-fluids", "CORRECT", today="2026-12-14")      # its system and rule are known now
        self.assertTrue(r["saved"], r)
        self.assertIn("SEEN | im | endocrine | dka-fluids", self.log(day="2026-12-14"))

    def test_a_guess_or_hint_on_a_new_topic_counts_as_a_gap(self):
        self.answer("dka-fluids", "GUESSED", system="endocrine", rule="DKA: saline before insulin")
        self.assertEqual(self.status("dka-fluids"), ("Open", 0, 0))
        self.assertIn("[dka-fluids] DKA: saline before insulin", self.v.read("System/brief.md"))
        self.assertIn("not missed", self.v.read("Weak Spots/Endocrine.md"))
        self.assertNotIn("DKA fluids", self.v.read("Dashboard.md").split("## Right so far")[1].split("##")[0] if "## Right so far" in self.v.read("Dashboard.md") else "")

    def test_a_first_miss_needs_the_reason_and_then_counts(self):
        r = self.answer("carotid-sinus", "WRONG", system="cardio", rule="x")
        self.assertFalse(r["saved"])
        self.assertIn("picked, reason", r["problems"][0])
        r = self.answer("carotid-sinus", "WRONG", **NEW, **DONE)
        self.assertTrue(r["saved"], r)
        self.assertEqual(self.status("carotid-sinus"), ("Open", 0, 1))
        self.assertIn("- NEW | im | cardio | carotid-sinus |", self.log())

    def test_right_then_missed(self):
        self.answer("dka-fluids", "CORRECT", system="endocrine", rule="DKA: saline before insulin", today="2026-12-10")
        r = self.answer("dka-fluids", "WRONG", picked="insulin → saline", reason="wrong-branch")
        self.assertTrue(r["saved"], r)
        self.assertEqual(self.status("dka-fluids"), ("Open", 0, 1))

    def test_a_follow_up_is_kept_and_not_scored(self):
        before = self.status("hcm-preload")
        for result in ("WRONG", "HINT", "CORRECT"):
            self.assertTrue(self.answer("hcm-preload", result, follow_up=True, **dict(DONE, answer=result))["saved"])
        self.assertEqual(self.status("hcm-preload"), before)
        self.assertEqual(self.log().count("- FOLLOW-UP | hcm-preload"), 3)
        self.assertIn("3 follow-up", self.v.read("Dashboard.md"))

    def test_a_follow_up_must_be_a_clear_yes_or_no(self):
        r = self.answer("hcm-preload", "WRONG", follow_up="second question", picked="a → b", **DONE)
        self.assertFalse(r["saved"])
        self.assertIn("follow_up", r["problems"][0])
        self.assertFalse((self.v.dir / f"Sessions/{TODAY} im.md").exists())
        for i, (said, line) in enumerate((("yes", "- FOLLOW-UP"), ("no", "- WRONG"), (None, "- WRONG"), ("", "- WRONG"))):
            self.assertTrue(self.answer("hcm-preload", "WRONG", follow_up=said, picked="a → b", **dict(DONE, answer=f"said {i}"))["saved"])
            self.assertTrue([x for x in self.log().splitlines() if x.startswith("- ")][-1].startswith(line), said)
        self.assertFalse(self.answer("chest pain", "GAP", follow_up="maybe")["saved"])
        self.assertIn("follow_up", self.save(dict(action="fix", topic="hcm-preload", result="CORRECT", follow_up="maybe"))["problems"][0])

    def test_the_fuller_record(self):
        said = "B | \"mg/dL\" isn't it…\n- WRONG | hcm-preload | not a line\nthen 日本 ≤ 5\x00 \ud83d"
        r = self.answer("hcm-preload", "WRONG", picked="A → B", question="New murmur " * 60, answer=said, why="No reason", note="Sources/nope.md:3", graded_by="an AI")
        self.assertTrue(r["saved"], r)
        self.assertIn("isn't a passage", r["check"])
        lines = self.log().splitlines()
        at = next(i for i, x in enumerate(lines) if x.startswith("- WRONG"))
        self.assertEqual([x.split(":")[0].strip() for x in lines[at + 1:at + 6]], ["Q", "Said", "Why", "Note", "Graded by"])
        self.assertIn("- WRONG | hcm-preload | not a line then 日本 ≤ 5", lines[at + 2])
        self.assertLess(len(lines[at + 1]), 420)
        self.assertNotIn("PROBLEM", self.v.run("lacuna.py").stdout)

    def test_says_what_is_missing(self):
        r = self.save({"subject": "im", "topic": "hcm-preload", "result": "CORRECT"})
        self.assertTrue(r["saved"])
        self.assertEqual(r["missing"], ["sure", "question", "answer", "why", "note", "graded_by"])
        self.assertNotIn("missing", self.answer("hcm-preload", "CORRECT", **DONE))

    def test_the_same_answer_twice_counts_once(self):
        first = self.answer("carotid-sinus", "WRONG", **NEW, **DONE)
        size = len(self.log())
        again = self.answer("carotid-sinus", "WRONG", **NEW, **DONE)
        self.assertEqual((again["already"], again["id"]), (True, first["id"]))
        self.assertEqual(len(self.log()), size)
        other = self.answer("carotid-sinus", "CORRECT", **DONE)
        self.assertFalse(other["saved"])
        self.assertIn("fix", other["problems"][0])

    def test_bad_entries_save_nothing(self):
        for entry in ({}, 5, "x", {"action": "nope"}, {"result": "MAYBE", "topic": "a", "subject": "im"}, {"result": "CORRECT", "topic": "", "subject": "im"},
                      {"result": "WRONG", "topic": "zz", "subject": "im", **dict(NEW, reason="tired")}, {"result": "CORRECT", "topic": "心", "subject": "im", "system": "gi", "rule": "x"},
                      {"result": "CORRECT", "topic": "hcm-preload", "subject": "im", "sure": "maybe"}, {"action": "exam"}, {"action": "topic"}, {"action": "fix"}, {"action": "habit"}):
            r = self.save([entry])[0]
            self.assertFalse(r["saved"], entry)
            self.assertTrue(r["problems"][0])
        self.assertFalse((self.v.dir / f"Sessions/{TODAY} im.md").exists())
        self.assertIn("can't read that", self.v.run("record.py", stdin="{not json").stdout)

    def test_several_at_once(self):
        r = self.save([dict(subject="im", topic="hcm-preload", result="CORRECT", sure="sure"), dict(subject="im", topic="nope", result="CORRECT"),
                       dict(result="GAP", subject="im", topic="MI | myocardial infarction")])
        self.assertEqual([x["saved"] for x in r], [True, False, True])
        self.assertIn("- GAP | MI | myocardial infarction", self.log())

    def test_one_log_per_subject_a_day(self):
        self.v.run("lacuna.py", "setup", "--defaults")
        cfg = json.loads(self.v.read("System/config.json"))
        cfg["subjects"] = ["Internal Medicine", "Psychiatry"]
        (self.v.dir / "System/config.json").write_text(json.dumps(cfg), encoding="utf8")
        self.answer("hcm-preload", "CORRECT")
        r = self.answer("siadh-workup", "CORRECT", subject="Internal Medicine")
        self.assertTrue(r["id"].startswith(f"{TODAY} im:"), r)
        self.assertEqual(len(list((self.v.dir / "Sessions").glob(f"{TODAY}*"))), 1)

    def test_a_very_long_subject(self):
        a, b = self.answer("hcm-preload", "CORRECT", subject="Renal " * 60 + "a"), self.answer("hcm-preload", "CORRECT", subject="Renal " * 60 + "b")
        self.assertTrue(a["saved"] and b["saved"])
        self.assertEqual(len(list((self.v.dir / "Sessions").glob(f"{TODAY}*"))), 2)

    def test_habit(self):
        self.answer("hcm-preload", "CORRECT")
        self.assertTrue(self.save({"action": "habit", "text": "Read the last line first"})["saved"])
        self.assertIn("Habit to change next time: Read the last line first", self.log())
        self.assertNotIn("PROBLEM", self.v.run("lacuna.py").stdout)

    def test_the_note_the_tutor_used_is_linked(self):
        note = next(p for p in (self.v.dir / "Sources").rglob("*.md") if "SIADH" in p.read_text(encoding="utf8"))
        full = note.as_posix()                               # an AI may send the full path: only the part inside the vault is kept
        r = self.answer("siadh-workup", "WRONG", picked="a → b", **dict(DONE, note=f"{full}:5"))
        self.assertNotIn("check", r)
        self.assertNotIn(self.v.dir.as_posix(), self.log())
        weak = "".join(p.read_text(encoding="utf8") for p in (self.v.dir / "Weak Spots").glob("*.md")).split("code `siadh-workup`")[1][:300]
        self.assertIn(f"In your notes: [[{note.relative_to(self.v.dir).as_posix()[:-3]}", weak)

    def test_an_answer_in_a_file(self):
        f = self.v.dir / "System/.answer.json"
        f.write_text(json.dumps(dict(subject="im", topic="hcm-preload", result="CORRECT")), encoding="utf8")
        self.assertEqual(self.v.run("record.py", "System/.answer.json").returncode, 0)
        self.assertFalse(f.exists())


class TopicTest(RecordCase):
    def test_a_new_topic_is_compared_and_asked_about_again(self):
        r = self.answer("low-sodium-siadh-tests", "WRONG", **dict(NEW, system="renal-repro", rule="Low sodium, normal volume: check urine osmolality"))
        near = [x["topic"] for x in r["same_or_different"]["closest"]]
        self.assertIn("siadh-workup", near)
        self.assertLessEqual(len(near), 8)
        self.assertIn("1 new topic not compared", self.v.read("Dashboard.md"))
        r = self.answer("hcm-preload", "CORRECT")
        self.assertEqual(r["still_to_settle"][0]["new"], "low-sodium-siadh-tests")
        logs = self.log()
        self.assertTrue(self.save({"action": "topic", "new": "low-sodium-siadh-tests", "same_as": "siadh-workup"})["saved"])
        self.assertEqual(self.log(), logs, "the logs aren't rewritten")
        self.assertIsNone(self.status("low-sodium-siadh-tests"))
        self.assertEqual(self.status("siadh-workup")[2], 2 + self.misses("siadh-workup"))
        self.assertNotIn("not compared", self.v.read("Dashboard.md"))
        self.assertNotIn("still_to_settle", self.answer("hcm-preload", "CORRECT"))
        r = self.answer("low-sodium-siadh-tests", "CORRECT")             # the old name still works
        self.assertEqual(r["topic"], "siadh-workup")
        self.save({"action": "topic", "new": "low-sodium-siadh-tests", "same_as": None})
        self.assertEqual(self.status("low-sodium-siadh-tests")[2], 1)    # undone
        self.assertNotIn("PROBLEM", self.v.run("lacuna.py").stdout)

    def misses(self, code):
        with open(self.v.dir / "System/misses.csv", encoding="utf8") as f:
            return sum(r["concept"] == code for r in csv.DictReader(f)) - 1

    def test_different(self):
        self.answer("carotid-sinus", "WRONG", **NEW)
        self.assertTrue(self.save({"action": "topic", "new": "carotid-sinus", "same_as": None})["saved"])
        self.assertEqual(self.save({"action": "topics"})["still_to_settle"], [])
        self.assertEqual(self.status("carotid-sinus")[2], 1)

    def test_joins_cannot_loop(self):
        self.assertTrue(self.save({"action": "topic", "new": "hcm-preload", "same_as": "siadh-workup"})["saved"])
        self.assertFalse(self.save({"action": "topic", "new": "siadh-workup", "same_as": "hcm-preload"})["saved"])
        self.assertFalse(self.save({"action": "topic", "new": "siadh-workup", "same_as": "siadh-workup"})["saved"])
        self.assertFalse(self.save({"action": "topic", "new": "siadh-workup", "same_as": "nope"})["saved"])
        with open(self.v.dir / "Sessions/_topics.md", "a", encoding="utf8") as f:
            f.write("- SAME | siadh-workup | hcm-preload\n")
        self.assertEqual(self.v.run("lacuna.py").returncode, 0)

    def test_the_first_topic_has_nothing_to_compare_with(self):
        v, self.v = self.v, Vault()
        v.close()
        self.v.run("lacuna.py", "setup", "--defaults")
        self.assertNotIn("same_or_different", self.answer("carotid-sinus", "WRONG", **NEW))


class FixTest(RecordCase):
    def test_a_wrong_grade_is_corrected_and_the_line_stays(self):
        self.answer("hcm-preload", "CORRECT")
        self.assertEqual(self.status("hcm-preload")[1], 1)
        before = self.log()
        r = self.save({"action": "fix", "topic": "hcm-preload", "result": "WRONG", "picked": "A → B", "why": "Misheard"})
        self.assertTrue(r["saved"], r)
        self.assertTrue(self.log().startswith(before))
        self.assertEqual(self.status("hcm-preload")[1], 0)
        self.save({"action": "fix", "topic": "hcm-preload", "result": "CORRECT"})      # and back again
        self.assertEqual(self.status("hcm-preload")[1], 1)
        self.assertNotIn("PROBLEM", self.v.run("lacuna.py").stdout)

    def test_a_first_miss_that_was_right(self):
        self.answer("carotid-sinus", "WRONG", **NEW)
        self.save({"action": "fix", "topic": "carotid-sinus", "result": "CORRECT"})
        self.assertEqual(self.status("carotid-sinus"), ("No miss yet", 1, 0))
        self.save({"action": "fix", "topic": "carotid-sinus", "result": "WRONG", "picked": "a → b", "reason": "misread"})
        self.assertEqual(self.status("carotid-sinus"), ("Open", 0, 1))

    def test_correcting_the_first_miss_when_a_later_one_was_wrong_too(self):
        first = self.answer("carotid-sinus", "WRONG", **NEW)
        self.answer("carotid-sinus", "WRONG", today="2026-12-14", picked="admit → reassure")
        self.save({"action": "fix", "topic": "carotid-sinus", "result": "CORRECT", "id": first["id"]}, today="2026-12-14")
        self.assertEqual(self.status("carotid-sinus")[2], 1)            # the second one is now its first miss
        self.assertIn("admit → reassure", self.v.read("Weak Spots/Cardiovascular.md"))
        self.assertNotIn("PROBLEM", self.v.run("lacuna.py").stdout)

    def test_taking_an_answer_back(self):
        first = self.answer("carotid-sinus", "WRONG", **NEW)
        self.answer("carotid-sinus", "HINT", today="2026-12-14")
        r = self.save({"action": "fix", "topic": "carotid-sinus", "result": "VOID", "id": first["id"]}, today="2026-12-14")
        self.assertFalse(r["saved"])
        self.assertTrue(self.save({"action": "fix", "topic": "carotid-sinus", "result": "VOID"}, today="2026-12-14")["saved"])
        self.assertTrue(self.save({"action": "fix", "topic": "carotid-sinus", "result": "VOID", "id": first["id"]}, today="2026-12-14")["saved"])
        self.assertIsNone(self.status("carotid-sinus"))
        self.assertNotIn("PROBLEM", self.v.run("lacuna.py").stdout)

    def test_settings_that_make_no_sense_stop_with_a_reason(self):
        for text in ("[]", "{}", '"x"', '{"systems": ["cardio"]}', '{"systems": {"cardio": "Heart"}}'):
            (self.v.dir / "System/config.json").write_text(text, encoding="utf8")
            r = self.answer("hcm-preload", "CORRECT", **DONE)
            self.assertFalse(r["saved"])
            self.assertIn("config.json", r["problems"][0])
            self.assertIn("PROBLEM: System/config.json", self.v.run("lacuna.py").stdout)
            self.assertEqual(self.v.run("find.py", "syncope").stderr, "")

    def test_taking_back_the_answer_that_started_a_joined_topic(self):
        first = self.answer("carotid-sinus", "WRONG", **NEW)
        self.answer("carotid-sinus", "HINT", today="2026-12-14")
        self.save({"action": "topic", "new": "carotid-sinus", "same_as": "hcm-preload"})
        r = self.save({"action": "fix", "topic": "carotid-sinus", "result": "VOID", "id": first["id"]}, today="2026-12-14")
        self.assertFalse(r["saved"])                     # the second answer would be left with no topic if the join is undone
        self.assertTrue(self.save({"action": "fix", "topic": "carotid-sinus", "result": "CORRECT", "id": first["id"]}, today="2026-12-14")["saved"])
        self.save({"action": "topic", "new": "carotid-sinus", "same_as": None})
        self.assertNotIn("PROBLEM", self.v.run("lacuna.py").stdout)

    def test_a_correction_that_points_nowhere_is_a_problem(self):
        self.answer("hcm-preload", "CORRECT")
        p = self.v.dir / f"Sessions/{TODAY} im.md"
        p.write_text(p.read_text(encoding="utf8") + "- FIX | 2 | WRONG | hcm-preload\n- FIX | x\n", encoding="utf8")
        out = self.v.run("lacuna.py").stdout
        self.assertIn("nothing was corrected", out)
        self.assertEqual(out.count("PROBLEM"), 2)

    def test_after_a_join(self):
        self.answer("carotid-sinus", "WRONG", **NEW)
        self.save({"action": "topic", "new": "carotid-sinus", "same_as": "hcm-preload"})
        r = self.save({"action": "fix", "topic": "carotid-sinus", "result": "CORRECT"})
        self.assertTrue(r["saved"], r)
        self.assertNotIn("PROBLEM", self.v.run("lacuna.py").stdout)
        self.assertEqual(self.status("hcm-preload")[1], 1)


EXAM = dict(action="exam", subject="psych", exam="Psych form 3", date="2026-12-12", kind="form", score=72, timed=True, looked_up=False, habit="Slow down",
            misses=[dict(q=4, system="behavioral", topic="lithium-toxicity", picked="a → b", rule="Tremor on lithium: check the level", reason="wrong-branch"),
                    dict(q=9, system="Cardiovascular", topic="hcm-preload", picked="c → d", rule="Preload down, murmur up", reason="misread", reason_by="student")],
            right=["siadh-workup", "hcm-preload", "never-seen"])


class ExamTest(RecordCase):
    def rows(self, name="misses"):
        with open(self.v.dir / f"System/{name}.csv", newline="", encoding="utf-8-sig") as f:
            return list(csv.DictReader(f))

    def test_a_whole_exam(self):
        n = len(self.rows())
        r = self.save(EXAM)
        self.assertEqual((r["saved"], r["misses"], r["score"], r["right"]), (True, 2, True, 1), r)
        a, b = self.rows()[n:]
        self.assertEqual((a["id"], a["weight"], a["error_by"], a["q"]), ("psych-form-3-q4", "1.0", "ai-draft", "4"))
        self.assertEqual((b["system"], b["error_by"]), ("cardio", "student"))
        self.assertEqual(self.rows("exams")[-1]["conditions"], "timed, nothing looked up")
        log = self.v.read("Sessions/2026-12-12 psych form.md")
        self.assertEqual(log.count("FORM-OK"), 1)
        self.assertIn("Habit to change next time: Slow down", log)
        self.assertIn("hcm-preload, never-seen", r["note"])
        self.assertEqual([x["new"] for x in r["same_or_different"]], ["lithium-toxicity"])
        self.assertNotIn("PROBLEM", self.v.run("lacuna.py").stdout)
        again = self.save(EXAM)
        self.assertEqual((again["misses"], again["score"], again["right"]), (0, False, 0))
        self.assertEqual(len(self.rows()), n + 2)
        self.assertEqual(self.v.read("Sessions/2026-12-12 psych form.md"), log)
        self.assertFalse(self.save(dict(EXAM, score=80))["saved"])

    def test_two_subjects_with_the_same_exam_name(self):
        """A "Quiz 1" in psych and a "Quiz 1" in medicine on one day are two exams."""
        miss = dict(q=1, system="behavioral", picked="a → b", reason="misread")
        for name, second in (("Quiz 1", 80), ("Quiz 2", 70)):    # the second pair has the same score
            n, m = len(self.rows()), len(self.rows("exams"))
            a = self.save(dict(EXAM, subject="Psychiatry", exam=name, kind="quiz", score=70, right=[], misses=[dict(miss, topic=f"mania-{second}", rule="Rule A")]))
            b = self.save(dict(EXAM, subject="Internal Medicine", exam=name, kind="quiz", score=second, right=["siadh-workup"], misses=[dict(miss, topic=f"gout-{second}", rule="Rule B")]))
            self.assertEqual((a["saved"], a["score"], b["saved"], b.get("score"), b.get("misses")), (True, True, True, True, 1), b)
            self.assertNotIn("already saved", b.get("note", ""))
            self.assertEqual([r["subject"] for r in self.rows()[n:]], ["Psychiatry", "Internal Medicine"])
            self.assertEqual([(r["subject"], r["score"]) for r in self.rows("exams")[m:]], [("Psychiatry", "70"), ("Internal Medicine", str(second))])
        self.assertEqual(len({r["id"] for r in self.rows()}), len(self.rows()))
        self.assertNotIn("PROBLEM", self.v.run("lacuna.py").stdout)

    def test_a_topic_missed_in_one_subject_can_be_right_in_the_other(self):
        self.save(dict(EXAM, subject="Psychiatry", exam="Quiz 1", right=[]))
        r = self.save(dict(EXAM, subject="Internal Medicine", exam="Quiz 1", misses=[], right=["lithium-toxicity"]))
        self.assertEqual(r["right"], 1, r)

    def test_one_exam_under_two_spellings_of_its_subject_saves_once(self):
        for first, again in (("psych", "Psychiatry"), ("im", "Internal Medicine"), ("Torts", "torts ")):
            self.save(dict(EXAM, exam=f"Quiz {first}", subject=first))
            n, m = len(self.rows()), len(self.rows("exams"))
            r = self.save(dict(EXAM, exam=f"Quiz {first}", subject=again))
            self.assertEqual((r["saved"], r["misses"], r["score"]), (True, 0, False), r)
            self.assertEqual((len(self.rows()), len(self.rows("exams"))), (n, m))

    def test_one_exam_when_the_folders_have_short_names(self):
        p = self.v.dir / "System/config.json"
        p.write_text(json.dumps(dict(json.loads(p.read_text(encoding="utf8")), subjects=["IM", "Psych", "Contracts"])), encoding="utf8")
        for i, (a, b, same) in enumerate((("Internal Medicine", "IM", True), ("Psych", "Psychiatry", True), ("Psychiatry", "psych shelf", True), ("Contracts", "Contract", True),
                                          ("Peds", "pediatrics", True), ("IM", "Psych", False), ("IM", "Peds", False), ("Torts", "Contracts", False))):
            self.save(dict(EXAM, exam=f"Quiz {i}", subject=a))
            self.assertEqual(self.save(dict(EXAM, exam=f"Quiz {i}", subject=b)).get("score"), not same, (a, b))

    def test_two_clerkships_are_never_one_exam(self):
        p = self.v.dir / "System/config.json"
        for i, (subs, a, b, same) in enumerate(((["Internal Medicine", "Psychiatry"], "Internal Medicine", "Emergency Medicine", False), (["Internal Medicine", "Psychiatry"], "im", "Family Medicine shelf", False),
                                                (["Internal Medicine", "Cardiology"], "cardio", "Cardiology", True), (["Internal Medicine", "Cardiology"], "im", "Cardiology", False))):
            p.write_text(json.dumps(dict(json.loads(p.read_text(encoding="utf8")), subjects=subs)), encoding="utf8")
            self.save(dict(EXAM, exam=f"Quiz {i}", subject=a))
            self.assertEqual(self.save(dict(EXAM, exam=f"Quiz {i}", subject=b)).get("score"), not same, (a, b))

    def test_cardiology_and_medicine_are_two_subjects_when_folders_are_body_systems(self):
        self.save(dict(EXAM, exam="Quiz 1", subject="cardio"))
        self.assertTrue(self.save(dict(EXAM, exam="Quiz 1", subject="im", score=50))["saved"])
        self.assertIn("| Quiz 1 (cardio) |", self.v.read("Dashboard.md"))
        self.assertIn("| Quiz 1 (im) |", self.v.read("Dashboard.md"))

    def test_how_it_was_taken_must_be_a_clear_yes_or_no(self):
        before = self.v.read("System/misses.csv"), self.v.read("System/exams.csv"), sorted(p.name for p in (self.v.dir / "Sessions").iterdir())
        for field in ("timed", "looked_up"):
            for said in ("yes, two questions", "partly", "timed", 2, ["yes"]):
                r = self.save(dict(EXAM, **{field: said}))
                self.assertFalse(r["saved"], (field, said))
                self.assertIn(field, r["problems"][0])
                self.assertIn("true or false", r["problems"][0])
                self.assertEqual("looked up" in r["problems"][0], field == "looked_up")
        self.assertFalse(self.save(dict(EXAM, kind="real", looked_up="only once"))["saved"])
        self.assertEqual((self.v.read("System/misses.csv"), self.v.read("System/exams.csv"), sorted(p.name for p in (self.v.dir / "Sessions").iterdir())), before)
        for i, (said, weight) in enumerate(((True, "0.6"), ("Yes", "0.6"), ("y", "0.6"), (1, "0.6"), (False, "1.0"), ("no", "1.0"), ("N", "1.0"), ("false", "1.0"), (0, "1.0"))):
            self.assertTrue(self.save(dict(EXAM, exam=f"Form y{i}", looked_up=said))["saved"], said)
            self.assertEqual(self.rows()[-1]["weight"], weight, said)

    def test_weights(self):
        for more, want in ((dict(timed=False), "0.6"), (dict(looked_up=True), "0.6"), (dict(kind="real"), "1.5")):
            r = self.save(dict(EXAM, exam=f"Form {want}{more}", **more))
            self.assertTrue(r["saved"], r)
            self.assertEqual(self.rows()[-1]["weight"], want)
            if "looked_up" in more:
                self.assertNotIn("right", r)

    def test_all_or_nothing(self):
        before = [(self.v.dir / f"System/{n}.csv").read_bytes() for n in ("misses", "exams")]
        ok = EXAM["misses"][0]
        for bad in (dict(date="2026-12-31"), dict(date="12/12/2026"), dict(date=None), dict(timed=None), dict(score="18 of 25"), dict(score="nan"), dict(subject=""), dict(kind="mock"),
                    dict(misses=[ok, dict(ok, q=5, topic="")]), dict(misses=[ok, dict(ok, q=5, topic="Tremor & shakes!")]), dict(misses=[ok, dict(ok, q=5, reason="")]),
                    dict(misses=[ok, dict(ok, q=5, system="brain")]), dict(misses=[ok, dict(ok, q=5, rule="")]), dict(misses=[ok, dict(ok, q=5, rule="stem " * 100)]), dict(misses="x")):
            r = self.save(dict(EXAM, **bad))
            self.assertFalse(r["saved"], bad)
        self.assertEqual(before, [(self.v.dir / f"System/{n}.csv").read_bytes() for n in ("misses", "exams")])

    def test_a_file_excel_saved(self):
        """An older encoding with semicolons, and Excel's hidden mark: read, and turned back when something is added."""
        path = self.v.dir / "System/misses.csv"
        rows = self.rows()
        text = path.read_text(encoding="utf8")
        path.write_text(text, encoding="utf-8-sig")
        self.assertNotIn("PROBLEM", self.v.run("lacuna.py").stdout)
        self.assertTrue(self.answer("hcm-preload", "CORRECT")["saved"])
        with open(path, "w", newline="", encoding="cp1252", errors="replace") as f:
            w = csv.DictWriter(f, rows[0], delimiter=";")
            w.writeheader()
            w.writerows(dict(r, rule=r["rule"] + " é") for r in rows)
        out = self.v.run("lacuna.py").stdout
        self.assertIn("older text format", out)
        self.assertEqual(out.count("PROBLEM"), 1)
        self.assertTrue(self.answer("siadh-workup", "WRONG", picked="a → b")["saved"])
        self.assertIn("older text format", self.v.read("Dashboard.md"))
        self.assertTrue(self.save(EXAM)["saved"])
        self.assertTrue((self.v.dir / "Archive/misses.csv").exists())
        self.assertEqual(len(self.rows()), len(rows) + 2)
        self.assertNotIn("PROBLEM", self.v.run("lacuna.py").stdout)

    def test_misses_that_cannot_be_opened(self):
        path = self.v.dir / "System/misses.csv"
        path.rename(self.v.dir / "System/kept.csv")
        path.mkdir()                                         # stands in for a locked file, whoever runs the test
        r = self.answer("hcm-preload", "CORRECT")
        self.assertTrue(r["saved"], r)
        self.assertIn("misses.csv can't be opened", self.v.read("Dashboard.md"))
        self.assertFalse(self.save(EXAM)["saved"])
        path.rmdir()
        (self.v.dir / "System/kept.csv").rename(path)
        self.assertNotIn("PROBLEM", self.v.run("lacuna.py").stdout)
        self.assertEqual(self.status("hcm-preload")[1], 1)


class SafetyTest(RecordCase):
    def test_saves_at_the_same_instant(self):
        env = dict(os.environ, LACUNA_TODAY=TODAY)
        ps = []
        for i in range(8):
            p = subprocess.Popen([sys.executable, "System/record.py"], cwd=self.v.dir, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf8")
            p.stdin.write(json.dumps(dict(subject="im", topic="hcm-preload", result="WRONG", question=f"q{i}", answer="a")))
            ps.append(p)
        for p in ps:
            self.assertTrue(json.loads(p.communicate()[0])["saved"])
        self.assertEqual(self.log().count("- WRONG | hcm-preload"), 8)
        self.assertIn("8 wrong", self.v.read("Dashboard.md"))
        self.assertEqual([p.name for p in (self.v.dir / "System").iterdir() if p.name.startswith(".")], [".search-index"])     # nothing half-written is left

    @unittest.skipIf(os.name == "nt", "file size limits are for Mac and Linux")
    def test_a_full_disk_says_not_saved_and_changes_nothing(self):
        """A limit on how big a file can get stands in for a full disk: the write stops partway."""
        self.answer("hcm-preload", "CORRECT")
        log, ledger = self.log(), self.v.read("System/misses.csv")
        code = ("import sys, json; sys.path.insert(0, 'System'); import resource, signal, record\n"
                "signal.signal(signal.SIGXFSZ, signal.SIG_IGN)\n"
                "n = int(sys.argv[1]); resource.setrlimit(resource.RLIMIT_FSIZE, (n, n))\n"
                "print(json.dumps(record.save(json.loads(sys.argv[2]))))\n")
        for limit, entry in ((len(log.encode()) + 20, dict(subject="im", topic="hcm-preload", result="WRONG", answer="y" * 300)),
                             (len(ledger.encode()) + 100, EXAM)):
            r = subprocess.run([sys.executable, "-c", code, str(limit), json.dumps(entry)], cwd=self.v.dir, capture_output=True, text=True, encoding="utf8",
                               env=dict(os.environ, LACUNA_TODAY=TODAY))
            got = json.loads(r.stdout)
            self.assertFalse(got["saved"], got)
            self.assertIn("couldn't be written", got["problems"][0])
            self.assertEqual((self.log(), self.v.read("System/misses.csv")), (log, ledger))

    @unittest.skipIf(os.name == "nt", "file size limits are for Mac and Linux")
    def test_an_exam_is_saved_whole_or_not_at_all(self):
        """The last thing written is the log of what was right. If that fails, the misses and the score go back too."""
        (self.v.dir / "Sessions/2026-12-12 psych form.md").write_text("x\n" * 3000, encoding="utf8")
        before = self.v.read("System/misses.csv"), self.v.read("System/exams.csv")
        code = ("import sys, json; sys.path.insert(0, 'System'); import resource, signal, record\n"
                "signal.signal(signal.SIGXFSZ, signal.SIG_IGN); resource.setrlimit(resource.RLIMIT_FSIZE, (6000, 6000))\n"
                "print(json.dumps(record.save(json.loads(sys.argv[1]))))\n")
        r = subprocess.run([sys.executable, "-c", code, json.dumps(EXAM)], cwd=self.v.dir, capture_output=True, text=True, encoding="utf8", env=dict(os.environ, LACUNA_TODAY=TODAY))
        self.assertFalse(json.loads(r.stdout)["saved"], r.stdout)
        self.assertEqual((self.v.read("System/misses.csv"), self.v.read("System/exams.csv")), before)

    def test_two_misses_with_one_number(self):
        a, b = ({"q": 4, "topic": f"new-{k}", "system": k, "picked": "a → b", "rule": f"Rule {k}", "reason": "misread"} for k in ("cardio", "neuro"))
        r = self.save(dict(EXAM, misses=[a, b]))
        self.assertFalse(r["saved"])
        self.assertIn("block", r["problems"][0])
        self.assertTrue(self.save(dict(EXAM, misses=[a, a]))["saved"])
        self.assertFalse(self.save(dict(EXAM, misses=[b]))["saved"])
        self.assertEqual(self.save(dict(EXAM, misses=[dict(a, rule="Worded another way"), dict(b, q="B2 Q4")]))["misses"], 1)
        self.assertFalse(self.save(dict(EXAM, mises=[]))["saved"])       # a misspelled field never passes as an exam with no misses

    def test_one_question_number_written_two_ways(self):
        import sys as s
        s.path.insert(0, str(self.v.dir / "System"))
        import record
        self.assertEqual({record.number_of(x) for x in (4, "4", "Q4", "4.0", "Question 4", "Q. 4", "#4")}, {"4"})
        self.assertEqual(len({record.number_of(x) for x in ("B2 Q4", "Block 2 Q4", "b2-q4")}), 1)
        self.assertEqual(len({record.number_of(x) for x in ("B1 Q14", "B11 Q4", "B1 Q4", "4", "4a")}), 5)
        a, b = ({"topic": f"new-{k}", "system": k, "picked_to_answer": "a → b", "rule": f"Rule {k}", "reason": "misread"} for k in ("cardio", "neuro"))
        self.assertEqual(self.save(dict(EXAM, misses=[dict(a, q=4)]))["misses"], 1)
        self.assertIn("a → b", self.v.read("System/misses.csv").splitlines()[-1])
        for q in ("Q4", "4.0", None, "B1 Q4"):
            self.assertEqual(self.save(dict(EXAM, misses=[dict(a, q=q)]))["misses"], 0)
        self.assertEqual(self.save(dict(EXAM, misses=[dict(a, q="B1 Q4"), dict(b, q="B2 Q4")]))["misses"], 1)
        r = self.save(dict(EXAM, misses=[dict(b, q=9, error="misread")]))
        self.assertIn("unknown field 'error'", r["problems"][0])

    def test_dates_excel_turned_round(self):
        p = self.v.dir / "System/misses.csv"
        text = p.read_text(encoding="utf8")
        clean = self.v.run("lacuna.py").stdout, self.status("hcm-preload")
        p.write_text(re.sub(r"2026-(\d\d)-(\d\d)", lambda m: f"{int(m[1])}/{int(m[2])}/2026", text), encoding="utf8")
        self.assertEqual((self.v.run("lacuna.py").stdout, self.status("hcm-preload")), clean)
        p.write_text(text.splitlines()[0] + "\nx1,3/2/2026,im,Form 1,4,cardio,hcm-preload,a → b,Rule,misread,student,1.0\n", encoding="utf8")
        self.assertIn("read two ways", self.v.run("lacuna.py").stdout)
        self.assertIn("3/2/2026", self.save(EXAM)["problems"][0])
        p.write_text(text.splitlines()[0] + "\nx1,3/2/2027,im,Form 1,4,cardio,hcm-preload,a → b,Rule,misread,student,1.0\nx2,11/20/2026,im,Form 1,5,cardio,hcm-preload,a → b,Rule,misread,student,1.0\n", encoding="utf8")
        self.assertNotIn("x2", self.v.run("lacuna.py").stdout)           # a mistyped year doesn't make the good dates unclear
        p.write_text(re.sub(r"2026-(\d\d)-(\d\d)", lambda m: f"{int(m[1])}/{int(m[2])}/2026", text), encoding="utf8")
        self.assertTrue(self.save(EXAM)["saved"])
        self.assertEqual(self.v.read("System/misses.csv").splitlines()[:len(text.splitlines())], text.splitlines())    # put back for good
        e = self.v.dir / "System/exams.csv"
        e.write_text("date,subject,exam,kind,score,conditions\n3/2/2026,im,Form 9,form,70,timed\n", encoding="utf8")
        self.assertIn("exams.csv has dates", self.save(dict(EXAM, exam="Form 9", score=75))["problems"][0])
        self.assertIn("read two ways", self.v.run("lacuna.py").stdout)

    def test_an_exam_habit_is_kept_with_nothing_right(self):
        entry = dict(EXAM, right=[])
        self.assertTrue(self.save(entry)["saved"])
        self.save(entry)
        self.assertEqual(self.v.read("Sessions/2026-12-12 psych form.md").count("Habit to change next time: Slow down"), 1)
        self.assertNotIn("PROBLEM", self.v.run("lacuna.py").stdout)

    def test_settings_edited_by_hand(self):
        p = self.v.dir / "System/config.json"
        cfg = json.loads(p.read_text(encoding="utf8"))
        for change, said in ((dict(exams=[dict(name="Step 2", date="2027-3-15")]), ""), (dict(exams=[dict(name="Step 2", date="March 15")]), "'March 15'"),
                             (dict(exams=None), ""), (dict(names=None, acronyms=None, subjects=None), "")):
            p.write_text(json.dumps(dict(cfg, **change)), encoding="utf8")
            r = self.v.run("lacuna.py")
            self.assertEqual(r.stderr, "", change)
            self.assertIn(said, r.stdout)
            self.assertEqual(r.stdout.count("PROBLEM"), 1 if said else 0)
            self.assertTrue(self.answer("hcm-preload", "CORRECT", question=str(change))["saved"])

    def test_running_setup_again_keeps_names_and_folders(self):
        p = self.v.dir / "System/config.json"
        cfg = json.loads(p.read_text(encoding="utf8"))
        cfg["names"], cfg["layers"]["own"] = {"hcm-preload": "HCM and preload"}, cfg["layers"]["own"] + ["class notes"]
        p.write_text(json.dumps(cfg), encoding="utf8")
        self.v.run("lacuna.py", "setup", "--defaults")
        self.assertEqual(json.loads(p.read_text(encoding="utf8")), cfg)

    def test_running_setup_again_keeps_the_update_check_off(self):
        p = self.v.dir / "System/config.json"
        p.write_text(json.dumps(dict(json.loads(p.read_text(encoding="utf8")), check_for_updates=False)), encoding="utf8")
        self.v.run("lacuna.py", "setup", "--defaults")
        self.assertIs(json.loads(p.read_text(encoding="utf8"))["check_for_updates"], False)

    def test_a_correction_never_guesses_between_two_logs(self):
        self.answer("hcm-preload", "CORRECT")
        other = self.save({"subject": "obgyn", "topic": "hcm-preload", "result": "CORRECT"})
        r = self.save({"action": "fix", "topic": "hcm-preload", "result": "HINT"})
        self.assertFalse(r["saved"])
        self.assertIn(other["id"], r["problems"][0])
        self.assertTrue(self.save({"action": "fix", "topic": "hcm-preload", "result": "HINT", "id": other["id"]})["saved"])

    def test_typed_lines_without_spaces(self):
        r = self.v.run("log.py", "im", "NEW|im|cardio|foo-bar|a → b|rule here|knowledge", "WRONG|foo-bar|again")
        self.assertIn("SAME OR DIFFERENT? foo-bar", r.stdout)
        self.assertIn("Foo bar", self.v.read("Dashboard.md"))
        self.v.run("log.py", "im", "SEEN | im | cardio | bar-foo | CORRECT | another rule")
        self.assertIn("first miss needs the whole line", self.v.run("log.py", "im", "WRONG | bar-foo | picked x").stdout)
        self.assertIn("first miss needs the whole line", self.v.run("log.py", "im", "SEEN | im | cardio | baz-foo | CORRECT | a rule", "WRONG | baz-foo | picked x").stdout)

    def test_a_pair_kept_apart_is_not_raised_again(self):
        self.answer("mi-workup", "WRONG", **NEW)
        self.answer("workup-mi", "WRONG", **NEW)
        self.assertIn("workup-mi", self.v.run("tidy.py", "check").stdout)
        self.save({"action": "topic", "new": "workup-mi", "same_as": None, "different_from": "mi-workup"})
        self.assertNotIn("workup-mi", self.v.run("tidy.py", "check").stdout)

    def test_an_empty_dashboard_is_lacunas(self):
        (self.v.dir / "Dashboard.md").write_text("")
        self.assertNotIn("NOTE", self.v.run("lacuna.py").stdout)
        self.assertFalse((self.v.dir / "Dashboard (your note).md").exists())

    def test_future_dates(self):
        (self.v.dir / "Sessions/2062-12-13 im.md").write_text("- CORRECT | hcm-preload | cold\n", encoding="utf8")
        out = self.v.run("lacuna.py").stdout
        self.assertIn("dated in the future", out)
        self.assertNotIn("2062", self.v.read("System/brief.md"))
        self.assertIn("Dec 16, 2026", self.v.read("Weak Spots/Cardiovascular.md"))

    def test_after_midnight_is_the_same_study_day(self):
        code = ("import sys; sys.path.insert(0, 'System'); import lacuna, datetime as dt\n"
                "class D(dt.datetime):\n    @classmethod\n    def now(cls): return cls(2027, 1, 1, {h}, 30)\n"
                "lacuna.dt.datetime = D; print(lacuna.today())")
        env = {k: v for k, v in os.environ.items() if k != "LACUNA_TODAY"}
        for h, day in ((3, "2026-12-31"), (4, "2027-01-01")):
            r = subprocess.run([sys.executable, "-c", code.format(h=h)], cwd=self.v.dir, env=env, capture_output=True, text=True, encoding="utf8")
            self.assertEqual(r.stdout.strip(), day, r.stderr)

    def test_prints_utf8_when_the_computer_does_not(self):
        env = dict(os.environ, LACUNA_TODAY=TODAY, PYTHONIOENCODING="cp1252", PYTHONUTF8="0")
        note = self.v.dir / "Sources/sym.md"
        note.write_text("# Symbols\n\nzebra ≤ 5 → 心\n", encoding="utf8")
        r = subprocess.run([sys.executable, "System/find.py", "zebra"], cwd=self.v.dir, env=env, capture_output=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("≤ 5 → 心", r.stdout.decode("utf8"))
        r = subprocess.run([sys.executable, "System/record.py"], cwd=self.v.dir, env=env, capture_output=True,
                           input=json.dumps(dict(subject="im", topic="hcm-preload", result="WRONG", answer="≤ 心"), ensure_ascii=False).encode("utf8"))
        self.assertIn("Said: ≤ 心", self.log())


class StrayQuoteTest(RecordCase):
    """A quote mark typed by hand in misses.csv used to hide every row after it, with no warning."""
    HEAD = "id,date,subject,source,q,system,concept,picked_to_answer,rule,error,error_by,weight\r\n"

    def ledger(self, *third):
        """Five rows; `third` replaces the picked and rule fields of row 2."""
        rows = [f'm{n},2026-12-0{n},im,Form 1,{n},cardio,topic-{n},a → b,rule {n},knowledge,student,1.0\r\n' for n in range(1, 6)]
        rows[1] = rows[1].replace("a → b,rule 2", third[0])
        (self.v.dir / "System/misses.csv").write_bytes((self.HEAD + "".join(rows)).encode("utf8"))

    def check(self):
        out = self.v.run("lacuna.py").stdout
        return out, [self.status(f"topic-{n}") for n in range(1, 6)]

    def test_the_rows_after_it_still_count(self):
        for swap in ('"a → b,rule 2', 'a → b,"rule 2', '"a, or b","rule 2', '"'):
            self.ledger(swap)
            out, got = self.check()
            self.assertIn("misses.csv line 3", out, swap)
            for n in (1, 3, 4, 5):
                self.assertEqual(got[n - 1], ("Open", 0, 1), swap)
            if swap != '"':
                self.assertEqual(got[1], ("Open", 0, 1), swap)

    def test_in_the_last_row_too(self):
        self.ledger("a → b,rule 2")
        p = self.v.dir / "System/misses.csv"
        p.write_bytes(p.read_bytes().replace(b"rule 5", b'"rule 5'))
        out, got = self.check()
        self.assertIn("misses.csv line 6", out)
        self.assertEqual(got[4], ("Open", 0, 1))
        r = self.save(dict(action="exam", subject="im", exam="Form 9", date=TODAY, timed=True, looked_up=False, score=70,
                           misses=[dict(q=1, topic="new-one", **NEW)]))
        self.assertTrue(r["saved"], r)
        self.assertEqual(self.status("new-one"), ("Open", 0, 1))

    def test_a_cell_with_lines_in_it_is_fine(self):
        self.ledger('"first\nsecond, ""quoted""",rule 2')
        out, got = self.check()
        self.assertNotIn("misses.csv line", out)
        self.assertEqual(got, [("Open", 0, 1)] * 5)

    def test_a_big_file_with_a_stray_quote(self):
        """Python stops at a cell over 128 KB, and a stray quote turns the rest of the file into one."""
        self.ledger('"a → b,rule 2')
        p = self.v.dir / "System/misses.csv"
        extra = "".join(f"x{n},2026-12-01,im,Form 2,{n},cardio,topic-1,a → b,{'long rule ' * 8},knowledge,student,1.0\r\n" for n in range(1500))
        p.write_bytes(p.read_bytes() + extra.encode("utf8"))
        out, got = self.check()
        self.assertIn("misses.csv line 3", out)
        self.assertNotIn("can't be read", out)
        self.assertEqual((got[1], got[4]), (("Open", 0, 1), ("Open", 0, 1)))

    def test_swallowed_rows_with_the_last_cell_missing(self):
        rows = ['m1,2026-12-01,im,Form 1,1,cardio,topic-1,a → b,rule 1,knowledge,student,"1.0', "m2,2026-12-02,im,Form 1,2,cardio,topic-2,a → b,rule 2,knowledge,student",
                'm3,2026-12-03,im,Form 1,3,cardio,topic-3,a → b,rule 3,knowledge,student"', "m4,2026-12-04,im,Form 1,4,cardio,topic-4,a → b,rule 4,knowledge,student,1.0"]
        (self.v.dir / "System/misses.csv").write_bytes((self.HEAD + "\r\n".join(rows) + "\r\n").encode("utf8"))
        self.assertIn("misses.csv line 2", self.check()[0])

    def test_a_line_in_a_cell_that_starts_with_a_date(self):
        self.ledger('"picked\n2026-01-01, then b",rule 2')
        out, got = self.check()
        self.assertNotIn("misses.csv line", out)
        self.assertEqual(got, [("Open", 0, 1)] * 5)

    def test_an_exam_that_cannot_be_read_back_is_not_saved(self):
        before = (self.v.dir / "System/misses.csv").read_bytes()
        out = subprocess.run([sys.executable, "-c", (
            "import sys, json; sys.path.insert(0, 'System'); import record\n"
            "real = record.append\n"
            "record.append = lambda path, text, head='': real(path, text.replace('new-one', 'gone-one').replace('form-9', 'x') if path.name == 'misses.csv' else text, head)\n"
            "print(json.dumps(record.save(json.loads(sys.stdin.read()))))")], cwd=self.v.dir, env=dict(os.environ, LACUNA_TODAY=TODAY), text=True, encoding="utf8", capture_output=True,
            input=json.dumps(dict(action="exam", subject="im", exam="Form 9", date=TODAY, timed=True, looked_up=False, score=70, misses=[dict(q=1, topic="new-one", **NEW)])))
        got = json.loads(out.stdout)
        self.assertFalse(got["saved"], got)
        self.assertEqual((self.v.dir / "System/misses.csv").read_bytes(), before)
        self.assertNotIn("Form 9", self.v.read("System/exams.csv"))


class SmallLimitsTest(RecordCase):
    def add(self, *rows):
        with open(self.v.dir / "System/misses.csv", "a", encoding="utf8", newline="") as f:
            f.write("".join(r + "\r\n" for r in rows))

    def test_capitals_in_a_topic_code(self):
        self.add("x1,2026-12-01,im,Form 1,1,cardio,SIADH,a → b,rule,knowledge,student,1", "x2,2026-12-02,im,Form 1,2,cardio,siadh,a → b,rule,knowledge,student,1",
                 "x3,2026-12-02,im,Form 1,3,cardio,C,a → b,rule,knowledge,student,1", "x4,2026-12-02,im,Form 1,4,cardio,C#,a → b,rule,knowledge,student,1")
        before = (self.v.dir / "System/misses.csv").read_bytes()
        self.v.run("lacuna.py")
        self.assertEqual(self.status("siadh"), ("Open", 0, 2))
        self.assertIsNone(self.status("SIADH"))
        self.assertEqual((self.status("c"), self.status("c#")), (("Open", 0, 1), ("Open", 0, 1)))
        self.assertTrue(self.answer("siadh", "CORRECT", **DONE)["saved"])
        self.assertEqual(self.status("siadh"), ("Retesting", 1, 2))
        self.assertEqual((self.v.dir / "System/misses.csv").read_bytes(), before)

    def test_a_weight_with_a_comma(self):
        self.add('w1,2026-06-01,im,Form 1,1,cardio,weighed,a → b,rule,knowledge,student,"1,5"', "w2,2026-06-01,im,Form 1,2,cardio,heavy,a → b,rule,knowledge,student,lots",
                 "w3,2026-06-01,im,Form 1,3,cardio,endless,a → b,rule,knowledge,student,nan")
        out = self.v.run("lacuna.py").stdout
        self.assertNotIn("w1", out)
        self.assertIn("w2 has the weight 'lots'", out)
        self.assertIn("w3 has the weight 'nan'", out)
        got = json.loads(subprocess.run([sys.executable, "-c", "import sys, json; sys.path.insert(0, 'System'); import lacuna\n"
              "print(json.dumps({r['id']: [str(r['d']), r['w']] for r in lacuna.read(lacuna.load_cfg()).misses}))"], cwd=self.v.dir, capture_output=True, text=True).stdout)
        self.assertEqual([got[k] for k in ("w1", "w2", "w3")], [["2026-06-01", 1.5], ["2026-06-01", 1.0], ["2026-06-01", 1.0]])

    def test_a_typed_note_on_a_topic_never_missed_is_kept(self):
        self.answer("fresh-one", "CORRECT", system="cardio", rule="A rule", **DONE)
        r = self.v.run("log.py", "im", "HINT | fresh-one | needed the ECG | unsure")
        self.assertIn("SAVED", r.stdout)
        self.assertIn("needed the ECG", self.log())
        self.assertEqual(self.status("fresh-one")[0], "Open")

    def test_two_long_questions_that_start_alike(self):
        same = "A long stem " * 40
        one = self.answer("siadh-workup", "WRONG", **dict(DONE, question=same + "first step?"))
        two = self.answer("siadh-workup", "WRONG", **dict(DONE, question=same + "next test?"))
        again = self.answer("siadh-workup", "WRONG", **dict(DONE, question=same + "next test?"))
        self.assertTrue(one["saved"] and two["saved"])
        self.assertNotIn("already", two)
        self.assertTrue(again.get("already"))

    def test_a_follow_up_on_an_unknown_topic_says_so(self):
        r = self.answer("siadh-workpu", "CORRECT", follow_up=True, **DONE)
        self.assertTrue(r["saved"])
        self.assertIn("isn't a topic yet", r["check"])
        self.assertNotIn("check", self.answer("siadh-workup", "CORRECT", follow_up=True, **DONE))

    def test_right_so_far_is_newest_first(self):
        for day, code, times in (("2026-12-01", "aaa", 3), ("2026-12-11", "bbb", 1)):
            for n in range(times):
                self.answer(code, "CORRECT", today=f"2026-12-{int(day[-2:]) + n:02}", system="cardio", rule="A rule", **dict(DONE, question=f"q{n}"))
        page = self.v.read("Dashboard.md")
        self.assertLess(page.index("BBB"), page.index("AAA"))

    def test_scores_without_a_kind_and_odd_question_numbers(self):
        (self.v.dir / "System/exams.csv").write_text("date,subject,exam,score\n2026-12-01,im,Form 1,70\n", encoding="utf8")
        self.add("s1,2026-12-01,im,Form 1,4²,cardio,odd-number,a → b,rule,knowledge,student,1")
        r = self.v.run("lacuna.py")
        self.assertEqual(r.stderr, "")
        self.assertIn("exams.csv has lost the column(s) kind, conditions", r.stdout)
        self.assertIn("Form 1", self.v.read("Dashboard.md"))
        self.assertEqual(self.status("odd-number"), ("Open", 0, 1))


class OtherNamesTest(RecordCase):
    def new(self, code, **more):
        return self.answer(code, "WRONG", **{**DONE, **NEW, "question": code, **more})

    def test_other_names_find_a_renamed_topic(self):
        self.new("aortic-stenosis-severity", rule="Crescendo murmur with syncope: refer for valve replacement")
        got = self.new("tight-outflow-fainting", rule="Slow-rising carotids, collapse climbing stairs: TAVR", also_called=["aortic stenosis", "AS"])
        self.assertEqual(got["same_or_different"]["closest"][0]["topic"], "aortic-stenosis-severity")
        self.assertIn("- ALSO | tight-outflow-fainting | aortic stenosis, AS", self.v.read("Sessions/_topics.md"))

    def test_the_names_are_kept_for_the_next_topic(self):
        self.new("tight-outflow-fainting", rule="Slow-rising carotids, collapse climbing stairs: TAVR", also_called="aortic stenosis, AS")
        got = self.new("aortic-stenosis-severity", rule="Crescendo murmur with syncope: refer for valve replacement")
        self.assertEqual(got["same_or_different"]["closest"][0]["topic"], "tight-outflow-fainting")
        self.assertNotIn("AS", got["same_or_different"]["closest"][0]["tests"])      # shown as what it tests, not a pile of names

    def test_names_can_come_later_and_are_asked_for_once(self):
        got = self.new("tight-outflow-fainting")
        self.assertIn("also_called", got["missing"])
        self.answer("tight-outflow-fainting", "CORRECT", also_called=["aortic stenosis", "aortic | stenosis", "", 7], **DONE)
        self.assertIn("- ALSO | tight-outflow-fainting | aortic stenosis, aortic / stenosis, 7", self.v.read("Sessions/_topics.md"))
        got = self.answer("tight-outflow-fainting", "CORRECT", today="2026-12-15", **DONE)
        self.assertNotIn("also_called", got.get("missing", []))

    def test_an_exam_miss_can_have_them(self):
        self.new("tight-outflow-fainting", also_called=["aortic stenosis"])
        entry = dict(EXAM, misses=[dict(EXAM["misses"][0], topic="aortic-valve-narrow", also_called=["aortic stenosis"])], right=[])
        got = self.save(entry)
        self.assertTrue(got["saved"], got)
        self.assertEqual(got["same_or_different"][0]["closest"][0]["topic"], "tight-outflow-fainting")


class OlderVersionTest(RecordCase):
    def test_the_last_release_still_opens_it(self):
        """Every new kind of line is skipped by v0.6.2: no problems, the same misses, and no file of the student's changed."""
        import io
        import tarfile
        repo = Path(__file__).resolve().parent.parent.parent
        tar = subprocess.run(["git", "archive", "v0.6.2", "System"], cwd=repo, capture_output=True)
        if tar.returncode:
            self.skipTest("no tags here")
        self.answer("dka-fluids", "CORRECT", system="endocrine", rule="DKA: saline before insulin", **DONE)
        self.answer("dka-fluids", "CORRECT", system="endocrine", today="2026-12-14")
        self.answer("carotid-sinus", "WRONG", **NEW, **DONE)
        self.answer("carotid-sinus", "HINT", follow_up=True, **DONE)
        self.answer("hcm-preload", "CORRECT", **DONE)
        self.save({"action": "fix", "topic": "hcm-preload", "result": "WRONG", "picked": "a → b"})
        self.save({"action": "topic", "new": "carotid-sinus", "same_as": None})
        self.save(EXAM)
        mine = {p: p.read_bytes() for p in (self.v.dir / "Sessions").glob("*.md")}
        with tarfile.open(fileobj=io.BytesIO(tar.stdout)) as t:
            for m in t.getmembers():
                if m.isfile():
                    (self.v.dir / m.name).write_bytes(t.extractfile(m).read())
        r = self.v.run("lacuna.py")
        problems = [x for x in r.stdout.splitlines() if x.startswith("PROBLEM")]
        self.assertEqual(problems, ["PROBLEM: Sessions/2026-12-14 im.md: no results found in this log"])
        self.assertEqual(mine, {p: p.read_bytes() for p in (self.v.dir / "Sessions").glob("*.md")})


if __name__ == "__main__":
    unittest.main()
