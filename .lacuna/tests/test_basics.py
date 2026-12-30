"""Tests for Missing Link ("builds on" links), the study path it makes, and the checks that bring Fixed topics back."""
import datetime as dt
import json
import os
import subprocess
import sys
import unittest

from test_engine import TODAY, Vault
from test_record import DONE, NEW, RecordCase

import lacuna

CFG = lacuna.build_config({})
CFG.update(names={}, acronyms=[])
JAN = dt.date(2027, 1, 1)


def day(n):
    return JAN + dt.timedelta(days=n)


def topic(*events, code="x"):
    """The engine's answer for one topic missed on day 0: events are (day, kind)."""
    misses = [dict(concept=code, d=day(0), w=1.0, conf="", source="Form 1", system="cardio", subject="im", rule="r", picked_to_answer="a → b", error="knowledge", **{"from": "form"})]
    return lacuna.concepts(CFG, misses, [dict(concept=code, d=day(d), kind=k, conf="") for d, k in events])[0]


FIX = [(1, "CORRECT"), (4, "CORRECT"), (9, "FORM-OK")]   # Fixed on Jan 10


class FixedComesBackTest(unittest.TestCase):
    def test_sixty_days_then_120_then_every_180(self):
        c = topic(*FIX)
        self.assertEqual((c["status"], c["due"], c["checks"]), ("Fixed", dt.date(2027, 3, 11), 0))
        first = (69, "CORRECT")
        c = topic(*FIX, first)
        self.assertEqual((c["status"], c["due"] - day(69), c["checks"]), ("Fixed", dt.timedelta(days=120), 1))
        c = topic(*FIX, first, (189, "CORRECT"))
        self.assertEqual((c["due"] - day(189)).days, 180)
        c = topic(*FIX, first, (189, "CORRECT"), (369, "FORM-OK"))         # right on a practice exam counts as a check too
        self.assertEqual((c["status"], (c["due"] - day(369)).days, c["checks"]), ("Fixed", 180, 3))

    def test_right_before_it_is_due_waits_as_long_again(self):
        c = topic(*FIX, (20, "CORRECT"), (21, "CORRECT"), (22, "FORM-OK"))
        self.assertEqual(((c["due"] - day(22)).days, c["checks"]), (60, 0))

    def test_anything_but_right_reopens_it(self):
        for kind in ("WRONG", "HINT", "GUESSED"):
            c = topic(*FIX, (69, kind))
            self.assertEqual((c["status"], c["streak"], c["checked"]), ("Open", 0, day(69)))

    def test_after_it_reopens_the_wait_starts_over(self):
        again = [(d + 70, k) for d, k in FIX]
        for kind in ("WRONG", "HINT"):
            c = topic(*FIX, (69, "CORRECT"), (70, kind), *again)
            self.assertEqual((c["status"], (c["due"] - c["last"]).days, c["checks"]), ("Fixed", 60, 0), kind)

    def test_one_a_day_the_longest_overdue(self):
        os.environ["LACUNA_TODAY"] = day(400).isoformat()
        self.addCleanup(os.environ.pop, "LACUNA_TODAY")
        def shift(n):
            return [(d + n, k) for d, k in FIX]
        cs = [topic(*shift(n), code=f"t{n}") for n in range(40)]
        self.assertEqual(lacuna.fixed_check(cs)["slug"], "t0")
        done = [topic(*FIX, (400, "CORRECT"), code="t0"), *cs[1:]]
        self.assertIsNone(lacuna.fixed_check(done))
        self.assertIsNone(lacuna.fixed_check([topic(*FIX, (400, "WRONG"), code="t0"), *cs[1:]]))
        os.environ["LACUNA_TODAY"] = day(401).isoformat()
        self.assertEqual(lacuna.fixed_check(done)["slug"], "t1")
        os.environ["LACUNA_TODAY"] = day(50).isoformat()
        self.assertIsNone(lacuna.fixed_check(cs))


class FixedInTheVaultTest(RecordCase):
    def test_brief_and_dashboard(self):
        """The sample vault's one Fixed topic, a long time later."""
        def on(today):
            subprocess.run([sys.executable, "System/lacuna.py"], cwd=self.v.dir, env=dict(os.environ, LACUNA_TODAY=today), capture_output=True)
            return self.v.read("System/brief.md"), self.v.read("Dashboard.md")
        brief, page = on(TODAY)
        self.assertNotIn("CHECK ONE FIXED TOPIC", brief)
        brief, page = on("2027-06-01")
        self.assertIn("CHECK ONE FIXED TOPIC (after the retests)\n- [syncope-head-ct]", brief)
        self.assertIn("fixed, and due a check that it still holds", page.split("## Retest cold today")[1].split("\n## ")[0])
        self.answer("syncope-head-ct", "CORRECT", follow_up=True, today="2027-06-01", **DONE)
        self.assertIn("CHECK ONE FIXED TOPIC", self.v.read("System/brief.md"))           # a follow-up counts for nothing
        self.answer("syncope-head-ct", "CORRECT", today="2027-06-01", **dict(DONE, question="another"))
        self.assertNotIn("CHECK ONE FIXED TOPIC", self.v.read("System/brief.md"))
        self.assertEqual(self.status("syncope-head-ct")[0], "Fixed")


class BasicsCase(RecordCase):
    LINK = dict(action="builds_on", topic="av-node", system="cardio", rule="The AV node slows conduction and is what vagal tone and digoxin act on")

    def setUp(self):
        super().setUp()
        for code in ("av-block", "avnrt", "digoxin-effect"):
            self.miss(code)

    def miss(self, code, **more):
        got = self.answer(code, "WRONG", **{**DONE, **NEW, "rule": f"About {code}", "question": code, **more})
        self.assertTrue(got["saved"], got)

    def link(self, supports=("av-block", "avnrt", "digoxin-effect"), today=TODAY, **more):
        return self.save({**self.LINK, "supports": list(supports), **more}, today)

    def refused(self, why, *args, **more):
        got = self.link(*args, **more)
        self.assertFalse(got["saved"], got)
        self.assertIn(why, " ".join(got["problems"]))

    def brief(self, head):
        """The lines under one heading of the brief."""
        text = self.v.read("System/brief.md")
        return text.split(head, 1)[1].split("\n\n")[0] if head in text else None


class LinkTest(BasicsCase):
    def test_saved_in_a_file_older_versions_skip(self):
        self.assertTrue(self.link()["saved"])
        self.assertIn("- BUILDS-ON | av-node | cardio | The AV node slows", self.v.read("Sessions/_builds-on.md"))
        self.assertIn("| av-block, avnrt, digoxin-effect", self.v.read("Sessions/_builds-on.md"))
        self.assertIsNone(self.status("av-node"))

    def test_what_is_refused(self):
        self.refused("at least 2", ["avnrt"])
        self.refused("at least 2", ["avnrt", "AVNRT"])
        self.refused("isn't a topic", ["avnrt", "made-up"])
        self.refused("syncope-head-ct is fixed", ["avnrt", "syncope-head-ct"])
        self.refused("itself", ["avnrt", "av-node", "av-block"])
        self.refused("unknown system", system="heart")
        self.refused("rule", rule="")
        self.refused("already", topic="siadh-normal-saline")                 # Holding
        self.refused("already", topic="syncope-head-ct")                     # Fixed
        self.answer("knows-this", "CORRECT", **{**DONE, "system": "cardio", "rule": "r"})
        self.refused("already", topic="knows-this")                          # right so far
        self.assertFalse((self.v.dir / "Sessions/_builds-on.md").exists())

    def test_a_loop_is_refused(self):
        self.miss("av-node")
        self.assertTrue(self.link(["avnrt", "av-block"])["saved"])
        self.assertTrue(self.link(["av-node", "digoxin-effect"], topic="vagal-tone")["saved"])
        self.answer("vagal-tone", "WRONG", picked="a → b", reason="knowledge", **DONE)
        self.refused("itself", ["vagal-tone", "digoxin-effect"], topic="avnrt")

    def test_a_no_is_remembered(self):
        self.link()
        self.assertIsNotNone(self.brief("CHECK THIS BASIC COLD FIRST"))
        self.assertTrue(self.save(dict(action="builds_on", topic="av-node", no=True))["saved"])
        self.assertIsNone(self.brief("CHECK THIS BASIC COLD FIRST"))
        self.refused("said no")
        self.assertFalse(self.save(dict(action="builds_on", topic="never-heard-of", no=True))["saved"])

    def test_more_topics_can_be_added_later(self):
        self.link(["avnrt", "av-block"])
        self.answer("avnrt", "CORRECT", today="2026-12-15", **DONE)
        self.assertTrue(self.link(["digoxin-effect"], today="2026-12-15")["saved"])
        self.assertIn("| avnrt, av-block, digoxin-effect", self.v.read("Sessions/_builds-on.md"))
        self.assertTrue(self.link(["digoxin-effect"], today="2026-12-15")["already"])


class PathTest(BasicsCase):
    def missed_basic(self):
        self.link()
        got = self.answer("av-node", "WRONG", picked="ventricle → AV node", reason="knowledge", **DONE)      # system and rule come from the link
        self.assertTrue(got["saved"], got)

    def test_a_basic_is_not_compared_with_its_own_topics(self):
        """Asked "would one lesson fix both?", a tutor joined a basic to the topic resting on it. The link already says they differ."""
        self.link()
        got = self.answer("av-node", "WRONG", picked="a → b", reason="knowledge", **DONE)
        self.assertNotIn("same_or_different", got)
        self.assertNotIn("| av-node |", self.v.read("Sessions/_topics.md"))

    def test_checked_cold_first_and_dropped_when_right(self):
        self.link()
        self.assertIn("- [av-node] The AV node slows", self.brief("CHECK THIS BASIC COLD FIRST"))
        self.assertNotIn("AV node", self.v.read("Dashboard.md"))       # it's cold: no warning
        self.answer("av-node", "CORRECT", **DONE)
        self.assertIsNone(self.brief("CHECK THIS BASIC COLD FIRST"))
        self.assertIsNone(self.brief("STUDY PATHS"))
        self.assertNotIn("Missing Link", self.v.read("Dashboard.md"))

    def test_missed_it_is_listed_just_above_what_rests_on_it(self):
        before = self.brief("DRILL THESE")
        self.missed_basic()
        after = [x.split("]")[0].split("[")[1] for x in self.brief("DRILL THESE").splitlines()[1:]]
        was = [x.split("]")[0].split("[")[1] for x in before.splitlines()[1:]]
        top = min(("av-block", "avnrt", "digoxin-effect"), key=was.index)
        self.assertEqual(after.index("av-node") + 1, after.index(top))
        self.assertEqual([x for x in after if x != "av-node"], was[:len(after) - 1])

    def test_no_score_changes(self):
        def scores():
            out = subprocess.run([sys.executable, "-c", "import sys, json; sys.path.insert(0, 'System'); import lacuna\n"
                  "cfg = lacuna.load_cfg(); R = lacuna.read(cfg); print(json.dumps({c['slug']: [c['score'], c['status'], c['streak'], str(c['due'])] for c in lacuna.concepts(cfg, R.misses, R.results, R.seen)}))"],
                  cwd=self.v.dir, env=dict(os.environ, LACUNA_TODAY="2027-01-20"), capture_output=True, text=True).stdout
            return json.loads(out)
        before = scores()
        self.missed_basic()
        for n, result in enumerate(("CORRECT", "CORRECT", "HINT", "CORRECT")):
            self.answer("av-node", result, today=f"2026-12-{15 + n}", **dict(DONE, question=str(n)))
            now = scores()
            now.pop("av-node")
            self.assertEqual(now, before)

    def test_the_path_the_student_sees(self):
        self.missed_basic()
        page = self.v.read("Dashboard.md").split("## Missing Link")[1].split("\n## ")[0]
        self.assertIn("```mermaid\nflowchart LR\n", page)
        self.assertEqual(page.count(" --> "), 3)                             # one arrow to each topic: they rest on the basic, not on each other
        self.assertIn("**Next:** [[Weak Spots/Cardiovascular#AV node|AV node]]", page)
        self.assertIn("AV node (open) is under: AV block (open)", self.brief("STUDY PATHS"))
        for n in (15, 19):
            self.answer("av-node", "CORRECT", today=f"2026-12-{n}", **dict(DONE, question=str(n)))
        page = self.v.read("Dashboard.md").split("## Missing Link")[1].split("\n## ")[0]
        self.assertIn("2 cold right", page)
        self.assertNotIn("**Next:** [[Weak Spots/Cardiovascular#AV node|", page)
        self.assertIn("Rests on: [[Weak Spots/Cardiovascular#AV node|AV node]]", self.v.read("Weak Spots/Cardiovascular.md"))

    def test_a_basic_under_a_basic_is_one_path(self):
        self.missed_basic()
        self.miss("svt-care")
        self.assertTrue(self.link(["av-node", "svt-care"], topic="action-potential", rule="Phases")["saved"])
        self.answer("action-potential", "WRONG", today="2026-12-14", picked="a → b", reason="knowledge", **DONE)
        page = self.v.read("Dashboard.md").split("## Missing Link")[1].split("\n## ")[0]
        self.assertEqual((page.count("```mermaid"), page.count(" --> ")), (1, 5))
        order = [x.split("]")[0].split("[")[1] for x in self.brief("DRILL THESE").splitlines()[1:]]
        self.assertLess(order.index("action-potential"), order.index("av-node"))

    def test_one_new_basic_a_day(self):
        self.link(["av-block", "avnrt"])
        self.link(["avnrt", "digoxin-effect"], topic="vagal-tone")
        self.assertEqual(self.brief("CHECK THIS BASIC COLD FIRST").count("- ["), 1)
        first = self.brief("CHECK THIS BASIC COLD FIRST").split("[")[1].split("]")[0]
        self.answer(first, "CORRECT", **DONE)
        self.assertIsNone(self.brief("CHECK THIS BASIC COLD FIRST"))
        subprocess.run([sys.executable, "System/lacuna.py"], cwd=self.v.dir, env=dict(os.environ, LACUNA_TODAY="2026-12-14"), capture_output=True)
        self.assertIn("- [", self.brief("CHECK THIS BASIC COLD FIRST"))

    def test_after_a_join(self):
        self.missed_basic()
        self.assertTrue(self.save(dict(action="topic", new="avnrt", same_as="av-block"))["saved"])
        self.assertEqual(self.v.read("Dashboard.md").count(" --> "), 2)

    def test_capitals_come_from_the_rule(self):
        cfg = dict(CFG, acronyms=["ecg"])
        self.assertEqual(lacuna.title("av-node", cfg, ["The AV node slows conduction"]), "AV node")
        self.assertEqual(lacuna.title("aspirin-first-not-tpa", cfg, ["Aspirin FIRST, NOT the lysis. ECG next"]), "Aspirin first not tpa")
        self.assertEqual(lacuna.title("vagal-tone", cfg, ["VAGAL TONE SLOWS THE NODE"]), "Vagal tone")      # someone typing in capitals
        self.assertEqual(lacuna.title("t4-low", cfg, ["Low T4 with TSH up"]), "T4 low")

    def test_abbreviations_the_rule_never_writes(self):
        for code, name in (("avnrt-adenosine", "AVNRT adenosine"), ("av-block", "AV block"), ("svt-care", "SVT care"), ("warfarin-tmp-smx", "Warfarin TMP SMX"),
                           ("lithium-nsaids", "Lithium NSAIDs"), ("pcp-prophylaxis-cd4", "PCP prophylaxis CD4"), ("residual-sd", "Residual SD"),
                           ("hfpef-fast-afib", "HFpEF fast AFib"), ("gca-steroids-first", "GCA steroids first"), ("als-mixed-signs", "ALS mixed signs"),
                           ("acetaminophen-nac-window", "Acetaminophen NAC window"), ("cdiff-first-line", "C. diff first line"), ("iga-vasculitis", "IgA vasculitis")):
            self.assertEqual(lacuna.title(code, CFG, ["Lower case only"]), name)
        for code, name in (("hit-next-step", "Hit next step"), ("cohort-vs-case-control", "Cohort vs case control"), ("give-5-mg-by-24-hrs", "Give 5 mg by 24 hrs"),
                           ("dry-cough-why", "Dry cough why"), ("p-value", "P value"), ("mr-dr-rank", "Mr dr rank"), ("20th-week-10mg", "20th week 10mg"), ("rhythm", "Rhythm")):
            self.assertEqual(lacuna.title(code, CFG, ["Lower case only"]), name)

    def test_names_the_review_found(self):
        for code, name in (("ph-scale", "pH scale"), ("std-dev", "Std dev"), ("ltd-company", "Ltd company"), ("sq-root", "Sq root"), ("kj-per-mol", "Kj per mol"),
                           ("dvts-risk", "DVTs risk"), ("svts", "SVTs"), ("ards", "ARDS"), ("hits-target", "Hits target")):
            self.assertEqual(lacuna.title(code, CFG, []), name)
        self.assertEqual(lacuna.title("mris", dict(CFG, acronyms=["mri"]), []), "MRIs")
        self.assertEqual(lacuna.title("aids-care", dict(CFG, acronyms=["aids"]), []), "AIDS care")
        self.assertEqual(lacuna.title("murmur-same-as-hcm", CFG, ["Aortic stenosis or not", "AS"]), "Murmur same as HCM")

    def test_a_later_name_can_add_the_capitals(self):
        extra = dict(system="cardio", rule="Cool them after arrest", picked="a → b", reason="knowledge")
        self.answer("rosc-care", "WRONG", also_called=["rosc", "after arrest"], **extra, **DONE)
        self.answer("rosc-care", "WRONG", also_called=["ROSC", "After arrest"], **dict(DONE, question="another"))
        self.assertIn("ROSC care", self.v.read("Dashboard.md"))
        self.answer("rosc-care", "WRONG", also_called=["rosc"], **dict(DONE, question="a third"))
        self.assertEqual([x for x in self.v.read("Sessions/_topics.md").splitlines() if x.startswith("- ALSO")],
                         ["- ALSO | rosc-care | rosc, after arrest", "- ALSO | rosc-care | ROSC"])          # nothing is noted twice

    def test_a_name_keeps_the_capitals_it_was_written_with(self):
        self.assertEqual(lacuna.title("mrna-vaccine", CFG, ["How an mRNA vaccine works"]), "mRNA vaccine")
        self.assertEqual(lacuna.title("latex-tables", CFG, ["Tables in LaTeX"]), "LaTeX tables")
        self.assertEqual(lacuna.title("avnrt", dict(CFG, names={"avnrt": "My name"}), []), "My name")

    def test_capitals_come_from_the_other_names_too(self):
        self.answer("hit-next-step", "WRONG", system="cardio", rule="Platelets halve on day 7 of heparin", picked="a → b", reason="knowledge",
                    also_called=["heparin-induced thrombocytopenia", "HIT"], **DONE)
        self.assertIn("HIT next step", self.v.read("Dashboard.md"))

    def test_names_that_would_break_the_picture(self):
        p = self.v.dir / "System/config.json"
        cfg = json.loads(p.read_text(encoding="utf8"))
        cfg["names"] = {"av-node": 'The "AV" node; [x] <b>', "avnrt": "end"}
        p.write_text(json.dumps(cfg), encoding="utf8")
        self.missed_basic()
        picture = self.v.read("Dashboard.md").split("```mermaid")[1].split("```")[0]
        self.assertNotIn('The "AV"', picture)
        self.assertNotIn("<b>", picture)


    def test_two_joined_basics_keep_what_rests_on_either(self):
        self.miss("svt-care")
        self.link(["av-block", "avnrt"])
        self.link(["avnrt", "digoxin-effect"], topic="vagal-tone")
        self.link(["svt-care"], topic="vagal-tone")
        for code in ("av-node", "vagal-tone"):
            self.answer(code, "WRONG", picked="a → b", reason="knowledge", **DONE)
        self.save(dict(action="topic", new="av-node", same_as="vagal-tone"))
        self.assertEqual(self.v.read("Dashboard.md").count(" --> "), 4)

    def test_a_no_to_one_of_two_joined_basics_counts(self):
        import basics
        def names(x):
            return {"old": "new"}.get(x, x)
        no, yes = "- NO | old", "- BUILDS-ON | new | cardio | r | a, b"
        for text in (f"{no}\n{yes}", f"{yes}\n{no}"):
            self.assertTrue(basics.read(text, names)[0]["new"]["no"], text)
        self.assertFalse(basics.read(f"- NO | new\n{yes}", names)[0]["new"]["no"])      # the last line about one basic counts

    def test_a_basic_missed_on_an_exam_or_typed_is_not_compared(self):
        self.link()
        got = self.save(dict(action="exam", subject="im", exam="Form 9", date=TODAY, timed=True, looked_up=False, score=70,
                             misses=[dict(q=1, topic="av-node", system="cardio", picked="a → b", rule="The AV node slows conduction", reason="knowledge")]))
        self.assertTrue(got["saved"], got)
        self.assertNotIn("same_or_different", got)

    def test_lines_typed_by_hand(self):
        path = self.v.dir / "Sessions/_builds-on.md"
        path.write_text("* BUILDS-ON |av-node|cardio|The AV node|av-block,  avnrt |\n\\- BUILDS-ON | vagal-tone | cardio\n- BUILDS-ON | x | cardio | rule | \n", encoding="utf8")
        out = self.v.run("lacuna.py").stdout
        self.assertIn("[av-node] The AV node", self.brief("CHECK THIS BASIC COLD FIRST"))
        self.assertIn("_builds-on.md line 2, 3", out)

    def test_only_topics_that_are_still_there_are_named(self):
        self.link()
        path = self.v.dir / "Sessions/_builds-on.md"
        path.write_text(self.v.read("Sessions/_builds-on.md").replace("av-block,", "gone-now,"), encoding="utf8")
        self.v.run("lacuna.py")
        self.assertNotIn("gone-now", self.brief("CHECK THIS BASIC COLD FIRST"))

    def test_no_second_basic_the_day_two_were_joined(self):
        self.link(["av-block", "avnrt"])
        self.link(["avnrt", "digoxin-effect"], topic="vagal-tone")
        self.answer("av-node", "CORRECT", **DONE)
        self.save(dict(action="topic", new="av-node", same_as="syncope-head-ct"))
        self.assertIsNone(self.brief("CHECK THIS BASIC COLD FIRST"))

    def test_a_support_must_be_one_code(self):
        self.refused("must be a short code", ["avnrt", "av-block", "a,b"])

    def test_a_name_that_is_not_text(self):
        p = self.v.dir / "System/config.json"
        cfg = json.loads(p.read_text(encoding="utf8"))
        cfg["names"] = {"av-node": 5}
        p.write_text(json.dumps(cfg), encoding="utf8")
        self.missed_basic()
        self.assertIn("## Missing Link", self.v.read("Dashboard.md"))


class LookTest(BasicsCase):
    HEAD = "LOOK FOR A SHARED BASIC in cardio"

    def test_asked_when_three_are_open_and_not_again_for_a_week(self):
        self.assertIn("[avnrt] About avnrt", self.brief(self.HEAD))
        self.assertTrue(self.save(dict(action="builds_on", looked="cardio"))["saved"])
        self.assertIsNone(self.brief(self.HEAD))
        self.assertFalse(self.save(dict(action="builds_on", looked="heart"))["saved"])
        def on(day):
            subprocess.run([sys.executable, "System/lacuna.py"], cwd=self.v.dir, env=dict(os.environ, LACUNA_TODAY=day), capture_output=True)
            return self.brief(self.HEAD)
        self.assertIsNone(on("2026-12-19"))
        self.assertIsNotNone(on("2026-12-20"))

    def test_one_system_a_day(self):
        for code in ("one-more", "two-more", "three-more"):
            self.miss(code, system="neuro")
        self.save(dict(action="builds_on", looked="cardio"))
        self.assertNotIn("LOOK FOR A SHARED BASIC", self.v.read("System/brief.md"))
        subprocess.run([sys.executable, "System/lacuna.py"], cwd=self.v.dir, env=dict(os.environ, LACUNA_TODAY="2026-12-14"), capture_output=True)
        self.assertIn("LOOK FOR A SHARED BASIC in neuro", self.v.read("System/brief.md"))

    def test_a_link_counts_as_having_looked(self):
        self.link(["avnrt", "av-block"])
        for code in ("one-more", "two-more", "three-more"):
            self.miss(code)
        self.assertIsNone(self.brief(self.HEAD))


class OldVersionTest(BasicsCase):
    def test_the_last_release_opens_a_vault_with_links(self):
        import io
        import tarfile
        import tempfile
        from test_engine import REPO
        raw = subprocess.run(["git", "archive", "v0.7.0", "System"], cwd=REPO, capture_output=True)
        if raw.returncode:
            self.skipTest("needs the release tags")
        self.link()
        with tempfile.TemporaryDirectory() as old:
            with tarfile.open(fileobj=io.BytesIO(raw.stdout)) as t:
                t.extractall(old)
            code = ("import sys, json; sys.path.insert(0, {!r}); import vault; vault.ROOT = __import__('pathlib').Path('.').resolve(); import lacuna\n"
                    "lacuna.ROOT = vault.ROOT; lacuna.CONFIG, lacuna.MISSES, lacuna.EXAMS = [vault.ROOT / 'System' / n for n in ('config.json', 'misses.csv', 'exams.csv')]\n"
                    "cfg = lacuna.load_cfg(); R = lacuna.read(cfg); print(json.dumps([[(c['slug'], c['status'], round(c['score'], 6)) for c in lacuna.concepts(cfg, R.misses, R.results, R.seen)], R.errors]))")
            got = [json.loads(subprocess.run([sys.executable, "-c", code.format(where)], cwd=self.v.dir, env=dict(os.environ, LACUNA_TODAY=TODAY), capture_output=True, text=True, check=True).stdout)
                   for where in (old + "/System", str(self.v.dir / "System"))]
        self.assertEqual(got[0], got[1])
        self.assertEqual(got[0][1], [])


del RecordCase, BasicsCase                               # so they aren't collected again here

if __name__ == "__main__":
    unittest.main()
