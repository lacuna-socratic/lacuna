#!/usr/bin/env python3
"""The one way answers, exam results and topic decisions are saved. Checks each one first, then rebuilds the Dashboard.

  python3 System/record.py <<'JSON'
  {"action": "answer", "subject": "psych", "topic": "lithium-toxicity", "result": "WRONG", "sure": "sure",
   "question": "Tremor and confusion on lithium after starting an ACE inhibitor: first step?",
   "answer": "their whole answer, word for word", "why": "Treated the tremor. The level comes first",
   "note": "Sources/Psychiatry/Lithium.md:14", "graded_by": "the AI's name",
   "system": "behavioral", "picked": "propranolol → lithium level", "rule": "Tremor plus confusion on lithium: check the level", "reason": "wrong-branch"}
  JSON

It reads one entry or a list of them, and prints what happened as JSON. A file works too: python3 System/record.py FILE.
Text is all it needs, so quotes and symbols in an answer are safe. Leave out what you don't know; it says what's missing.

  answer   result CORRECT, GUESSED, HINT or WRONG. "follow_up": true for a second question on the same point: kept, not scored.
           Always: subject, topic, result, question, answer, why, note, graded_by; sure if the settings ask for it.
           Also, on a new topic: system, rule, also_called (2 or 3 other names for it). On a topic's first miss: system, picked, rule, reason.
           result GAP: topic is every name you searched for, split by " | ".
  topic    {"new": code, "same_as": code} or {"new": code, "same_as": null}. Settles whether a new topic is one that's already there.
           "different_from": code, with "same_as": null, for one older code in particular.
  builds_on  {"topic": basic, "system", "rule", "supports": [codes]}: a basic that 2 or more of their open topics rest on.
           {"topic": basic, "no": true}: the student doesn't want it. {"looked": system}: looked, and there's nothing to suggest.
  topics   lists the new topics still to settle, with the closest ones.
  fix      {"topic": code, "result": the right grade}, plus "id" for an older answer. "result": "VOID" takes an answer back.
           The first line stays in the log; the correction is added under it.
  exam     a practice exam, quiz or real score: subject, exam, date, kind (form, quiz or real), score, timed, looked_up, conditions,
           habit, file (the one in Inbox or Sources they came from, once everything in it is saved), misses [{q, system, topic, picked, rule, reason, reason_by, also_called}], right [codes]. All of it is saved, or none.
  habit    {"text": "the one habit to change next time"}

Any other program can call save() with the same entries and gets the same answers back, so every AI follows the same rules.
"""
import collections, contextlib, csv, datetime as dt, hashlib, io, json, math, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import basics, lacuna, organize, vault  # noqa: E402

LOG_HEAD = "# Session {date} {subject}\n\nwhere: {where}\n\n"
TOPICS_HEAD = ("# Topic names\n\nWhich new topics are the same as one you already had. Lacuna reads the last line about each topic, "
               "so a join can be undone. Nothing in your logs is changed.\n\n")
BASICS_HEAD = ("# Missing Link\n\nBasics that several of your open topics rest on. Lacuna reads the last line about each one. "
               "Nothing in your logs or scores is changed.\n\n")
CLOSEST = 8                          # how many topics a new one is compared with, by code and rule
MORE = 60                            # and how many others in its system, by code only
QUESTION_LIMIT = 400                 # the tutor's question is kept short; the student's answer is kept whole
SCORED = lacuna.GRADES
# Weight of a miss: how much it says about the real exam.
WEIGHTS = {"real": "1.5", "timed": "1.0", "untimed": "0.6"}


# ---------------------------------------------------------------- text

flat, code_of = lacuna.flat, lacuna.code_of


def bar(x):
    """Text for a field of a log line, where " | " separates the fields."""
    return flat(x).replace("|", "/")


def number_of(q):
    """A question's number, however it was written: 4, "Q4", "4.0" and "Question 4" are one, and "B2 Q4" is another."""
    parts = re.findall(r"\d+|[^\W\d_]+", re.sub(r"(?<=\d)\.0+$", "", flat(q).lower()))
    return "-".join({"block": "b"}.get(x, x) for x in parts if x not in ("q", "question", "no"))


def unknown(a, known):
    return [flat(k) for k in a if k not in known.split()]


def yes_no(x):
    """True or False when that's clearly what was sent, else None: "yes, two questions" mustn't pass for a no."""
    x = flat(x).lower()
    return True if x in ("true", "yes", "y", "1") else False if x in ("false", "no", "n", "0") else None


def flag(a, field):
    """A yes-or-no field that may be left out, which means no."""
    if not flat(a.get(field)):
        return False
    got = yes_no(a[field])
    if got is None:
        raise NotSaved(unclear(field, a[field]))
    return got


def unclear(field, x):
    return f"{field} must be true or false, not '{flat(x)[:60]}'"


def lines_in(text):
    return len(text.splitlines())


# ---------------------------------------------------------------- which topics are alike

SMALL = set("the a an and or of to in on for with before it is if first any that by can cause causes no not than then from at under "
            "over after give start when who don t s vs".split())


def marks(*texts):
    """The words and three-letter pieces of a topic's code and rule."""
    ws = [re.sub(r"(ies|es|s)$", "", w) if len(w) > 4 else w
          for w in re.findall(r"\w+", " ".join(texts).replace("-", " ").lower()) if w not in SMALL]
    return {f" {w} " for w in ws} | {f" {w} "[i:i + 3] for w in ws for i in range(len(w))}


def closest(code, rule, rules, n=CLOSEST, also=None):
    """The topics most like this one, nearest first. Rare words count for more. Nothing here decides that two are the
    same: a renamed topic and a new one can score alike, so the AI compares what each one tests. `also` holds the other
    names topics were given: two tutors rarely word a topic alike, but both know what the textbook calls it."""
    also = also or {}
    known = {k: marks(k, v, *also.get(k, [])) for k, v in rules.items() if k != code}
    share = collections.Counter(m for s in known.values() for m in s)

    def size(s):
        return math.sqrt(sum(worth(m) for m in s)) or 1.0

    def worth(m):
        return math.log(1 + len(known) / max(1, share[m])) ** 2

    mine = marks(code, rule, *also.get(code, []))
    ranked = sorted(((sum(worth(m) for m in mine & s) / (size(mine) * size(s)), k) for k, s in known.items()), key=lambda x: (-x[0], x[1]))
    return [k for score, k in ranked[:n] if score > 0]


def rules_of(R):
    """{topic code: what it tests}, for every topic in the record."""
    out = {k: v["rule"] for k, v in R.seen.items()}
    for r in R.misses:
        out[r["concept"]] = (out.get(r["concept"], "") + " " + r["rule"]).strip()
    return out


def offer(code, names, rules, systems):
    """What to compare a new topic with, for the AI to answer same or different: the closest, and the names of the rest
    in its system, because two people can word one topic with no word in common."""
    others = [k for k, s in systems.items() if s == systems.get(code) and k != code and k not in names and k in rules][:MORE]
    return dict(new=code, closest=[dict(topic=k, tests=rules.get(k, "")[:160]) for k in names], **(dict(also_there=others) if others else {}))


def systems_of(R):
    """{topic code: its system}, the latest topics last."""
    return {**{r["concept"]: r["system"] for r in R.misses}, **{k: v["system"] for k, v in R.seen.items()}}


def unsettled(R, rules):
    """New topics nobody has compared yet, with the ones offered."""
    codes = {r["code"] for r in R.misses} | R.known
    return [offer(c, [k for k in names if k in rules], rules, systems_of(R)) for c, names in R.waiting.items() if c in codes]


# ---------------------------------------------------------------- writing

class NotSaved(Exception):
    """Why an entry wasn't saved: one line for each problem."""

    def __init__(self, *problems):
        super().__init__("; ".join(problems))
        self.problems = list(problems)


class Unread(Exception):
    """A row was written, but isn't there when the file is read again."""


def append(path, text, head=""):
    """Add text to the end of a file, all or nothing: if the disk fills up partway, the file goes back to what it was."""
    path.parent.mkdir(exist_ok=True)
    new = not path.exists()
    size = 0 if new else path.stat().st_size
    if new:
        text = head + text
    elif size:
        with open(path, "rb") as f:
            f.seek(-1, 2)
            if f.read(1) not in (b"\n", b"\r"):
                text = "\n" + text
    data = text.encode("utf8")
    f = open(path, "ab")
    try:
        f.write(data)
        f.close()
    except OSError:
        with contextlib.suppress(OSError):
            f.close()
        with contextlib.suppress(OSError):
            if new:
                path.unlink()
            else:
                with open(path, "rb+") as g:
                    g.truncate(size)
        raise


def same_day_log(subject, day, kind=""):
    """Today's log for a subject. "im" and "Internal Medicine" are one subject, so they share the log already started."""
    name = " ".join(flat(subject).split())
    subs, base = organize.subjects(), lacuna.ROOT / "Sessions"
    path = base / f"{day} {organize.safe_name(name)}{kind}.md"
    if path.exists():
        return path
    meant = organize.same_subject(name, subs)
    for p in sorted(base.glob(f"{day} *.md")) if meant else []:
        typed = p.stem[len(day) + 1:]
        if typed.endswith(" form") == bool(kind) and organize.same_subject(typed[:-len(kind)] if kind else typed, subs) == meant:
            return p
    return path


def write_log(subject, text, day=None, kind="", where="AI tutor"):
    """Add lines to a session log. Returns (the file, the number of the first line added)."""
    day = day or lacuna.today().isoformat()
    path = same_day_log(subject, day, kind)
    head = LOG_HEAD.format(date=day, subject=flat(subject) + kind, where=where)
    before = lacuna.read_text(path) if path.exists() else head
    append(path, text, head)
    return path, lines_in(before or "") + 1


def add_topic_line(line):
    append(lacuna.ROOT / lacuna.TOPICS, line + "\n", TOPICS_HEAD)


def names_given(a):
    """The other names sent for a topic, as a list or as text."""
    x = a.get("also_called")
    x = x if isinstance(x, list) else re.split(r"[,|]", flat(x))
    return list(dict.fromkeys(y for y in (bar(n).replace(",", " ") for n in x) if y))[:6]


def keep_names(code, a, R):
    """Note a topic's other names, so it's found when it comes back under one of them."""
    old = R.also.get(code, [])                          # "ROSC" is worth noting after "rosc": the pages copy its capitals
    new = [x for x in names_given(a) if x.lower() not in (y.lower() for y in old) or (x not in old and re.search(r"[A-Z]\w*[A-Z]", x))]
    if new:
        with contextlib.suppress(OSError):               # only a help in finding topics: never report the answer as lost over this
            add_topic_line(f"- ALSO | {code} | {', '.join(new)}")
        R.also.setdefault(code, []).extend(new)


def ask_about(code, R, rules, system):
    """Note that a new topic hasn't been compared yet, and return the topics to compare it with. A linked basic was compared when it was linked."""
    if code in R.basics:
        return None
    names, systems = closest(code, rules.get(code, ""), rules, also=R.also), dict(systems_of(R), **{code: system})
    ask = offer(code, names, rules, systems)
    if not names and "also_there" not in ask:
        return None
    with contextlib.suppress(OSError):                   # the answer itself is saved: never report it as lost over this
        add_topic_line(f"- ASK | {code} | {', '.join(names)}")
    return ask


# ---------------------------------------------------------------- one entry at a time

def details(a):
    """The lines kept under an answer. Older versions of Lacuna skip them."""
    note, warn = flat(a.get("note")), ""
    if note.lower() in ("none", "no", "not found", "not in notes", "not in your notes"):
        note = "not in your notes"
    elif note:
        note = note.replace("\\", "/")
        root = lacuna.ROOT.as_posix().rstrip("/") + "/"
        note = note.replace(root, "")                    # never keep where the vault is on this computer
        if re.match(r"([A-Za-z]:)?/|~", note):
            note = note.rsplit("/", 1)[-1]
        if not lacuna.cited(note):
            warn = f"note: '{note}' isn't a passage in Sources/. Give the file:line that find.py printed, or \"none\""
    question = flat(a.get("question"))
    if len(question) > QUESTION_LIMIT:                   # a mark made from the whole text keeps two that start alike apart
        question = f"{question[:QUESTION_LIMIT].rstrip()}… #{hashlib.sha256(question.encode('utf8')).hexdigest()[:8]}"
    kept = (("Q", question), ("Said", flat(a.get("answer"))), ("Why", flat(a.get("why"))), ("Note", note), ("Graded by", flat(a.get("graded_by"))))
    return "".join(f"  {label}: {text}\n" for label, text in kept if text), question, warn


def system_of(x, cfg):
    """A system's code, from its code or its name."""
    x = flat(x)
    return next((k for k, v in cfg["systems"].items() if x.lower() in (k.lower(), str(v[0]).lower())), x)


def result_line(cfg, R, a, topic, result):
    """The log line for one graded answer, or NotSaved with what's missing. A miss on a topic with no miss yet starts it."""
    missed = {r["concept"] for r in R.misses}
    first = R.seen.get(topic) or R.basics.get(topic, {})     # a linked basic's system and rule are known already
    get = {k: bar(a.get(k)) for k in ("subject", "picked", "rule", "reason", "detail")}
    system = system_of(a.get("system") or first.get("system"), cfg)
    subject, rule = get["subject"] or first.get("subject", ""), get["rule"] or first.get("rule", "")
    sure = flat(a.get("sure")).lower()
    sure = {"true": "sure", "yes": "sure", "false": "unsure", "no": "unsure", "not sure": "unsure"}.get(sure, sure)
    problems = []
    if sure and sure not in lacuna.CONF:
        problems.append("sure must be \"sure\" or \"unsure\"")
    if not lacuna.CODE.match(topic):
        problems.append(f"topic '{topic}' must be a short code in plain letters, lowercase-with-dashes")
    if topic in missed or (topic not in R.known and not R.ledger_ok and not get["rule"]):
        fields = [result, topic, get["detail"] or (f"picked {get['picked']}" if get["picked"] and result == "WRONG" else "")]
    else:
        need = {"subject": subject, "system": system, "rule": rule}
        if result == "WRONG":
            need.update(picked=get["picked"], reason=get["reason"])
        gone = [k for k, v in need.items() if not v]
        if gone:
            like = closest(topic, " ".join(get.values()), rules_of(R), 5, {**R.also, topic: names_given(a)}) if topic not in R.known else []
            why = "hasn't been missed before" if topic in R.known else "is a new topic"
            problems.append(f"'{topic}' {why}, so this also needs: {', '.join(gone)}."
                            + (f" Or use the code of one that's already there: {', '.join(like)}" if like else ""))
        fields = (["NEW", subject, system, topic, get["picked"], rule, get["reason"]] if result == "WRONG"
                  else ["SEEN", subject, system, topic, result, rule])
    line = "- " + " | ".join([f for f in fields if f] + ([sure] if sure in lacuna.CONF else []))
    if not problems:
        got = lacuna.parse_result(line, cfg["systems"])
        if got is None or got[0] is None:
            problems.append(got[1] if got else f"can't read '{line}'")
    if problems:
        raise NotSaved(*problems)
    return line


def answer(cfg, R, a):
    """Save one graded answer. Every one gets a line, right or wrong, on a topic that's there or new."""
    result = flat(a.get("result")).upper()
    for k in ("followup", "follow-up", "followUp"):
        if k in a:
            a = dict(a, follow_up=a[k])
    follow = flag(a, "follow_up") or result == "FOLLOW-UP"
    if result == "GAP":
        return gap(cfg, R, a)
    if result == "NEW":
        result = "WRONG"
    if result not in SCORED:
        raise NotSaved(f"result must be one of: {', '.join(SCORED)} (or GAP), not '{result}'")
    typed = code_of(a.get("topic"))
    topic = lacuna.one_name(typed, R.same)
    kept, question, warn = details(a)
    said, today = flat(a.get("answer")), lacuna.today()
    if question and said:                                # the same answer sent twice counts once
        for p, day, entries in R.logs:
            for e in entries if day == today else []:
                f = e["f"]
                if (e["q"], e["said"], f.get("concept")) == (question, said, topic) and (e["kind"] == "FOLLOW-UP") == follow:
                    was = "WRONG" if e["kind"] == "NEW" else f.get("kind", e["kind"])
                    here = f"{lacuna.log_name(p)}:{e['n']}"
                    if was == result:
                        return dict(saved=True, already=True, id=here)
                    raise NotSaved(f"this answer is already saved as {was} ({here}). To change the grade, use action \"fix\"")
    missing = [k for k in ("question", "answer", "why", "note", "graded_by") if not flat(a.get(k))]
    if cfg.get("ask_confidence", True) and not flat(a.get("sure")) and result in ("CORRECT", "WRONG") and not follow:
        missing.insert(0, "sure")
    new = topic not in R.known
    if follow:
        if not lacuna.CODE.match(topic):
            raise NotSaved(f"topic '{topic}' must be a short code in plain letters, lowercase-with-dashes")
        line = " | ".join(x for x in ("- FOLLOW-UP", topic, result, bar(a.get("detail") or a.get("picked"))) if x)
        if new:
            warn = "; ".join(x for x in (warn, f"topic: '{topic}' isn't a topic yet. If that's a slip, take this back with action \"fix\", result VOID, and send it under the right code") if x)
        new = False
    else:
        line = result_line(cfg, R, a, topic, result)
        new = new and line.startswith(("- NEW", "- SEEN"))
    subject = flat(a.get("subject")) or R.seen.get(topic, {}).get("subject") or next((r["subject"] for r in R.misses if r["concept"] == topic), "")
    if not subject:
        raise NotSaved("subject is missing")
    path, n = write_log(subject, f"{line}\n{kept}")
    if new and not names_given(a) and topic not in R.also:
        missing.append("also_called")
    out = dict(saved=True, id=f"{lacuna.log_name(path)}:{n}", topic=topic)
    if topic != typed:
        out["note"] = f"{typed} was joined to {topic}, so it's saved there"
    if missing:
        out["missing"] = missing
    keep_names(topic, a, R)
    odd = unknown(a, "action subject topic result question answer why note graded_by sure system picked rule reason detail also_called follow_up followup follow-up followUp")
    if odd:
        out["ignored"] = f"unknown field(s): {', '.join(odd)}"
    if warn:
        out["check"] = warn
    if new:
        rules = dict(rules_of(R), **{topic: bar(a.get("rule"))})
        ask = ask_about(topic, R, rules, line.split(" | ")[2])
        if ask:
            out["same_or_different"] = ask
    return out


def gap(cfg, R, a):
    names = " | ".join(x for x in map(flat, str(a.get("topic") or "").split("|")) if x)
    if not names or not flat(a.get("subject")):
        raise NotSaved("a GAP needs subject, and topic: what the notes don't cover")
    line = f"- GAP | {names}"
    today = lacuna.today()
    if any(g["d"] == today and g["topic"].lower() == names.lower() for g in R.gaps):
        return dict(saved=True, already=True)
    path, n = write_log(a["subject"], line + "\n")
    return dict(saved=True, id=f"{lacuna.log_name(path)}:{n}")


def topic(cfg, R, a):
    """Settle one topic: the same as an older one, or different. The student's logs aren't touched."""
    new, old = code_of(a.get("new") or a.get("topic")), code_of(a.get("same_as"))
    codes = {r["code"] for r in R.misses} | R.known
    if new not in codes:
        raise NotSaved(f"'{new}' isn't a topic")
    if not old or old in ("none", "null", "different"):
        before = R.same.get(new, "")
        apart = dict.fromkeys(x for x in [code_of(a.get("different_from")), before, *R.waiting.get(new, [])] if x and x != new and x in codes)
        add_topic_line(f"- DIFFERENT | {new} | {', '.join(apart)}".rstrip(" |"))
        return dict(saved=True, topic=new, **(dict(note=f"{new} is separate from {before} again") if before else {}))
    if old not in codes:
        raise NotSaved(f"'{old}' isn't a topic")
    end = lacuna.one_name(old, R.same)
    if end == new:
        raise NotSaved(f"'{old}' and '{new}' are the same topic already" if old != new else "that's the same code twice")
    if R.same.get(new) != end:
        add_topic_line(f"- SAME | {new} | {end}")
    return dict(saved=True, topic=end, note=f"{new} now counts as {end}. Use {end} from now on")


def builds_on(cfg, R, a):
    """Missing Link: link a basic to the open topics that rest on it, note that the student said no to one, or note that a
    system was looked through and nothing was found."""
    day, path = lacuna.today(), lacuna.ROOT / basics.FILE

    def looked(systems):
        return "".join(f"- LOOKED | {day} | {s}\n" for s in systems if R.looked.get(s) != day)

    if flat(a.get("looked")):
        system = system_of(a["looked"], cfg)
        if system not in cfg["systems"]:
            raise NotSaved(f"unknown system '{system}' (use one of: {', '.join(cfg['systems'])})")
        if not looked([system]):
            return dict(saved=True, already=True)
        append(path, looked([system]), BASICS_HEAD)
        return dict(saved=True)
    code = lacuna.one_name(code_of(a.get("topic")), R.same)
    old = R.basics.get(code)
    if flag(a, "no"):
        if not old:
            raise NotSaved(f"'{code}' isn't linked to anything, so there's nothing to say no to")
        if old["no"]:
            return dict(saved=True, already=True)
        append(path, f"- NO | {code}\n", BASICS_HEAD)
        return dict(saved=True, topic=code, note="It won't be suggested again")
    sent = a.get("supports") or []
    sent = sent.split(",") if isinstance(sent, str) else sent if isinstance(sent, list) else []
    sent = list(dict.fromkeys(lacuna.one_name(code_of(x), R.same) for x in sent if code_of(x)))        # one that's missing or mistyped is refused below
    supports = list(dict.fromkeys([*(old["supports"] if old else []), *sent]))
    system, rule = system_of(a.get("system") or (old or {}).get("system"), cfg), bar(a.get("rule")) or (old or {}).get("rule", "")
    every = {c["slug"]: c["status"] for c in lacuna.concepts(cfg, R.misses, R.results, R.seen)}
    problems = []
    if not lacuna.CODE.match(code):
        problems.append(f"topic '{code}' must be a short code in plain letters, lowercase-with-dashes")
    if old and old["no"]:
        problems.append(f"the student said no to '{code}'. If they changed their mind, take the NO line about it out of {basics.FILE}")
    if every.get(code, "Open") not in basics.OPEN:
        problems.append(f"they already get '{code}' right cold, so it isn't what's missing")
    if system not in cfg["systems"]:
        problems.append(f"unknown system '{system}' (use one of: {', '.join(cfg['systems'])})")
    if not rule or len(rule) > QUESTION_LIMIT:
        problems.append("rule is " + ("too long" if rule else "missing") + ": one line on what the basic says")
    if len(supports) < 2:
        problems.append("supports needs at least 2 of their open topics")
    if basics.rests_on_itself(code, supports, R.basics):
        problems.append(f"'{code}' would rest on itself")
    for x in sent:
        if not lacuna.CODE.match(x):
            problems.append(f"'{x}' must be a short code in plain letters, lowercase-with-dashes")
        elif x != code and x not in every:
            problems.append(f"'{x}' isn't a topic")
        elif x != code and every[x] not in basics.OPEN and x not in (old or {}).get("supports", []):
            problems.append(f"{x} is {every[x].lower()}, and only open topics can be linked")
    if problems:
        raise NotSaved(*problems)
    if old and (old["system"], old["rule"], old["supports"]) == (system, rule, supports):
        return dict(saved=True, already=True, topic=code)
    near = dict.fromkeys([system, *(s for x, s in systems_of(R).items() if x in sent)])
    append(path, f"- BUILDS-ON | {code} | {system} | {rule} | {', '.join(supports)}\n" + looked(near), BASICS_HEAD)
    keep_names(code, a, R)
    out = dict(saved=True, topic=code)
    if code in every:
        return dict(out, note="They've missed this already, so its path is on the Dashboard now")
    rules = rules_of(R)
    names = [k for k in closest(code, rule, rules, 4 + len(supports), R.also) if k not in supports][:4]
    if names:
        out["closest"] = [dict(topic=k, tests=rules[k][:160], status=every.get(k, "").lower()) for k in names]
        out["check"] = f"If one of these is the same basic under another name, send no: true for {code} and use that one"
    out["next"] = "Ask it cold, one question, before saying what rests on it"
    return out


def topics(cfg, R, a):
    return dict(saved=True, still_to_settle=unsettled(R, rules_of(R)))


def fix(cfg, R, a):
    """Correct the grade of a saved answer. The first line stays; a FIX line under it says what it should be."""
    code, result = lacuna.one_name(code_of(a.get("topic")), R.same), flat(a.get("result")).upper()
    if result not in (*SCORED, "VOID"):
        raise NotSaved(f"result must be the right grade ({', '.join(SCORED)}), or VOID to take the answer back")
    want, found, follow = flat(a.get("id")), [], flag(a, "follow_up")
    for p, day, entries in R.logs:
        for e in entries:
            mine = want == f"{lacuna.log_name(p)}:{e['n']}" if want else (e["kind"] == "FOLLOW-UP") == follow
            if e["f"].get("concept") == code and e["kind"] != "FORM-OK" and mine:
                found.append((day, p, e))
    if not found:
        raise NotSaved(f"no saved answer on '{code}'" + (f" with id {want}" if want else ""))
    last = max(day for day, _, _ in found)
    ends = {p: max(e["n"] for d, q, e in found if q == p and d == last) for d, p, _ in found if d == last}
    if len(ends) > 1:                                    # two logs that day, and nothing says which answer came last
        raise NotSaved(f"'{code}' has answers in more than one log that day. Send the \"id\" of the one to correct: "
                       + "; ".join(f"{lacuna.log_name(p)}:{n}" for p, n in sorted(ends.items())))
    _, path, e = max(found, key=lambda x: (x[0], x[1].stat().st_mtime, x[2]["n"]))
    old = e["f"]
    if e["kind"] == "FOLLOW-UP" and result != "VOID":
        line = " | ".join(x for x in ("FOLLOW-UP", e["code"], result, old["note"]) if x)
    else:
        # As if this answer had never been given, so that a topic it started is started again by the corrected one. This goes
        # by the code in the log, not the topic it was joined to, because a join can be undone later.
        own = e["code"]
        rest = lacuna.Record()
        rest.ledger_ok, rest.basics = R.ledger_ok, R.basics
        rest.misses = [dict(r, concept=own) for r in R.misses if r["code"] == own and r["id"] != f"{lacuna.log_name(path)}-{e['n']}"]
        others = [x for _, _, es in R.logs for x in es if x is not e and x.get("code") == own]
        rest.seen = {own: R.seen.get(code, {})} if any(x["kind"] == "SEEN" for x in others) else {}
        rest.known = {r["concept"] for r in rest.misses} | set(rest.seen)
        if result == "VOID":
            if own not in rest.known and any(x["kind"] not in ("FOLLOW-UP", "GAP") for x in others):
                raise NotSaved(f"later answers on '{code}' depend on this one. Give the right grade instead of VOID")
            line = f"VOID | {own}"
        else:
            asked = dict(old, **{k: v for k, v in a.items() if v not in (None, "")})
            asked.setdefault("picked", old.get("picked_to_answer", ""))
            asked.setdefault("reason", old.get("error", ""))
            asked["sure"] = a.get("sure") or old.get("conf")
            asked["detail"] = a.get("detail") or ""
            line = result_line(cfg, rest, asked, own, result)[2:]
    later = ""
    if e["kind"] == "NEW" and not line.startswith(("NEW", "VOID", "WRONG")) and own not in {r["concept"] for r in rest.misses}:
        # That answer held the topic's first miss. If a later one was wrong, it becomes the first miss.
        day_, p_, x_ = min(((d, p, x) for d, p, x in ((day, p, x) for p, day, es in R.logs for x in es)
                            if x["kind"] == "WRONG" and x.get("code") == own), key=lambda y: (y[0], str(y[1]), y[2]["n"]), default=(None, None, None))
        if x_:
            what = re.sub(r"^picked ", "", bar(x_["f"].get("note"))) or "?"
            miss = " | ".join(x for x in ("NEW", old["subject"], old["system"], own, what, bar(old["rule"]), old["error"], x_["f"].get("conf")) if x)
            later = (p_, f"- FIX | {x_['n']} | {miss}\n")
    text = f"- FIX | {e['n']} | {line}\n" + (f"  Why: {flat(a.get('why'))}\n" if flat(a.get("why")) else "")
    before = lines_in(lacuna.read_text(path) or "")
    if later and later[0] == path:
        text += later[1]
    elif later:
        append(*later)
    append(path, text)
    return dict(saved=True, id=f"{lacuna.log_name(path)}:{e['n']}", topic=code, note=f"corrected on line {before + 1}; the first line stays")


def habit(cfg, R, a):
    text = flat(a.get("text") or a.get("habit"))
    logs = [p for p, day, _ in R.logs if day == lacuna.today() and p.parent.name == "Sessions"]
    if a.get("subject"):
        logs = [p for p in logs if p == same_day_log(a["subject"], lacuna.today().isoformat())] or logs
    if not text or not logs:
        raise NotSaved("text is missing" if not text else "no answers are saved today, so there's no log to add it to")
    append(max(logs, key=lambda p: p.stat().st_mtime), f"\nHabit to change next time: {text}\n")
    return dict(saved=True)


# ---------------------------------------------------------------- practice exams

def write_rows(path, fields, rows, columns, saved_as):
    """Add rows to misses.csv or exams.csv, in the file's own column order. A file Excel saved another way is turned back
    into plain UTF-8 first, with a copy of it kept in Archive/."""
    if not columns:
        columns = fields
        append(path, ",".join(fields) + "\r\n")
    elif saved_as[0] not in ("utf8", "utf-8-sig") or saved_as[1] != "," or lacuna.turned(lacuna.read_csv(path)[0]):
        old, _, _, _ = lacuna.read_csv(path)
        lacuna.slash_dates(old)                          # written back as YYYY-MM-DD, so they can't become unclear later
        copy = lacuna.ROOT / "Archive" / path.name
        n = 1
        while copy.exists():
            n += 1
            copy = copy.with_name(f"{path.stem} {n}{path.suffix}")
        copy.parent.mkdir(exist_ok=True)
        copy.write_bytes(path.read_bytes())
        organize.write_rows(path, columns, [{k: r.get(k) or "" for k in columns} for r in old])
    out = io.StringIO()
    csv.DictWriter(out, columns, restval="").writerows(rows)
    append(path, out.getvalue())


def exam(cfg, R, a):
    """Save a practice exam, quiz or real score: the score, every miss, and what was right that had been missed before.
    Everything is checked first. If anything is wrong, nothing is saved."""
    name, subject, kind = flat(a.get("exam") or a.get("source")), flat(a.get("subject")), flat(a.get("kind") or "form").lower()
    misses, right, problems, notes = a.get("misses") or [], a.get("right") or [], [], []
    if not isinstance(misses, list) or not isinstance(right, list) or not all(isinstance(m, dict) for m in misses):
        raise NotSaved("misses must be a list of entries, and right a list of topic codes")
    problems += [f"{k} is missing" for k, v in (("subject", subject), ("exam", name)) if not v]
    if kind not in ("form", "quiz", "real"):
        problems.append("kind must be form, quiz or real")
    day = lacuna.parse_date(flat(a.get("date")))
    if not day:
        problems.append("date must be the day they took it, as YYYY-MM-DD")
    elif dt.date.fromisoformat(day) > max(lacuna.today(), dt.date.today()):
        problems.append(f"date {day} is in the future")
    how = {k: a.get(k) for k in ("timed", "looked_up")}
    if kind != "real" and not all(flat(x) for x in how.values()):
        problems.append("say whether it was timed and whether they looked anything up (timed, looked_up: true or false). If they haven't said, ask")
    problems += [unclear(k, x) + (". Anything looked up, even once, is true" if k == "looked_up" else "") + ". Put the details in conditions" for k, x in how.items() if flat(x) and yes_no(x) is None]
    timed, looked = bool(yes_no(how["timed"])) or kind == "real", bool(yes_no(how["looked_up"]))
    score = flat(a.get("score")).rstrip("%")
    if score:
        try:
            if not math.isfinite(float(score)):
                raise ValueError
        except ValueError:
            problems.append(f"score '{score}' must be a plain number. 18 of 25 is 72")
    known = "action subject exam source date kind score timed looked_up conditions habit misses right file"
    problems += [f"unknown field '{k}' (use {', '.join(known.split())})" for k in unknown(a, known)]
    misses = [dict({k: v for k, v in m.items() if k != "picked_to_answer"}, picked=m.get("picked") or m.get("picked_to_answer")) for m in misses]
    known = "q system topic picked rule reason reason_by also_called"
    problems += [f"miss {i}: unknown field '{k}' (use {', '.join(known.split())})" for i, m in enumerate(misses, 1) for k in unknown(m, known)]
    for file, dates in (("misses.csv", R.unclear), ("exams.csv", R.exams_unclear)):
        if dates:
            problems.append(f"{file} has dates that could be read two ways, such as '{dates[0]}'. Ask the student which it is and write them as YYYY-MM-DD first")
    if R.saved_as is None or R.exams_saved_as is None:
        problems.append("misses.csv or exams.csv can't be opened. Close it in any other program, then try again")
    for file, fields, there in (("misses.csv", lacuna.MISS_FIELDS, R.columns), ("exams.csv", lacuna.EXAM_FIELDS, R.exam_columns)):
        gone = [c for c in fields if c not in there] if there else []
        if gone:
            problems.append(f"{file} has lost the column(s) {', '.join(gone)}. Put them back in its first line")
    if problems:
        raise NotSaved(*problems)

    weight = WEIGHTS["real" if kind == "real" else "timed" if timed and not looked else "untimed"]
    ids = {r["id"] for r in R.misses}
    alike = {}

    def same_exam(r, called):
        """A row of this exam: its name, its day and its subject. Two subjects can each have a "Quiz 1" on one day."""
        if flat(called).lower() != name.lower() or r["d"].isoformat() != day:
            return False
        theirs = flat(r.get("subject"))
        if theirs not in alike:
            alike[theirs] = not theirs or organize.one_subject(theirs, subject)
        return alike[theirs]

    there = [r for r in R.misses if same_exam(r, r["source"])]
    numbered, sent = {number_of(r["q"]): r["concept"] for r in there if r["q"]}, {}

    def kept_before(n, code, rule):
        """Saved already? The same number and topic, or the same topic and rule under a number that only differs by its block."""
        return any(r["concept"] == code and (n and n == number_of(r["q"]) or r["rule"].strip().lower() == rule.lower()
                   and (not n or not r["q"] or re.findall(r"\d+", n)[-1:] == re.findall(r"\d+", r["q"])[-1:])) for r in there)

    slug = re.sub(r"[\W_]+", "-", name.lower()).strip("-") or "exam"
    rows, new, twice, rules = [], [], 0, rules_of(R)
    for i, m in enumerate(misses, 1):
        code, q = code_of(m.get("topic")), bar(m.get("q"))
        code, where = lacuna.one_name(code, R.same), f"miss {i}" + (f" (Q{q})" if q else "")
        system, reason, rule = system_of(m.get("system"), cfg), flat(m.get("reason")).lower(), flat(m.get("rule"))
        if not lacuna.CODE.match(code):
            problems.append(f"{where}: topic '{code}' must be a code, lowercase-with-dashes" if code else f"{where}: topic is missing")
        if system not in cfg["systems"]:
            problems.append(f"{where}: unknown system '{system}' (use one of: {', '.join(cfg['systems'])})")
        if reason not in lacuna.ERRORS:
            problems.append(f"{where}: reason '{reason}' must be one of: {', '.join(lacuna.ERRORS)}")
        if not rule:
            problems.append(f"{where}: rule is missing: one line in your own words, never the question's text")
        if len(rule) > QUESTION_LIMIT:
            problems.append(f"{where}: rule is too long. One line in your own words, never the question's text")
        n = number_of(q)
        this = (n, code) if n else (code, rule.lower())
        if kept_before(n, code, rule) or sent.get(this) == rule:       # saved before, or the same miss listed twice
            twice += 1
            continue
        if n and (n in numbered or any(k[0] == n for k in sent)):
            problems.append(f"{where}: this exam already has a miss with that number ({numbered.get(n) or next(k[1] for k in sent if k[0] == n)}). "
                            "If the exam numbers each block from 1, send the block too, like \"B2 Q4\". If it's the same question, leave this one out")
            continue
        sent[this] = rule
        n, base = 2, f"{slug}-q{re.sub(r'[^A-Za-z0-9]+', '-', q)}" if q else f"{slug}-{code}"
        mine = base
        while mine in ids:
            mine, n = f"{base}-{n}", n + 1
        ids.add(mine)
        if code not in rules:
            new.append(code)
        rules[code] = (rules.get(code, "") + " " + rule).strip()
        rows.append(dict(id=mine, date=day, subject=subject, source=name, q=q, system=system, concept=code,
                         picked_to_answer=flat(m.get("picked")) or "?", rule=rule, error=reason,
                         error_by="student" if flat(m.get("reason_by")).lower() == "student" else "ai-draft", weight=weight))
    if problems:
        raise NotSaved(*problems)

    conditions = flat(a.get("conditions")) or ", ".join(["timed" if timed else "untimed", "looked things up" if looked else "nothing looked up"])
    before = [e for e in R.exams if same_exam(e, e.get("exam"))]
    if score and before and all(float(score) != e["s"] for e in before):
        raise NotSaved(f"{name} on {day} is already saved with a score of {before[0]['s']:g}. If that one is wrong, correct it in System/exams.csv. If this is another exam, give it a name of its own")
    wrong = {r["concept"] for r in rows} | {r["concept"] for r in there}
    good, skipped = [], []
    for c in dict.fromkeys(lacuna.one_name(code_of(x.get("topic") if isinstance(x, dict) else x), R.same) for x in right):
        (good if c in R.known and c not in wrong and not looked else skipped).append(c)
    path = same_day_log(subject, day, " form")
    there = lacuna.read_text(path) or "" if path.exists() else ""
    lines = [x for x in (f"- FORM-OK | {c} | {bar(name)}" for c in good) if x not in there.splitlines()]
    change = f"Habit to change next time: {flat(a.get('habit'))}" if flat(a.get("habit")) else ""
    log = "".join(x + "\n" for x in lines) + (f"\n{change}\n" if change and change not in there.splitlines() else "")
    out = dict(saved=True)
    kept = {p: p.read_bytes() for p in (lacuna.MISSES, lacuna.EXAMS) if p.exists()}
    try:
        if rows:
            write_rows(lacuna.MISSES, lacuna.MISS_FIELDS, rows, R.columns, R.saved_as)
        if score and not before:
            write_rows(lacuna.EXAMS, lacuna.EXAM_FIELDS, [dict(date=day, subject=subject, exam=name, kind=kind, score=score, conditions=conditions)],
                       R.exam_columns, R.exams_saved_as)
        if log:
            write_log(subject, log, day, " form", name)
        now = lacuna.read(cfg)                           # saved means it can be read back, not only that it was written
        if ({r["id"] for r in rows} - {r["id"] for r in now.misses}) or (score and not before and len(now.exams) <= len(R.exams)):
            raise Unread
    except (OSError, Unread) as e:                       # all of the exam or none of it
        for p, data in kept.items():
            if p.read_bytes() != data:
                p.write_bytes(data)
        for p in {lacuna.MISSES, lacuna.EXAMS} - set(kept):
            if p.exists():
                p.unlink()                               # this save made it
        if isinstance(e, Unread):
            if path.exists() and log:
                path.write_text(there, encoding="utf8") if there else path.unlink()
            raise NotSaved("misses.csv or exams.csv can't be read back after saving, so nothing was saved. Run lacuna.py and fix the PROBLEM it prints about that file") from None
        raise
    out.update(misses=len(rows), score=bool(score and not before))
    if good:
        out["right"] = len(lines)
    if twice or (score and before):
        notes.append(f"already saved, so left out: {twice} miss(es)" + (", the score" if score and before else ""))

    if skipped:
        notes.append(("they looked things up, so right answers don't count: " if looked else "no credit, because it was also missed on this exam or never missed before: ") + ", ".join(skipped))
    for m in misses:
        keep_names(lacuna.one_name(code_of(m.get("topic")), R.same), m, R)
    asks = [x for x in (ask_about(c, R, rules, next(r["system"] for r in rows if r["concept"] == c)) for c in dict.fromkeys(new)) if x]
    if asks:
        out["same_or_different"] = asks
    if notes:
        out["note"] = "; ".join(notes)
    if a.get("file"):
        import ingest
        try:
            wrong = ingest.settle(a["file"])
        except (OSError, ValueError) as e:               # the exam is saved: never report it as lost over this
            wrong = f"couldn't update the queue ({e.__class__.__name__})"
        if wrong:
            out["check"] = f"The exam is saved. But its file may be asked about again: {wrong}"
    return out


# ---------------------------------------------------------------- the door every AI comes in by

ACTIONS = {"answer": answer, "topic": topic, "builds_on": builds_on, "topics": topics, "fix": fix, "exam": exam, "habit": habit}


def save(entries):
    """Save one entry (a dict) or several (a list), then rebuild the Dashboard once. Returns what happened to each, in the
    same shape. Never raises for a bad entry or an unreadable file, and prints nothing."""
    many = isinstance(entries, list)
    try:
        cfg = lacuna.load_cfg_quietly()
    except lacuna.BadSettings as e:
        return refuse(entries, str(e))
    if cfg is None:
        return refuse(entries, "Lacuna isn't set up in this folder yet")
    import find
    find._cache.clear()                                  # a program that stays open must see notes changed since the last save
    out, wrote = [], False
    with vault.one_at_a_time():
        for a in entries if many else [entries]:
            try:
                if not isinstance(a, dict):
                    raise NotSaved("each entry must be a set of named fields")
                do = ACTIONS.get(flat(a.get("action") or "answer").lower())
                if do is None:
                    raise NotSaved(f"action must be one of: {', '.join(ACTIONS)}")
                got = do(cfg, lacuna.read(cfg), a)
                wrote = wrote or not got.get("already")
            except NotSaved as e:
                got = dict(saved=False, problems=e.problems)
            except OSError as e:
                got = dict(saved=False, problems=[f"the file couldn't be written ({e.strerror or e}). Is the disk full, or the file open in another program?"])
            out.append(got)
        extra = {}
        if wrote:
            said = io.StringIO()
            try:
                with contextlib.redirect_stdout(said):
                    lacuna.build(cfg)
            except Exception as e:                       # the answer is already saved: never report it as lost
                extra["dashboard"] = f"saved, but the Dashboard couldn't be rebuilt ({e}). Run: {lacuna.command()}"
            if said.getvalue().strip():
                extra["tell_the_student"] = said.getvalue().strip()
            asked = {x["new"] for g in out for x in as_list(g.get("same_or_different"))} | {x["new"] for g in out for x in g.get("still_to_settle", [])}
            R = lacuna.read(cfg)
            left = [x for x in unsettled(R, rules_of(R)) if x["new"] not in asked][:2] if R.waiting else []
            if left:
                extra["still_to_settle"] = left
        out[-1].update(extra) if out else None
    return out if many else out[0]


def as_list(x):
    return x if isinstance(x, list) else [x] if x else []


def refuse(entries, why):
    no = dict(saved=False, problems=[why])
    return [dict(no) for _ in entries] if isinstance(entries, list) else no


def main(argv):
    if argv[:1] in (["-h"], ["--help"]):
        print(__doc__)
        return 2
    path = Path(argv[0]) if argv else None
    try:
        text = path.read_text(encoding="utf-8-sig") if path else sys.stdin.read()
        entries = json.loads(text.lstrip("\ufeff"), strict=False)   # strict=False: a line break inside an answer is fine
        if not entries:
            raise ValueError("nothing to save")
    except (OSError, ValueError) as e:
        print(json.dumps(dict(saved=False, problems=[f"can't read that as JSON ({e}). Run it again with -h to see the format"]), ensure_ascii=False))
        return 1
    got = save(entries)
    print(json.dumps(got, ensure_ascii=False, indent=1))
    ok = all(g["saved"] for g in as_list(got))
    if ok and path and path.resolve() == (lacuna.ROOT / "System/.answer.json").resolve():
        path.unlink()                                    # the AI's own scratch file
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
