#!/usr/bin/env python3
"""Lacuna engine. Reads your ledger and tutoring logs, writes the Dashboard. No AI, no internet, no installs.

  python3 System/lacuna.py setup     first-run questions (runs by itself if there is no config yet)
  python3 System/lacuna.py           rebuild Dashboard.md, Weak Spots/ and System/brief.md
  python3 System/lacuna.py check     only validate the data
  python3 System/lacuna.py hello     one-line status, for an AI tool's session-start hook

With the Lacuna plugin for Claude Code, run the plugin's copy (python3 "<plugin>/System/lacuna.py" setup);
it works on the folder you're in (see System/vault.py).

You edit:       System/misses.csv  System/exams.csv  System/config.json  Sessions/*.md
It rebuilds:    Dashboard.md  Weak Spots/*.md  System/brief.md   (never hand-edit these)
"""
import collections, csv, datetime as dt, io, json, os, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vault  # noqa: E402
import basics  # noqa: E402
from vault import ROOT  # noqa: E402  the vault: this folder's parent, or with the plugin the folder you're in
CONFIG = ROOT / "System/config.json"
MISSES = ROOT / "System/misses.csv"
EXAMS = ROOT / "System/exams.csv"
MISS_FIELDS = ["id", "date", "subject", "source", "q", "system", "concept", "picked_to_answer", "rule", "error", "error_by", "weight"]
EXAM_FIELDS = ["date", "subject", "exam", "kind", "score", "conditions"]

GAPS = [0, 3, 10, 30]          # days to the next cold retest after 0, 1, 2, 3+ cold-correct answers in a row
FIXED_GAPS = [60, 120, 180]    # and to the next check of a Fixed topic, after 0, 1, 2+ checks it passed
HALF_LIFE = 180                # a miss counts half as much after this many days
STATUS_MULT = {"Didn't transfer": 1.5, "Open": 1.0, "Retesting": 0.6, "Holding": 0.3, "Fixed": 0.05}
ERRORS = {"knowledge": "Didn't know it", "misread": "Misread the stem or took the bait",
          "wrong-branch": "Right idea, wrong next step", "guideline": "Missed a number, cutoff or interval",
          "ai-override": "Was right, then switched after asking an AI"}
KINDS = ("CORRECT", "GUESSED", "HINT", "WRONG", "FORM-OK", "NEW", "GAP")
# Added in v0.7.0. Older versions skip any line that starts with a word they don't know, so a vault with these still opens there.
LATER_KINDS = ("SEEN", "FOLLOW-UP", "FIX")
GRADES = ("CORRECT", "GUESSED", "HINT", "WRONG")
LINE = re.compile(r"^\s*[-*]\s*(%s)\s*\|(.*)$" % "|".join(KINDS + LATER_KINDS))
LOOKS_LIKE = re.compile(r"^\s*[-*]?\s*(%s)\b" % "|".join(KINDS), re.I)
CONF = {"sure", "unsure"}
CODE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


command = vault.command


def scaffold():
    """With the plugin, a new vault gets Lacuna's starter files (Start Here, Tutor/, Obsidian settings) the first time."""
    if vault.HOME == ROOT:
        return []
    import shutil
    added = []
    for rel in vault.STARTER:
        src, dest = vault.HOME.joinpath(*rel.split("/")), ROOT.joinpath(*rel.split("/"))
        if src.is_file() and not dest.exists():
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest)
            added.append(rel)
    (ROOT / "System").mkdir(exist_ok=True)
    return added


RULES_MARK = "<!-- Written by Lacuna {fp}. Lacuna keeps this file current unless you change it. -->"


def short_rules():
    """The few rules a plugin vault carries itself, for an AI that opens the folder without the plugin's session note.
    The seven rules are taken from the plugin's own AGENTS.md, so there is only one copy to maintain."""
    full = (vault.HOME / "AGENTS.md").read_text(encoding="utf8")
    seven = re.search(r"^## How this vault stays simple\n.*?(?=^## )", full, re.S | re.M)
    never = re.search(r"^## Hard rules\n.*?(?=^## |\Z)", full, re.S | re.M)
    body = ("# Lacuna vault\n\nThis is a student's study vault, run by the Lacuna plugin. The plugin holds the scripts, the skills and the "
            "full rules, and gives you a note about them when a session starts (LACUNA PLUGIN FOLDER). Follow those, and run "
            "`python3 System/<name>.py` from that folder.\n\nNo such note? The plugin is off or missing. Say so, and don't edit "
            "anything in `System/`, `Weak Spots/` or the Dashboard by hand.\n\n"
            + (seven.group(0) if seven else "") + (never.group(0).rstrip() + "\n" if never else ""))
    import hashlib
    return RULES_MARK.format(fp=hashlib.sha256(body.encode("utf8")).hexdigest()[:12]) + "\n" + body


def write_rules():
    """Give a plugin vault its short AGENTS.md. One the student wrote or changed is never touched."""
    path = ROOT / "AGENTS.md"
    if vault.HOME == ROOT or (ROOT / "System/lacuna.py").exists() or not (vault.HOME / "AGENTS.md").exists():
        return
    new = short_rules()
    if path.exists():
        import hashlib
        head, _, body = path.read_text(encoding="utf8").partition("\n")
        if head != RULES_MARK.format(fp=hashlib.sha256(body.encode("utf8")).hexdigest()[:12]) or head == new.split("\n", 1)[0]:
            return
    path.write_text(new, encoding="utf8")


def today():
    v = os.environ.get("LACUNA_TODAY")
    if v:
        return dt.date.fromisoformat(v)
    return (dt.datetime.now() - dt.timedelta(hours=4)).date()   # studying past midnight is still the same study day


def nice(d):
    """Mon Jan 5, 2027, without platform-specific strftime flags."""
    return f"{d:%a %b} {d.day}, {d.year}"


def short(d):
    return f"{d:%b} {d.day}, {d.year}"


# ---------------------------------------------------------------- first-run setup

# USMLE Step 2 CK content specifications (usmle.org, checked Dec 2026). Ranges in %; "subject to change".
STEP2_SYSTEMS = {
    "ethics-safety": ["Ethics, Professionalism and Patient Safety", 10, 15],
    "renal-repro": ["Renal, Urinary and Reproductive", 7, 13],
    "cardio": ["Cardiovascular", 6, 12],
    "msk-skin": ["Musculoskeletal and Skin", 6, 12],
    "behavioral": ["Behavioral Health", 5, 10],
    "blood-immune": ["Blood and Immune", 5, 10],
    "gi": ["Gastrointestinal", 5, 10],
    "neuro": ["Nervous System and Special Senses", 5, 10],
    "respiratory": ["Respiratory", 5, 10],
    "multisystem": ["Multisystem and Infection", 4, 8],
    "endocrine": ["Endocrine", 3, 7],
    "pregnancy": ["Pregnancy, Childbirth and Postpartum", 3, 7],
    "biostats": ["Biostatistics and Epidemiology", 3, 5],
    "development": ["Human Development and Well Care", 2, 4],
}
SHELVES = {"fm": "Family Medicine", "im": "Internal Medicine", "surgery": "Surgery", "peds": "Pediatrics",
           "obgyn": "OB-GYN", "psych": "Psychiatry", "neurology": "Neurology", "em": "Emergency Medicine"}
EXAM_CHOICES = [("step2", "Step 2 CK"), ("comlex2", "COMLEX Level 2-CE"), ("shelves", "Clerkship shelf exams only"), ("other", "Something else")]
SOURCE_CHOICES = ["A question bank", "A high-yield review book or PDF", "A flashcard deck", "Practice exams (self-assessments)",
                  "Lecture or class notes", "My own notes"]
AI_CHOICES = [("claude-code", "Claude Code (recommended)"), ("claude-app", "The Claude desktop app"), ("other-ai", "Another AI (ChatGPT, Gemini, ...)"),
              ("none", "None yet. The Dashboard works, but the tutor needs an AI")]


def ask(prompt, options=None, default=None, multi=False):
    """Plain-terminal question. Options are numbered; multi accepts '1,3'. Returns a number, a list or text."""
    print()
    print(prompt)
    if options:
        for i, o in enumerate(options, 1):
            print(f"  {i}. {o}")
    hint = f"[{default}] " if default not in (None, "") else ""
    while True:
        try:
            raw = input("> " + hint).strip()
        except EOFError:
            raw = ""
        if not raw and default is not None:
            raw = str(default)
        if not options:
            return raw
        if multi and not raw:
            return []
        try:
            picks = [int(x) for x in re.split(r"[,\s]+", raw) if x]
            if picks and all(1 <= p <= len(options) for p in picks) and (multi or len(picks) == 1):
                return picks if multi else picks[0]
        except ValueError:
            pass
        print("  Type " + ("one or more numbers, like 1,3" if multi else "one number") + ".")


def parse_date(s):
    try:
        return dt.date.fromisoformat((s or "").strip()).isoformat()
    except ValueError:
        return None


def build_config(a):
    """Turn setup answers into config.json. Keys of `a`: exam, exam_name, exam_date, goal, shelves,
    shelf_dates, folders ('system' or 'subject': how notes are grouped), systems ('blueprint' or 'custom'), custom_systems, sources, ai_tool, ask_confidence,
    layers (optional extra folder names per search layer, like {"own": ["Class notes"]})."""
    exam_key = a.get("exam", "step2")
    exam_name = a.get("exam_name") or dict(EXAM_CHOICES).get(exam_key, "My exam")
    exams = []
    if exam_key != "shelves":
        d = parse_date(a.get("exam_date"))
        exams.append(dict(key=exam_key, name=exam_name, date=d, approx=d is None, goal=a.get("goal") or None))
    subjects = []
    for key in a.get("shelves", []):
        if key in SHELVES:
            subjects.append(SHELVES[key])
            d = parse_date((a.get("shelf_dates") or {}).get(key))
            exams.append(dict(key=key, name=f"{SHELVES[key]} shelf", date=d, approx=d is None, goal=None))
    if a.get("systems") == "custom" and a.get("custom_systems"):
        systems = topic_codes(a["custom_systems"])
    else:
        systems = {k: list(v) for k, v in STEP2_SYSTEMS.items()}
    # The folders notes can go in. For Step, clerkships or body systems, as the student chose; for any other exam, each
    # topic they typed. A folder is made with its first note.
    import organize
    if a.get("folders") == "system":
        subjects = []
    elif a.get("folders") == "subject" and not subjects:
        subjects = list(organize.CLERKSHIPS)
    subjects = organize.subjects({"subjects": subjects, "systems": systems})
    return {
        "version": 1,
        "created": today().isoformat(),
        "exams": exams,
        "subjects": subjects,
        "systems": systems,
        "systems_note": "Each system: [name, low %, high %] of the exam. Step 2 CK ranges come from usmle.org; for any other exam, edit them to match its published blueprint.",
        "sources_owned": a.get("sources", []),
        "ai_tool": a.get("ai_tool", "claude-code"),
        "ask_confidence": bool(a.get("ask_confidence", True)),
        "check_for_updates": a.get("check_for_updates", True),
        "layers": layers_for(a.get("layers")),
        "layers_note": "Search shows your own notes first. Each list holds folder names inside Sources/: 'own' first, 'middle' next, 'reference' last. A folder whose name, or a word in it, isn't on any list counts as 'middle'. Every note is still searched; this only changes the order.",
        "names": {},
        "acronyms": ["acs", "aki", "ckd", "copd", "ct", "dka", "dvt", "ecg", "gerd", "hcg", "hcm", "hiv", "ibd", "ivf", "mi", "mri", "mtx", "pe", "siadh", "sle", "ssri", "tia", "uti"],
    }


def topic_codes(names):
    """{code: [name, 1, 1]} for the topics the student typed. Each gets a code of its own, even when the plain-letter
    codes come out the same ("C++" and "C#") or empty (Japanese). A topic from an earlier setup keeps its code, because
    logged answers use it."""
    import organize
    systems = organize.config().get("systems")
    old = [(str(v[0]), k) for k, v in systems.items() if v] if isinstance(systems, dict) else []
    before = {re.sub(r" \(\d+\)$", "", shown): (k, shown) for shown, k in old}     # numbered below, typed without it
    before.update({shown: (k, shown) for shown, k in old})
    first = {}
    for n in names:
        if n.strip():
            first.setdefault(n.strip().lower(), n.strip())
    names = list(first.values())
    kept = [before[n] for n in names if n in before]
    codes, pages, out = {k for k, _ in kept}, {organize.safe_name(shown).lower() for _, shown in kept}, {}
    for name in names:
        if name in before:
            code, shown = before[name]
        else:
            low = name.lower()
            base = re.sub(r"[^a-z0-9]+", "-", low).strip("-") or re.sub(r"[\W_]+", "-", low).strip("-") or "topic"
            code, n = base, 2
            while code in codes:
                code, n = f"{base}-{n}", n + 1
            shown, n = name, 2                           # "C" and "C#" would share a folder and a page, so one is numbered
            while organize.safe_name(shown).lower() in pages:
                shown, n = f"{name} ({n})", n + 1
            codes.add(code)
            pages.add(organize.safe_name(shown).lower())
        out[code] = [shown, 1, 1]
    return out


def layers_for(extra=None):
    """The default folder names for each search layer, plus any the student named at setup."""
    import find
    out = {k: list(v) for k, v in find.DEFAULT_LAYERS.items()}
    for k, names in (extra or {}).items():
        if k in out:
            out[k] += [n.strip() for n in names if n.strip() and n.strip().lower() not in (x.lower() for x in out[k])]
    return out


def interactive_answers():
    print("Lacuna first-run setup: seven short questions. Press Enter to take the [default].")
    print("Nothing leaves this computer. Change any answer later in System/config.json, or run setup again.")
    a = {}
    i = ask("1. What are you studying for?", [n for _, n in EXAM_CHOICES], 1)
    a["exam"] = EXAM_CHOICES[i - 1][0]
    if a["exam"] == "other":
        a["exam_name"] = ask("   What's it called?") or "My exam"
    if a["exam"] != "shelves":
        while True:
            a["exam_date"] = ask("2. Exam date as YYYY-MM-DD (leave blank if you don't know yet):", default="")
            if not a["exam_date"] or parse_date(a["exam_date"]):
                break
            print("  That isn't a date like 2027-03-15.")
        a["goal"] = ask("   A goal score, if you have one (or leave blank):", default="")
    keys = list(SHELVES)
    picks = ask("3. Which clerkship subjects are you studying now? Pick any, or press Enter to skip.", [SHELVES[k] for k in keys], default="", multi=True)
    a["shelves"] = [keys[p - 1] for p in picks]
    if a["shelves"]:
        raw = ask("   Any shelf dates? Type like  psych 2027-01-20, peds 2027-03-02  (or leave blank):", default="")
        a["shelf_dates"] = dict(re.findall(r"([a-z-]+)\s+(\d{4}-\d{2}-\d{2})", raw.lower()))
    if a["exam"] != "other":
        i = ask("   How should your notes be grouped?", ["By clerkship subject", "By body system"], 1 if a["shelves"] else 2)
        a["folders"] = "subject" if i == 1 else "system"
    s = ask("4. Which body systems should Lacuna track?", ["The Step 2 CK blueprint systems (recommended)", "My own list"], 1)
    if s == 2:
        a["systems"] = "custom"
        a["custom_systems"] = [x.strip() for x in ask("   Type them separated by commas:").split(",") if x.strip()]
    picks = ask("5. Which of these do you own or have access to? Lacuna only works with material you own.", SOURCE_CHOICES, default="6", multi=True)
    a["sources"] = [SOURCE_CHOICES[p - 1] for p in picks]
    i = ask("6. The tutor is an AI that reads this folder. Which one will you use?", [n for _, n in AI_CHOICES], 1)
    a["ai_tool"] = AI_CHOICES[i - 1][0]
    i = ask("7. After each answer, should the tutor ask whether you were sure? It catches lucky guesses.", ["Yes (recommended)", "No"], 1)
    a["ask_confidence"] = i == 1
    return a


def setup(argv):
    import organize
    if vault.IS_PLUGIN and ROOT == vault.HOME:
        print("PROBLEM: this is Lacuna's own folder. Open the folder you want to study in, and run setup there.")
        return 1
    if CONFIG.exists() and not vault.is_vault(ROOT):
        print("PROBLEM: this folder already has a System/config.json that isn't Lacuna's, so nothing was changed. "
              "Make a new, empty folder for your vault and run setup there.")
        return 1
    scaffold()
    if "--answers" in argv:
        a = json.loads(Path(argv[argv.index("--answers") + 1]).read_text(encoding="utf8"))
    elif "--defaults" in argv:
        a = {}
    else:
        if CONFIG.exists():
            try:
                if input("\nA setup already exists. Replace it? [y/N] ").strip().lower() != "y":
                    print("Kept your current setup.")
                    return 0
            except EOFError:
                return 0
        a = interactive_answers()
    try:                                                 # running setup again keeps what its questions don't ask about
        was = load_cfg_quietly() or {}
    except BadSettings:
        was = {}
    a.setdefault("check_for_updates", was.get("check_for_updates", True))
    cfg = build_config(a)
    for k in ("names", "acronyms"):
        cfg[k] = was.get(k) or cfg[k]
    for k, names in (was["layers"] if isinstance(was.get("layers"), dict) else {}).items():
        if k in cfg["layers"] and isinstance(names, list):
            cfg["layers"][k] += [n for n in names if n not in cfg["layers"][k]]
    CONFIG.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf8")
    for path, fields in ((MISSES, MISS_FIELDS), (EXAMS, EXAM_FIELDS)):
        if not path.exists():
            with open(path, "w", newline="", encoding="utf8") as f:
                csv.writer(f).writerow(fields)
    with vault.one_at_a_time():
        build(load_cfg())
    next_steps = {
        "claude-code": "start every study session in Claude with this folder open, and say \"teach me\".",
        "claude-app": "start every study session in the Claude project linked to this folder, and say \"teach me\".",
        "other-ai": "start every study session in the AI project or chat linked to this folder, and say \"teach me\". If it can't open the folder, paste Tutor/Skills/tutor.md and System/brief.md instead.",
        "none": "drop your notes in Inbox/ and open Dashboard.md in Obsidian. To be tutored, set up Claude Code or another AI, then run setup again.",
    }[cfg["ai_tool"]]
    print("\nDone. Saved System/config.json and built your Dashboard.")
    print("Next: " + next_steps)
    here = len(organize.candidates())
    if here:
        print(f"{here} study file(s) are already in this folder and not filed yet. Offer to organize them (lacuna-organize skill).")
    return 0


# ---------------------------------------------------------------- reading the data

class BadSettings(Exception):
    """System/config.json is there but can't be used."""


def load_cfg_quietly():
    """The settings, None before setup, or BadSettings."""
    if not CONFIG.exists() or (vault.IS_PLUGIN and not vault.is_vault(ROOT)):
        return None
    try:
        cfg = json.loads(CONFIG.read_text(encoding="utf-8-sig"))
    except ValueError as e:
        raise BadSettings(f"System/config.json has a typo ({e}). Fix that line. Nothing else was read or changed.") from None
    except OSError as e:
        raise BadSettings(f"System/config.json can't be opened ({e.strerror}). Is it open in another program?") from None
    systems = cfg.get("systems") if isinstance(cfg, dict) else None
    try:
        fine = bool(systems) and all(v[0] and float(v[1]) + float(v[2]) >= 0 for v in systems.values())
    except (AttributeError, KeyError, IndexError, TypeError, ValueError):
        fine = False
    if not fine:
        raise BadSettings("System/config.json has lost its list of systems. Put back an older copy, or ask your AI to rename it and set Lacuna up again. "
                          "Your notes, misses and scores aren't touched")
    # What a hand edit can leave behind. A date that makes no sense is reported by read(), and the rest carries on.
    for k, empty in (("names", {}), ("acronyms", []), ("subjects", []), ("exams", [])):
        if not isinstance(cfg.get(k, empty), type(empty)):
            cfg[k] = empty
    cfg["exams"] = [e for e in cfg.get("exams", []) if isinstance(e, dict)]
    cfg["bad_dates"] = []
    for e in cfg["exams"]:
        e.setdefault("name", "Exam")
        if e.get("date"):
            m = re.fullmatch(r"\s*(\d{4})-(\d{1,2})-(\d{1,2})\s*", str(e["date"]))
            good = parse_date("{}-{:0>2}-{:0>2}".format(*m.groups())) if m else None
            if not good:
                cfg["bad_dates"].append(f"System/config.json: the date of {e['name']}, '{e['date']}', isn't a date. Write it as YYYY-MM-DD")
            e["date"] = good
    return cfg


def load_cfg():
    try:
        return load_cfg_quietly()
    except BadSettings as e:
        print(f"PROBLEM: {e}")
        sys.exit(1)


def clean_line(line):
    """Undo what copy-paste and Google Docs do to a log: escapes, fancy bullets, a missing dash."""
    line = re.sub(r"\\+([-|#*_=>.+!()\[\]~])", r"\1", line).strip().lstrip("\ufeff")
    line = re.sub(r"^[•●–—]\s*", "- ", line)
    return re.sub(r"^(%s)\s*\|" % "|".join(KINDS + LATER_KINDS), r"- \1 |", line)


def parse_result(line, systems):
    """One log line -> (kind, fields), (None, problem text), or None if it isn't a result line."""
    m = LINE.match(clean_line(line))
    if not m:
        return (None, "can't read this line") if LOOKS_LIKE.match(line.strip()) else None
    kind, parts = m.group(1), [x.strip() for x in m.group(2).split("|")]
    if kind == "FIX":                                    # FIX | 14 | WRONG | code | ...: read line 14 of this log as this instead
        rest = parts[1:]
        if len(rest) > 1 and parts[0].isdecimal() and rest[0] == "VOID" and CODE.match(rest[1]):
            return kind, dict(line=int(parts[0]), to=None, concept=rest[1])
        to = parse_result("- " + " | ".join(rest), systems) if len(rest) > 1 and parts[0].isdecimal() and rest[0] != "FIX" else None
        if to is None or to[0] in (None, "GAP"):
            return None, "FIX needs: line number | the corrected result line" + (f" ({to[1]})" if to and to[0] is None else "")
        return kind, dict(line=int(parts[0]), to=to, concept=to[1]["concept"])
    conf = parts.pop().lower() if len(parts) > 1 and parts[-1].lower() in CONF else ""
    if kind == "GAP":
        return (kind, dict(topic=" | ".join(parts))) if parts and parts[0] else (None, "GAP needs a topic: GAP | what your notes didn't cover")
    if kind == "SEEN":                                   # an answer on a topic that has never been missed
        if len(parts) < 5 or parts[3] not in ("CORRECT", "GUESSED", "HINT"):
            return None, "SEEN needs: subject | system | code | CORRECT, GUESSED or HINT | what the topic tests"
        if parts[1] not in systems:
            return None, f"unknown system '{parts[1]}' (use one of: {', '.join(systems)})"
        if not CODE.match(parts[2]):
            return None, f"code '{parts[2]}' must be lowercase-with-dashes"
        return kind, dict(subject=parts[0], system=parts[1], concept=parts[2], kind=parts[3], rule=" / ".join(parts[4:]), conf=conf)
    if kind == "FOLLOW-UP":
        if len(parts) < 2 or not CODE.match(parts[0]) or parts[1] not in GRADES:
            return None, "FOLLOW-UP needs: code | CORRECT, GUESSED, HINT or WRONG | note"
        return kind, dict(concept=parts[0], kind=parts[1], note=" | ".join(parts[2:]), conf=conf)
    if kind == "NEW":
        if len(parts) != 6:
            return None, "NEW needs: subject | system | code | picked → answer | rule | error type"
        subject, system, code, swap, rule, err = parts
        if system not in systems:
            return None, f"unknown system '{system}' (use one of: {', '.join(systems)})"
        if not CODE.match(code):
            return None, f"code '{code}' must be lowercase-with-dashes"
        if err not in ERRORS:
            return None, f"error type '{err}' must be one of: {', '.join(ERRORS)}"
        return kind, dict(subject=subject, system=system, concept=code, picked_to_answer=swap, rule=rule, error=err, conf=conf)
    if not parts or not CODE.match(parts[0]):
        return None, f"{kind} needs a topic code: {kind} | code | note"
    return kind, dict(concept=parts[0], note=" | ".join(parts[1:]), conf=conf)


def session_logs(systems):
    """Every tutoring log. Before v0.6.2 a subject with a slash ("OB/GYN") was saved as "2026-12-24 OB/GYN.md", a file
    in a folder nobody read. Those are read where they are. A file there that starts with a date is a copy the student
    keeps, and one with no results isn't a log, so both are left out."""
    base = ROOT / "Sessions"
    logs = [p for p in sorted(base.glob("*.md")) if not p.name.startswith("_")]
    for d in sorted(base.glob("[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9] *")):
        for p in sorted(d.rglob("*.md")) if d.is_dir() else []:
            if p.is_file() and not re.match(r"[._]|\d{4}-\d{2}-\d{2}", p.name):
                found = (parse_result(line, systems) for line in (read_text(p) or "").splitlines())
                if any(r and r[0] for r in found):
                    logs.append(p)
    return logs


def log_name(p):
    """A log's name as Obsidian links it, without the .md: "2026-12-24 im"."""
    return p.relative_to(ROOT / "Sessions").as_posix()[:-3]


def read_text(path):
    """A file's text whatever it was saved as, or None if it can't be opened."""
    try:
        return path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return None


def read_csv(path):
    """(rows, problem, columns, how it was saved) for misses.csv or exams.csv. Excel may add a hidden mark, use an older
    encoding or put semicolons between the columns; the rows are read all the same. columns is None if it can't be opened."""
    if not path.exists():
        return [], "", None, ("utf8", ",")
    try:
        raw = path.read_bytes()
    except OSError:
        return [], f"{path.name} can't be opened, so what's in it isn't counted. Is it open in another program, or locked?", None, None
    problem, how = "", "utf-8-sig"
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        how = "utf-16"
    try:
        text = raw.decode(how)
    except ValueError:
        how, text = "cp1252", raw.decode("cp1252", errors="replace")
        problem = (f"{path.name} was saved in an older text format. Its rows still count, but symbols like → may look wrong. "
                   f"To fix it, open it in your spreadsheet app and save it as \"CSV UTF-8\"")
    text = text.replace("\0", "")
    head = text.split("\n", 1)[0]
    mark = max(",;\t", key=head.count)
    try:
        table = list(csv.reader(io.StringIO(text, newline=""), delimiter=mark))
        if left_open(text, table, mark):
            table, odd = line_by_line(text, mark)
            if odd:
                problem = "; ".join(x for x in (problem, f"{path.name} line {', '.join(map(str, odd))}: a quote mark (\") with no partner. The other rows "
                                    "still count. Take it out, or add the missing one, and check that row") if x)
    except csv.Error as e:
        return [], f"{path.name} can't be read ({e}), so what's in it isn't counted", None, None
    table = [r for r in table if r]
    if not table:
        return [], problem, None, (how, mark)
    columns = table[0]
    rows = [dict(zip(columns, r + [None] * (len(columns) - len(r)))) for r in table[1:]]
    return rows, problem, columns, (how, mark)


csv.field_size_limit(2 ** 31 - 1)     # Python stops at a cell over 128 KB, which a stray quote mark makes of a long file
ROW_START = re.compile(r"\n(?:[^,;\t\n]*[,;\t])?\"?(?:\d{4}-\d{2}-\d{2}|\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4})\"?[,;\t]")


def left_open(text, table, mark):
    """Whether a quote mark with no partner has swallowed rows: a cell holds what looks like one, or the file ends inside a cell."""
    if '"' not in text:
        return False
    def a_row(r, i):
        """Whether a line inside a cell is a row that got swallowed. One that only starts with a date has few columns after it."""
        lines, width = r[i].split("\n"), len(table[0])
        rest = sum(c.count(mark) + 1 for c in r[i + 1:])
        return any(ROW_START.match("\n" + x) and x.count(mark) + (rest if n == len(lines) else 0) >= 0.7 * (width - 1) for n, x in enumerate(lines[1:], 2))

    if any("\n" in c and ROW_START.search(c) and (len(r) != len(table[0]) or a_row(r, i)) for r in table for i, c in enumerate(r)):
        return True
    end = list(csv.reader(io.StringIO(text.rstrip("\r\n") + "\n\x01", newline=""), delimiter=mark))
    return bool(end) and end[-1] != ["\x01"]


def whole(text, mark):
    """One row as its cells, or None when a quote mark in it is still open."""
    got = list(csv.reader(io.StringIO(text + "\n\x01", newline=""), delimiter=mark))
    return got[0] if len(got) == 2 and got[1] == ["\x01"] else None


def line_by_line(text, mark):
    """(the rows, the lines with a quote mark that has no partner). A cell may run over several lines, but not over a row."""
    lines, out, odd, i = re.split(r"\r\n|\n|\r", text), [], [], 0
    while i < len(lines):
        if not lines[i]:
            i += 1
            continue
        row, end = whole(lines[i], mark), i + 1
        while row is None and end < len(lines) and end - i < 50 and not ROW_START.match("\n" + lines[end]):
            end += 1
            row = whole("\n".join(lines[i:end]), mark)
        if row is None:
            odd.append(i + 1)
            row, end = mend(lines[i], mark, len(out[0]) if out else 0), i + 1
        out.append(row)
        i = end
    return out, odd


def mend(line, mark, width):
    """A row with one stray quote mark, read with that mark as plain text. The other cells keep their own quotes."""
    for m in reversed(list(re.finditer(r'(?:^|(?<=%s))"' % re.escape(mark), line))):
        row = whole(line[:m.start()] + "\x02" + line[m.end():], mark)
        if row and len(row) == width:
            return [c.replace("\x02", "") for c in row]
    return next(csv.reader([line], delimiter=mark, quoting=csv.QUOTE_NONE))


SLASHED = re.compile(r"\s*(\d{1,2})[/.-](\d{1,2})[/.-](\d{4}|\d{2})\s*")


def turned(rows):
    """Whether any row has a date the way Excel writes it."""
    return any(SLASHED.fullmatch(r.get("date") or "") for r in rows)


def slash_dates(rows):
    """Excel can turn 2026-11-01 into 11/1/2026 or 1/11/2026. Puts such dates back when the column shows which way round
    they are: a 13th month or a date in the future rules one out. Returns the ones that could still be either."""
    found = {}
    for r in rows:
        m = SLASHED.fullmatch(r.get("date") or "")
        if m:
            found[r["date"]] = int(m.group(1)), int(m.group(2)), int(m.group(3)) + (2000 if len(m.group(3)) == 2 else 0)
    ways = []
    for month, d in ((0, 1), (1, 0)):
        try:
            ways.append({text: dt.date(x[2], x[month], x[d]) for text, x in found.items()})
        except ValueError:
            pass
    if len(ways) == 2 and ways[0] != ways[1]:            # a mistyped year is in the future both ways, so it says nothing
        late = today() + dt.timedelta(days=1)
        ways = [w for w, other in (ways, ways[::-1]) if all(w[k] <= late or other[k] > late for k in w)]
    if not found or not ways or (len(ways) == 2 and ways[0] != ways[1]):
        return list(found)
    for r in rows:
        if r.get("date") in ways[0]:
            r["date"] = ways[0][r["date"]].isoformat()
    return []


def number(x):
    """A weight as a number: 1.5, or 1,5 as many countries write it. Empty is 1, and anything else is None."""
    try:
        n = float((x or "1").replace(",", "."))
    except ValueError:
        return None
    return n if 0 <= n < 1000 else None


def when(day):
    """A date to score by, and whether it's in the future: a mistyped year. That counts as today, so it can't hide a
    retest for years. One day ahead is fine: late at night the study day is still yesterday."""
    late = day > today() + dt.timedelta(days=1)
    return (today() if late else day), late


TOPICS = "Sessions/_topics.md"      # which new topics are the same as older ones. The "_" keeps older versions from reading it as a log.
TOPIC_LINE = re.compile(r"^\s*[-*]\s*(ASK|SAME|DIFFERENT)\s*\|\s*([^|]*?)\s*(?:\|\s*(.*?)\s*)?$")


def topic_choices():
    """({code: the older code it's the same as}, {pairs that are different}, {code: what it was compared with, not yet
    settled}, problem). The last line about a topic counts, so a join is undone by adding a line."""
    path = ROOT / TOPICS
    text = read_text(path) if path.exists() else ""
    same, different, waiting = {}, set(), {}
    for line in (text or "").splitlines():
        m = TOPIC_LINE.match(clean_line(line))
        if not m or not CODE.match(m.group(2)):
            continue
        what, code, rest = m.group(1), m.group(2), (m.group(3) or "").split("|")[0].strip()
        if what == "ASK":
            waiting[code] = [c.strip() for c in rest.split(",") if c.strip()]
            continue
        waiting.pop(code, None)
        if what == "SAME" and CODE.match(rest) and rest != code:
            same[code] = rest
        elif what == "DIFFERENT":
            same.pop(code, None)
            different.update(frozenset((code, old.strip())) for old in rest.split(","))
    return same, different, waiting, "" if text is not None else f"{TOPICS} can't be opened, so topics you joined show separately"


def other_names(same):
    """{topic code: the other names it was given}, for finding a topic that comes back under one of them."""
    path, out = ROOT / TOPICS, {}
    for line in ((read_text(path) if path.exists() else "") or "").splitlines():
        m = re.match(r"- ALSO \| ([^|]+) \| (.+)$", clean_line(line))
        if m:
            out.setdefault(one_name(m.group(1).strip(), same), []).extend(x.strip() for x in m.group(2).split(",") if x.strip())
    return out


def flat(x):
    """One line of clean text, whatever was sent: no line breaks, control characters or broken emoji."""
    text = "" if x is None else str(x)
    text = text.encode("utf8", "replace").decode("utf8")
    return " ".join(re.sub(r"[\x00-\x1f\x7f]", " ", text).split())


def code_of(x):
    """A topic code from what was sent: "SIADH workup" is siadh-workup."""
    return re.sub(r"-{2,}", "-", re.sub(r"[\s_/]+", "-", flat(x).strip("[]").lower())).strip("-")


def one_name(code, same):
    """The code a topic goes by now, following joins. A loop, which only a hand edit can make, stops where it started."""
    seen = {code}
    while code in same and same[code] not in seen:
        code = same[code]
        seen.add(code)
    return code


def read_log(text, systems):
    """A log's result lines with every FIX applied: [dict(n=line number, kind, f, note, said, fixed)], and [(line number,
    problem, text)]. The lines themselves are never changed."""
    entries, bad, by_line, last = [], [], {}, None
    for n, line in enumerate(text.splitlines(), 1):
        r = parse_result(line, systems)
        if r is None:
            d = DETAIL.match(line)
            if d and last:
                last["said" if d.group(1) == "Said" else "q" if d.group(1) == "Q" else "note"] = d.group(2).strip()
            elif line.strip() and not line[:1].isspace():
                last = None
            continue
        kind, f = r
        if kind is None:
            bad.append((n, f, line))
            last = None
        elif kind == "FIX":
            target = by_line.get(f["line"])
            if not target or target["f"].get("concept") != f["concept"]:
                bad.append((n, f"line {f['line']} isn't an answer on '{f['concept']}', so nothing was corrected", line))
            elif f["to"] is None:
                target["kind"], target["fixed"] = "VOID", True
            else:
                (target["kind"], target["f"]), target["fixed"] = f["to"], True
            last = None
        else:
            last = dict(n=n, kind=kind, f=f, note="", said="", q="", fixed=False)
            by_line[n] = last
            entries.append(last)
    return [e for e in entries if e["kind"] != "VOID"], bad


DETAIL = re.compile(r"^\s+(Q|Said|Note): (.*)$")


class Record:
    """Everything the student's record says, read once: see read()."""
    basics, looked, also = {}, {}, {}


def read(cfg):
    """The whole record: misses, results, sessions, gaps, exams, errors, plus seen (topics never missed), notes (the
    passages the tutor used), basics/looked (Missing Link, see basics.py), same/different/waiting (one name per topic) and ledger_ok (misses.csv could be opened)."""
    R = Record()
    R.same, R.different, R.waiting, problem = topic_choices()
    R.also = other_names(R.same)
    errors, results, sessions, gaps = [], [], [], []
    if problem:
        errors.append(problem)
    path = ROOT / basics.FILE
    text = read_text(path) if path.exists() else ""
    R.basics, R.looked, odd = basics.read(text or "", lambda x: one_name(code_of(x), R.same), lambda x: re.sub(r"^\\*[-*]\s*", "", clean_line(x)))
    if odd:
        errors.append(f"{basics.FILE} line {', '.join(map(str, odd))} can't be read, so what it says isn't used")
    if text is None:
        errors.append(f"{basics.FILE} can't be opened, so your study paths don't show")
    errors += cfg.get("bad_dates", [])
    systems = cfg["systems"]
    misses, problem, R.columns, R.saved_as = read_csv(MISSES)
    R.ledger_ok, R.unclear = R.saved_as is not None, slash_dates(misses)
    misses = [r for r in misses if any(isinstance(v, str) and v.strip() for v in r.values())]   # Excel leaves blank rows
    if problem:
        errors.append(problem)
    seen = set()
    for r in misses:
        for k in MISS_FIELDS:
            r[k] = (r.get(k) or "").strip()
        if r["id"] in seen:
            errors.append(f"misses.csv: duplicate id {r['id']}")
        seen.add(r["id"])
        if r["system"] not in systems:
            errors.append(f"misses.csv: {r['id']} has unknown system '{r['system']}'")
        if not r["concept"]:
            errors.append(f"misses.csv: {r['id']} has no topic code")
        if r["error"] and r["error"] not in ERRORS:
            errors.append(f"misses.csv: {r['id']} has unknown error type '{r['error']}'")
        try:
            r["d"], late = when(dt.date.fromisoformat(r["date"]))
            r["w"] = number(r["weight"])
            if r["w"] is None:
                errors.append(f"misses.csv: {r['id']} has the weight '{r['weight']}', which isn't a number. It counts as 1")
                r["w"] = 1.0
            if late:
                errors.append(f"misses.csv: {r['id']} is dated {r['date']}, in the future. It counts as today until the date is fixed")
        except ValueError:
            errors.append(f"misses.csv: {r['id']} has " + (f"the date '{r['date']}', which could be read two ways. Write it as YYYY-MM-DD"
                                                           if r["date"] in R.unclear else "a bad date"))
            r["d"], r["w"] = today(), 0.0
        r["conf"], r["from"], r["code"] = "", "form", code_of(r["concept"])
        r["concept"] = one_name(r["code"], R.same)
    misses = [r for r in misses if r["system"] in systems]
    known, R.seen, R.notes = {r["concept"] for r in misses}, {}, collections.defaultdict(list)
    parsed, emptied, wrong, text_by = [], set(), {}, {}
    for p in session_logs(systems):
        name = f"Sessions/{log_name(p)}.md"
        m = re.match(r"(\d{4}-\d{2}-\d{2})", log_name(p))
        day = parse_date(m.group(1)) if m else None
        if not day:
            errors.append(f"{name}: the name must start with YYYY-MM-DD")
            continue
        text = read_text(p)
        if text is None:
            errors.append(f"{name} can't be opened, so its answers aren't counted. Is it locked?")
            continue
        day, late = when(dt.date.fromisoformat(day))
        if late:
            errors.append(f"{name} is dated in the future. Its answers count as today until the file's date is fixed")
        entries, bad = read_log(text, systems)
        wrong[p] = [(n, f"{name} line {n}: {why}: '{line.strip()[:70]}'") for n, why, line in bad]
        for e in entries:
            if "concept" in e["f"]:
                e["code"] = e["f"]["concept"]
                e["f"] = dict(e["f"], concept=one_name(e["code"], R.same))
        parsed.append((p, day, entries))
        text_by[p] = text
        if "| VOID |" in text:
            emptied.add(p)                               # every answer in it was taken back, so it isn't a mistake
    for p, day, entries in parsed:                    # NEW and SEEN lines first, so any log can use their codes
        for e in entries:
            f = e["f"]
            if e["kind"] == "NEW":
                row = dict(id=f"{log_name(p)}-{e['n']}", date=day.isoformat(), d=day, subject=f["subject"], source=f"Tutoring {day}", q="",
                           system=f["system"], concept=f["concept"], picked_to_answer=f["picked_to_answer"], rule=f["rule"],
                           error=f["error"], error_by="tutor", weight="0.7", w=0.7, conf=f["conf"], code=e["code"])
                row["from"] = "tutor"
                misses.append(row)
            elif e["kind"] == "SEEN":
                R.seen.setdefault(f["concept"], dict(subject=f["subject"], system=f["system"], rule=f["rule"]))
            else:
                continue
            known.add(f["concept"])
    for p, day, entries in parsed:
        count = collections.Counter()
        for e in entries:
            kind, f = e["kind"], e["f"]
            if kind == "GAP":
                count[kind] += 1
                gaps.append(dict(d=day, topic=f["topic"], file=log_name(p)))
                continue
            if e["note"]:
                R.notes[f["concept"]].append(e["note"])
            if kind == "SEEN":
                kind = f["kind"]
            count[kind] += 1
            if kind in ("NEW", "FOLLOW-UP"):             # a follow-up is kept, but only the first answer to a question is scored
                continue
            if f["concept"] not in known:
                wrong[p].append((e["n"], f"Sessions/{log_name(p)}.md line {e['n']}: '{f['concept']}' isn't a topic yet (use NEW to add it)"))
            else:
                results.append(dict(d=day, kind=kind, concept=f["concept"], conf=f["conf"], code=e["code"]))
        errors += [text for _, text in sorted(wrong[p])]
        if not entries and p not in emptied and not (p.stem.endswith(" form") and "\nHabit to change next time: " in text_by[p]):
            errors.append(f"Sessions/{log_name(p)}.md: no results found in this log")
        sessions.append((p, day, count))
    exams = []
    rows, problem, R.exam_columns, R.exams_saved_as = read_csv(EXAMS)
    R.exams_unclear = slash_dates(rows)
    if problem:
        errors.append(problem)
    gone = [c for c in EXAM_FIELDS if c not in R.exam_columns] if R.exam_columns else []
    if gone:
        errors.append(f"exams.csv has lost the column(s) {', '.join(gone)}. Put them back in its first line")
        rows = [{**dict.fromkeys(EXAM_FIELDS, ""), **r} for r in rows]
    for r in rows:
        try:
            exams.append(dict(r, d=dt.date.fromisoformat(r["date"].strip()), s=float(r["score"])))
        except (ValueError, KeyError, TypeError, AttributeError):
            errors.append(f"exams.csv: '{r.get('exam', '?')}' has the date '{r['date']}', which could be read two ways. Write it as YYYY-MM-DD" if r.get("date") in R.exams_unclear
                          else f"exams.csv: can't read the row for '{r.get('exam', '?')}' (date YYYY-MM-DD, score a number)")
            continue
        if when(exams[-1]["d"])[1]:
            errors.append(f"exams.csv: '{r.get('exam', '?')}' is dated {r['date']}, in the future")
    R.known, R.logs = known, parsed
    R.misses, R.results, R.sessions, R.gaps, R.exams, R.errors = misses, results, sessions, gaps, exams, errors
    return R


def load(cfg):
    R = read(cfg)
    return R.misses, R.results, R.sessions, R.gaps, R.exams, R.errors


# ---------------------------------------------------------------- the model

STRESSED = set("a all always and any as at before by do first if in is it must never no not on only or stop the then to until who with".split())
# Letters with no vowel are an abbreviation (SVT, TMP, CD4), except units, short forms, and p53, q6h and x2. These have a vowel, or odd capitals.
NO_VOWEL = re.compile(r"(?![pqx]\d)[b-df-hj-np-tv-xz][b-df-hj-np-tv-xz0-9]{1,4}")
SHORT_FORMS = set("ch cm dr dx ft hr hrs hx hz jr kg kj km kw lb lbs ln ltd mcg mg ml mm mmhg mmol mr mrs ms ng nth pm pt pts ptr rx sq sr src std str sx tbsp tsp tx vs wk wks yr yrs".split())
ABBREVIATIONS = {x.lower(): x for x in """AAA ABG ABGs ACD ACEi ACTH ADH ADHD ADPKD AF AFib AFP AIHA ALS AML ANCA ANOVA APAP ARB ARBs ARDS ASD AST AV AVNRT AVRT CAD DIC EBV ECMO ECT EEG EF EKG EMG EPO
ERCP ESR ESRD FAP GCA GI HELLP HFpEF HFrEF HUS IBS ICP ICU IgA IgE IgG IgM INR IUD IUDs IUGR IUP MAOI MAOIs MODY MRSA NAAT NAC NSAID NSAIDs OCD OCP OCPs OSA PCOS pH PID
PPROM PUD SAH SBO SIRS SNRI SNRIs SSRIs STI STIs TCA TCAs UA UTIs VUR""".split()}
ABBREVIATIONS["cdiff"] = "C. diff"


def title(slug, cfg, texts=()):
    """A topic's name on the pages: "av-node" is "AV node". Capitals come from its rule and other names, then from what's plainly an abbreviation."""
    if slug in cfg.get("names", {}):
        return str(cfg["names"][slug])
    seen = {w.lower(): w for t in texts if any(x.islower() for x in t) or " " not in t for w in re.findall(r"\b(?:[A-Z][A-Z0-9]+|\w*[A-Z]\w*[A-Z]\w*)\b", t)}

    def cased(w):
        if w in seen and w not in STRESSED:
            return seen[w]
        if w in ABBREVIATIONS or w in cfg.get("acronyms", []):
            return ABBREVIATIONS.get(w, w.upper())
        one = w[:-1] if len(w) > 3 and w.endswith("s") else w         # "dvts" is "DVTs"
        known = one in ABBREVIATIONS or one in cfg.get("acronyms", []) or (NO_VOWEL.fullmatch(one) and one not in SHORT_FORMS)
        return ABBREVIATIONS.get(one, one.upper()) + w[len(one):] if known else w
    words = [cased(w) for w in slug.split("-")]
    return (words[0].capitalize() if words[0].islower() else words[0]) + "".join(" " + w for w in words[1:])


def weight(cfg, system):
    s = cfg["systems"].get(system, ["", 1, 1])
    return (float(s[1]) + float(s[2])) / 2


def concepts(cfg, misses, results, seen=None, also=None):
    """Every topic with its status and score. `seen` holds the topics that have answers but no miss: {code: subject, system, rule}, `also` their other names."""
    seen, also = seen or {}, also or {}
    by, res = collections.defaultdict(list), collections.defaultdict(list)
    for r in misses:
        by[r["concept"]].append(r)
    for r in results:
        res[r["concept"]].append(r)
    mean_w = sum(weight(cfg, k) for k in cfg["systems"]) / max(1, len(cfg["systems"]))
    out = []
    for slug in dict.fromkeys([*by, *seen]):
        rows, first = by.get(slug, []), seen.get(slug, {})
        # Same day: misses first, then the answers in the order they were logged.
        ev = sorted([(r["d"], 0, "MISS", r["from"], r["conf"]) for r in rows] + [(r["d"], 1, r["kind"], "", r["conf"]) for r in res[slug]],
                    key=lambda e: e[:2])
        if not ev:                                       # its only answer was taken back
            continue
        streak, last_day, moved, formok, extra, sure_wrong = 0, None, False, False, 0.0, []
        checks, checked = 0, None                        # how often a Fixed topic was right again when due, and the last day it was asked
        off_day, wait = None, 0                          # the last day it was missed; 1 if it was then answered right that day
        form_missed = {r["d"] for r in rows if r["from"] == "form"}
        for day, _, kind, src, conf in ev:
            if formok and day != last_day:
                checked = day
                if kind in ("CORRECT", "FORM-OK") and (day - last_day).days >= FIXED_GAPS[min(checks, 2)]:
                    checks += 1
            if kind in ("MISS", "WRONG", "HINT", "GUESSED"):
                off_day, wait = day, 0
            elif day == off_day:                         # right again the day it was missed isn't cold: it was just taught
                wait = 1
                continue
            else:
                wait = 0
            if kind == "MISS":
                moved = moved or (src == "form" and streak >= 1)
                streak, formok, last_day, checks = 0, False, None, 0
                if conf == "sure":
                    sure_wrong.append(day)
            elif kind in ("WRONG", "HINT", "GUESSED"):     # a lucky guess earns no credit: it isn't knowing
                streak, formok, last_day, checks = 0, False, None, 0
                extra += 0.7 if kind == "WRONG" else 0.3
                if kind == "WRONG" and conf == "sure":
                    sure_wrong.append(day)
            elif kind == "CORRECT" or (kind == "FORM-OK" and day not in form_missed):
                # Right in tutoring or on a practice exam: one credit per day either way, so it's spaced, not crammed.
                # Right and wrong on the same exam is a miss: only a later exam can show it's fixed.
                if kind == "FORM-OK" and streak - (day == last_day) >= 2:   # two earlier days, then this exam
                    formok = True
                if day != last_day:
                    streak, last_day = streak + 1, day
                    moved = moved and streak < 2
        status = "Didn't transfer" if moved else "Fixed" if formok else ["Open", "Retesting", "Holding"][min(streak, 2)]
        checks = checks if formok else 0
        if not rows and not extra:                       # answered right and never missed
            status = "No miss yet"
        system = collections.Counter(r["system"] for r in rows).most_common(1)[0][0] if rows else first["system"]
        evidence = sum(r["w"] * 0.5 ** (max(0, (today() - r["d"]).days) / HALF_LIFE) for r in rows) + extra
        srcs = {r["source"] for r in rows}
        base = evidence ** 0.5 * STATUS_MULT.get(status, 0) * (1.25 if len(srcs) > 1 else 1)   # sqrt: the 6th miss adds less than the 1st
        out.append(dict(slug=slug, name=title(slug, cfg, [first.get("rule", ""), *(r.get("rule", "") for r in rows), *also.get(slug, [])]), base=base, score=base * weight(cfg, system) / mean_w, system=system, status=status,
                        streak=streak, last=ev[-1][0], due=ev[-1][0] + dt.timedelta(days=FIXED_GAPS[min(checks, 2)] if status == "Fixed" else GAPS[min(streak, 3)] + wait),
                        checks=checks, checked=checked, sources=srcs, sure_wrong=sure_wrong,
                        rows=sorted(rows, key=lambda r: r["d"], reverse=True), subjects={r["subject"] for r in rows} or {first["subject"]},
                        rule=first.get("rule", ""), wrong=any(k == "WRONG" for _, _, k, _, _ in ev)))
    return sorted(out, key=lambda c: -c["score"])


def fixed_check(cs):
    """The one Fixed topic to ask again today, or None: the longest overdue, and one a day, so a long break doesn't bring a pile."""
    if any(c["checked"] == today() for c in cs):
        return None
    return min((c for c in cs if c["status"] == "Fixed" and c["due"] <= today()), key=lambda c: (c["due"], -c["score"]), default=None)


def pick(c):
    if not c["rows"]:                                    # guessed or needed help, but never missed
        return c["rule"], ""
    r = max(c["rows"], key=lambda r: (r["w"], r["d"]))
    swap = r["picked_to_answer"]
    return r["rule"], "" if swap.startswith("?") else swap


def calibration(results, misses):
    t = collections.Counter()
    for r in results:
        if r["kind"] == "GUESSED":
            t["guessed"] += 1
        elif r["conf"] and r["kind"] in ("CORRECT", "WRONG"):
            t[(r["conf"], r["kind"] == "CORRECT")] += 1
    for r in misses:
        if r["from"] == "tutor" and r["conf"]:
            t[(r["conf"], False)] += 1
    return t


def untested(cfg, misses, results, cs):
    """Systems with fewer than 3 data points, biggest share of the exam first. Silence isn't strength."""
    sys_of = {c["slug"]: c["system"] for c in cs}
    n = collections.Counter(r["system"] for r in misses)
    for r in results:
        if r["concept"] in sys_of:
            n[sys_of[r["concept"]]] += 1
    rows = [(weight(cfg, k), k, v[0], n[k]) for k, v in cfg["systems"].items() if n[k] < 3]
    return sorted(rows, key=lambda x: (x[3], -x[0]))


def open_gaps(gaps):
    """Notes gaps the tutor logged that Sources/ still doesn't cover."""
    try:
        import find
    except ImportError:
        return gaps
    out, seen, found = [], set(), set()
    for g in sorted(gaps, key=lambda g: g["d"], reverse=True):
        key = g["topic"].lower()
        if key not in seen:
            seen.add(key)
            if find.covered(g["topic"]):
                found.update(name.lower() for name in find.names(g["topic"]))
            else:
                out.append(g)
    # A gap logged as "MI" is cleared once any gap naming MI, such as "MI | myocardial infarction", is covered.
    return [g for g in out if not any(name.lower() in found for name in find.names(g["topic"]))]


# ---------------------------------------------------------------- writing the pages

def cell(s):
    return str(s).replace("|", "/").replace("\n", " ")


def page(name):
    """A Weak Spots page's file name for a topic area."""
    from organize import safe_name
    return safe_name(name)


# The third line of every Weak Spots page, in every version since v0.1.0. Changing that line? Keep the old wording here too.
PAGE_MARK = re.compile(r"\*(?:About .+% of the exam\. Most important first\. This page rebuilds itself\.|Generated by Lacuna\b.*)\*$")


def made_by_lacuna(path):
    """Whether Lacuna wrote this Weak Spots page: its line under the title, and the file name that goes with that title.
    A copy the student renamed doesn't match, so it's theirs. When in doubt, the answer is no."""
    try:
        lines = path.read_text(encoding="utf8").split("\n", 3)
    except (OSError, ValueError):
        return False
    if len(lines) < 3 or not lines[0].startswith("# ") or not PAGE_MARK.match(lines[2]):
        return False
    from unicodedata import normalize
    name = lines[0][2:]
    names = {name, page(name), misses_note_name(re.sub(r" misses$", "", name))}
    return normalize("NFC", path.stem) in {normalize("NFC", n) for n in names}


def set_aside(path):
    """Rename a note of the student's that has a name Lacuna needs. Their note is never overwritten."""
    n, kept = 1, path.with_name(f"{path.stem} (your note).md")
    while kept.exists():
        n += 1
        kept = path.with_name(f"{path.stem} (your note {n}).md")
    path.rename(kept)
    rel, now = path.relative_to(ROOT).as_posix(), kept.relative_to(ROOT).as_posix()
    print(f"NOTE: Lacuna needs the name {rel}, so your note there is now {now}.")


def write_page(path, text):
    """Write a Weak Spots page. A note of the student's that already has that name is renamed first."""
    if path.exists() and not made_by_lacuna(path) and (path.is_dir() or path.stat().st_size):
        set_aside(path)
    path.write_text(text, encoding="utf8")


# How the Dashboard and the brief have read in every version since v0.1.0, and the Dashboard Lacuna ships before setup.
# Changing that wording? Keep the old one here too.
OWN_PAGES = {
    "Dashboard.md": re.compile(r"^# Lacuna\s*\n\s*\*Updated .+\. This page rebuilds itself; don't edit it\.\*$"
                               r"|\A\s*# Lacuna\s+Not set up yet\.[^\n]*\s+Then see \[\[Start Here\]\]\.\s*\Z", re.M),
    "System/brief.md": re.compile(r"\ALacuna brief, "),
}


def write_own(rel, lines):
    """Write the Dashboard or the brief. If the file there isn't Lacuna's, it's the student's, so it is renamed first."""
    path = ROOT / rel
    if path.is_file():
        try:                                             # an empty file is one a full disk cut short
            mine = not path.stat().st_size or OWN_PAGES[rel].search(path.read_text(encoding="utf8"))
        except ValueError:                               # not text Lacuna wrote
            mine = None
        if not mine:
            set_aside(path)
    path.write_text("\n".join(lines) + "\n", encoding="utf8")


def link(c, cfg, table=True):
    return f"[[Weak Spots/{page(cfg['systems'][c['system']][0])}#{c['name']}{chr(92) if table else ''}|{c['name']}]]"


def note_link(rel, heading=""):
    """A link to one of the student's notes, at a heading if there is one. Built from where the file is now."""
    stem = Path(rel).stem
    if re.search(r"[#^|\[\]]", rel):                      # characters Obsidian can't have in a [[link]]
        from urllib.parse import quote
        shown = re.sub(r"([\[\]])", r"\\\1", stem)
        return f"[{shown}]({quote(rel)})"
    h = " ".join(re.sub(r"[#^|\[\]:%\\]", " ", heading).split()) if heading and heading != stem else ""
    return f"[[{rel[:-3]}{'#' + h if h else ''}|{stem}{': ' + h if h else ''}]]"


def cited(note):
    """The passage a tutor said it used ("Sources/Renal/SIADH.md:14") as (file, heading) if the note is still there,
    or anywhere else in Sources/ under the same name."""
    import find
    m = re.match(r"(.+?\.md)(?::(\d+))?\b", note)
    if not m:
        return None
    docs = find.documents()
    if "by_name" not in find._cache:
        names = find._cache["by_name"] = collections.defaultdict(lambda: collections.defaultdict(list))
        for d in docs:
            names[d[0].rsplit("/", 1)[-1]][d[0]].append((d[1], d[2]))
    files = find._cache["by_name"].get(Path(m.group(1)).name, {})
    rel = m.group(1) if m.group(1) in files else next(iter(files)) if len(files) == 1 else None
    if rel is None:
        return None
    above = [h for line, h in files[rel] if line <= int(m.group(2) or 1)]
    return rel, above[-1] if above else ""


def in_your_notes(cs, notes=None):
    """{topic code: a line linking the student's own passages on it}: first the ones the tutor used, then the ones that
    use the topic's name. Says so when there's nothing under any name."""
    import find
    out = {}
    for c in cs:
        used = list(dict.fromkeys(x for x in map(cited, reversed((notes or {}).get(c["slug"], []))) if x))[:2]
        if used:
            out[c["slug"]] = "In your notes: " + " · ".join(note_link(*x) for x in used)
            continue
        q = c["slug"].replace("-", " ")
        docs, rows = find.holding(find.part_keys(q))   # passages with every word of the topic, under any of its names
        best = []
        for i in rows:
            rel, line, heading, text, terms, head, layer, _ = docs[i]
            exact = any(find.key(n) == find.key(heading) for n in (q, c["name"])) or q in text.lower()
            best.append((not exact, find.LAYER_RANK.get(layer, 1), rel, line, heading))
        best.sort()
        seen, links = set(), []
        for loose, _, rel, _, heading in best:
            if loose == best[0][0] and rel not in seen and len(links) < 2:
                seen.add(rel)
                links.append(note_link(rel, heading))
        out[c["slug"]] = (("Closest in your notes: " if best[0][0] else "In your notes: ") + " · ".join(links) if links
                          else "No note found under this name.")
    return out


def targets(cs, cfg):
    o = ["| Target | What to lock in | Your trap | Evidence |", "|---|---|---|---|"]
    for c in cs:
        rule, swap = pick(c)
        n = len(c["rows"])
        o.append(f"| **{link(c, cfg)}** | {cell(rule)} | {cell(swap)} | {n or 'no'} miss{'es' if n != 1 else ''}, {c['status'].lower()} |")
    return o


def next_exam(cfg):
    dated = sorted([e for e in cfg["exams"] if e.get("date")], key=lambda e: e["date"])
    ahead = [e for e in dated if dt.date.fromisoformat(e["date"]) >= today()]
    return ahead, (ahead[0] if ahead else None)


def countdown(ahead):
    if not ahead:
        return ["*No exam date set yet. Add one in `System/config.json`.*", ""]
    return ["| " + " | ".join(f"**{e['name']}**" for e in ahead) + " |", "|" + "---|" * len(ahead),
            "| " + " | ".join(f"{(dt.date.fromisoformat(e['date']) - today()).days} days<br>{short(dt.date.fromisoformat(e['date']))}" for e in ahead) + " |", ""]


def gaps_section(gaps):
    og = open_gaps(gaps)
    if not og:
        return []
    L = ["## Notes gaps", "", "The tutor looked for these in your notes and found nothing. Add a note to `Sources/` and they clear by themselves.", ""]
    return L + [f"- {cell(g['topic'])} (asked {short(g['d'])})" for g in og[:10]] + [""]


def empty_dashboard(cfg, attention, gaps, pages=()):
    ahead, _ = next_exam(cfg)
    L = ["---", "cssclasses: [dashboard]", "---", "# Lacuna", "", f"*Updated {nice(today())}. This page rebuilds itself; don't edit it.*", ""]
    L += countdown(ahead) + attention
    L += ["## No data yet. Start here", "",
          "1. **Drop your own notes in `Inbox/`.** They become searchable notes in `Sources/`.",
          "2. **Take a practice exam, timed and alone.** Drop the results in `Inbox/` and say \"sync\" to your AI.",
          "3. **Say \"teach me\".** Every answer is logged, and this page fills in with your real gaps.", "",
          "Until then, every system below is untested: Lacuna can't yet tell a strong one from an unseen one.", "",
          "| System | Share of the exam |", "|---|---|"]
    L += [f"| {v[0]} | {v[1]}-{v[2]}% |" for v in sorted(cfg["systems"].values(), key=lambda v: -(float(v[1]) + float(v[2])))]
    L += [""] + gaps_section(gaps)
    if pages:
        L += ["Your notes by subject: " + subject_links(pages), ""]
    L += ["---", "[[Start Here]] · [[Tutor/Rules|Rules]] · [[Tutor/Error Types|Error types]]"]
    return L


def build(cfg):
    import organize
    import find
    R = read(cfg)
    misses, results, sessions, gaps, exams, errors = R.misses, R.results, R.sessions, R.gaps, R.exams, R.errors
    errors += [f"{rel} can't be read, so search and links leave it out. Is it locked, or a link to a file that's gone?" for rel in find.unreadable()]
    every = concepts(cfg, misses, results, R.seen, R.also)
    cs = [c for c in every if c["status"] != "No miss yet"]
    right = [c for c in every if c["status"] == "No miss yet"]
    ahead, nxt = next_exam(cfg)
    inbox = organize.waiting()
    qp, tp = ROOT / "System/review-queue.md", ROOT / "System/tidy-report.md"
    queue = [x[2:].strip() for x in (read_text(qp) or "").splitlines() if x.startswith("- ")] if qp.exists() else []
    tidy_n = sum(x.startswith("- ") for x in (read_text(tp) or "").splitlines()) if tp.exists() else 0
    attention = []
    if inbox or queue or errors or tidy_n:
        attention = ["> [!warning] Needs attention"] + [f"> - Waiting in Inbox: {n}" for n in inbox] + [f"> - Filed but not logged yet: {n} (say \"sync\")" for n in queue]
        attention += [f"> - {e}" for e in errors] + ([f"> - [[System/tidy-report|{tidy_n} housekeeping item(s)]]: say \"tidy\""] if tidy_n else []) + [""]

    unfiled = len(organize.unfiled_notes())
    if unfiled:
        attention = attention[:-1] or ["> [!warning] Needs attention"]
        attention += [f"> - {unfiled} note{'s aren' if unfiled != 1 else ' isn'}'t filed yet: say \"organize my vault\"", ""]

    unsettled = [c for c in R.waiting if c in R.known or c in {r["code"] for r in misses}]
    if unsettled:
        attention = attention[:-1] or ["> [!warning] Needs attention"]
        attention += [f"> - {len(unsettled)} new topic{'s' if len(unsettled) != 1 else ''} not compared with your older ones yet, so one weakness may show twice: say \"tidy\"", ""]

    import newer
    if newer.allowed(cfg) and newer.newer():
        attention = attention + [f"> [!tip] Lacuna v{newer.newer()} is out. Say \"update Lacuna\" to get it. Your notes, misses and scores stay as they are.", ""]

    write_rules()
    ws = ROOT / "Weak Spots"
    for p in ws.glob("*.md"):
        if made_by_lacuna(p):                            # a note the student put here stays
            p.unlink()
    pages = write_subject_pages(cfg, cs)

    if not every and not exams:
        write_own("Dashboard.md", empty_dashboard(cfg, attention, gaps, pages))
        write_brief(cfg, nxt, [], [], [])
        return misses, cs, sessions, errors

    live = basics.in_order([c for c in cs if c["status"] != "Fixed"], R.basics, cs)
    due = sorted([c for c in live if c["due"] <= today()], key=lambda c: (c["due"], -c["score"]))
    check = fixed_check(cs)
    L = ["---", "cssclasses: [dashboard]", "---", "# Lacuna", "", f"*Updated {nice(today())}. This page rebuilds itself; don't edit it.*", ""]
    L += countdown(ahead) + attention
    L += ["## Do this next" + (f": {nxt['name']}" if nxt else ""), "", "Your biggest gaps, weighted by how much of the exam they cover.", ""] + (targets(live[:8], cfg) if live else ["No misses logged yet."]) + [""]
    L += basics.section(R.basics, cs, live, lambda c: link(c, cfg, False), short)
    L += ["## Retest cold today", ""]
    L += ([f"- **{link(c, cfg, False)}**: {c['status'].lower()}, {c['streak']} cold in a row" for c in due[:6]]
          + ([f"- **{link(check, cfg, False)}**: fixed, and due a check that it still holds"] if check else [])
          or ["Nothing due. Retests come back 3, 10 and 30 days after each cold right answer."]) + [""]

    sure = [c for c in live if c["sure_wrong"]]
    if sure:
        L += ["## Overconfident", "", "You said you were sure, and you were wrong. These feel known, so they're the easiest to skip.", ""]
        L += [f"- **{link(c, cfg, False)}**: sure and wrong {len(c['sure_wrong'])}x, last on {short(max(c['sure_wrong']))}"
              for c in sorted(sure, key=lambda c: -len(c["sure_wrong"]))[:8]] + [""]

    if right:
        L += ["## Right so far", "", "Answered right in tutoring and never missed, newest first. Only a practice exam shows it holds.", "",
              " · ".join(c["name"] for c in sorted(right, key=lambda c: -c["last"].toordinal())[:12]) + (f" · and {len(right) - 12} more" if len(right) > 12 else ""), ""]

    un = untested(cfg, misses, results, every)
    if un:
        L += ["## Untested", "", "Little or no evidence yet, biggest share of the exam first. No misses here doesn't mean you know it.", "",
              "| System | Share of the exam | Data points |", "|---|---|---|"]
        L += [f"| {name} | {cfg['systems'][k][1]}-{cfg['systems'][k][2]}% | {n} |" for w, k, name, n in un] + [""]

    agg = []
    for k, v in cfg["systems"].items():
        g = [c for c in cs if c["system"] == k]
        if g:
            agg.append((sum(c["score"] for c in g), v[0], f"{v[1]}-{v[2]}%", sum(len(c["rows"]) for c in g),
                        sum(c["status"] in ("Open", "Didn't transfer") for c in g), len(g)))
    if agg:
        L += ["## By system", "", "| System | Share of the exam | Misses | Still open | Priority |", "|---|---|---|---|---|"]
    top = max([a[0] for a in agg] or [1]) or 1
    for s, name, share, n, op, tot in sorted(agg, reverse=True):
        L.append(f"| [[Weak Spots/{page(name)}\\|{name}]] | {share} | {n} | {op} of {tot} | {'█' * max(1, round(10 * s / top))} |")
    L += ["", "Every miss by block, and your notes: " + subject_links(pages), ""]

    err = collections.Counter(r["error"] for r in misses if r["error"])
    if err:
        tot = sum(err.values())
        L += ["## How you lose points", "", "| Why | Misses | Share |", "|---|---|---|"]
        L += [f"| {ERRORS.get(k, k)} | {v} | {100 * v / tot:.0f}% |" for k, v in err.most_common()] + [""]
        if err.get("wrong-branch", 0) + err.get("misread", 0) > err.get("knowledge", 0):
            L += ["More of your misses are reasoning than missing facts. More content won't fix that; drilling the decision will.", ""]

    cal = calibration(results, misses)
    if sum(cal.values()):
        def rate(conf):
            r, w = cal[(conf, True)], cal[(conf, False)]
            return f"{r} of {r + w} right ({100 * r / (r + w):.0f}%)" if r + w else "no answers yet"
        L += ["## How sure you were", "", f"- **Sure:** {rate('sure')}", f"- **Unsure:** {rate('unsure')}",
              f"- **Guessed and got it right:** {cal['guessed']}. A guess earns no retest credit until you get it right cold.", ""]

    if exams:
        L += ["## Practice and real scores", "", "| Date | Exam | Kind | Score | Conditions |", "|---|---|---|---|---|"]
        alike = collections.Counter((e["d"], str(e["exam"]).lower()) for e in exams)      # two subjects can each have a "Quiz 1"
        L += [f"| {short(e['d'])} | {cell(e['exam'])}{' (' + cell(e['subject']) + ')' if alike[e['d'], str(e['exam']).lower()] > 1 and e.get('subject') else ''} | {e['kind']} | {e['s']:g} | {cell(e.get('conditions') or '')} |"
              for e in sorted(exams, key=lambda e: e["d"], reverse=True)[:10]]
        drops = []
        for e in [x for x in exams if x["kind"] == "real"]:
            forms = [x["s"] for x in exams if x["kind"] == "form" and x["subject"] == e["subject"] and x["d"] <= e["d"]]
            if forms:
                drops.append(sum(forms) / len(forms) - e["s"])
        if drops:
            L += ["", f"Your real exams have come in **{sum(drops) / len(drops):.0f} points below** your practice average. Only timed, unassisted, never-seen forms predict anything."]
        L += [""]

    L += gaps_section(gaps)

    L += ["## Recent sessions", ""]
    L += [f"- [[Sessions/{log_name(p)}|{log_name(p)}]]: " + ", ".join(f"{v} {k.lower()}" for k, v in n.items())
          for p, d, n in sorted(sessions, key=lambda x: x[1], reverse=True)[:5]] or ["None yet. Say \"teach me\" to start one."]
    log = ROOT / "Tutor/Coach Log.md"
    if log.exists():
        m = re.search(r"^## (.+?)\n(.*?)(?=^## |\Z)", read_text(log) or "", re.S | re.M)
        if m:
            L += ["", f"> [!tip] Latest weekly review: {m.group(1).strip()}"] + ["> " + x for x in m.group(2).strip().splitlines()]
    L += ["", "---", "[[Start Here]] · [[Tutor/Plan|Plan]] · [[Tutor/Rules|Rules]] · [[Tutor/Playbook|Playbook]] · [[Tutor/Error Types|Error types]]"]
    write_own("Dashboard.md", L)

    where, by = in_your_notes(cs, R.notes), {c["slug"]: c for c in cs}
    on = basics.shown(R.basics, cs)
    for k, v in cfg["systems"].items():
        g = [c for c in cs if c["system"] == k]
        if not g:
            continue
        o = [f"# {v[0]}", "", f"*About {v[1]}-{v[2]}% of the exam. Most important first. This page rebuilds itself.*", ""]
        for c in g:
            o += [f"## {c['name']}", "", f"**{c['status']}** · {', '.join(sorted(c['subjects']))} · code `{c['slug']}` · next cold retest {short(c['due'])}", "",
                  where[c["slug"]], "", f"> {pick(c)[0]}", ""]
            for label, codes in (("Rests on: ", [b for b in on if c["slug"] in on[b]]), ("Under: ", on.get(c["slug"], []))):
                o += [label + " · ".join(link(by[x], cfg, False) for x in codes), ""] if codes else []
            if not c["rows"]:
                o += ["Missed in tutoring. What you picked wasn't kept." if c["wrong"] else "Guessed or needed a hint, but not missed.", ""]
                continue
            o += ["| You picked → answer | Rule | Why missed | From |", "|---|---|---|---|"]
            o += [f"| {cell(r['picked_to_answer'])} | {cell(r['rule'])} | {r['error'] or '?'} | {cell(r['source'])}{' Q' + r['q'] if r['q'] else ''} |" for r in c["rows"]] + [""]
        write_page(ws / f"{page(v[0])}.md", "\n".join(o))
    first = {}
    for r in [*misses, *results]:
        for x in {r["concept"], r.get("code", r["concept"])}:
            first[x] = min(r["d"], first.get(x, r["d"]))
    roots = basics.for_brief(R.basics, R.looked, every, live, {k for k, d in first.items() if d == today()}, today(),
                             lambda c: pick(c)[0] + (f" (picked: {pick(c)[1].split('→')[0].strip()})" if "→" in pick(c)[1] else ""), short)
    write_brief(cfg, nxt, live, due, right, check, roots)
    return misses, cs, sessions, errors


def misses_note_name(subject):
    from organize import shorten
    return shorten(re.sub(r'[\\/:*?"<>|#^\[\]]+', "-", subject).strip(" -.")) + " misses"


def subject_links(pages):
    return " · ".join(f"[[Weak Spots/{f}|{name}]]" for name, f in pages)


def write_subject_pages(cfg, cs):
    """One page per subject: every note the student has on it, by kind, and every miss, grouped by block (the practice
    exam, quiz or tutoring day), newest first, each topic linked to its Weak Spots section. Notes in no subject go on a
    "Not filed" page. Every link is made from where the files are now, so a moved or renamed note is right again after
    the next rebuild. These pages stay out of Sources/, where naming a gap would make it look covered.
    Returns [(subject, page name)]."""
    import organize
    subs, every = organize.subjects(cfg), organize.notes()
    big, names = organize.big_subjects(every), {}

    def subject(name):
        """One page per subject, however it was typed: "psych", "Psychiatry" and "psychiatry" share it."""
        name = organize.same_subject(name, subs) or name
        return names.setdefault(misses_note_name(name).lower(), name)

    topic = {c["slug"]: c for c in cs}
    by = collections.defaultdict(lambda: collections.defaultdict(list))
    for c in cs:
        for r in c["rows"]:
            by[subject(r["subject"] or "General")][r["source"] or "Unnamed block"].append(r)
    have, loose = collections.defaultdict(lambda: collections.defaultdict(list)), []
    for rel in every:
        parts = Path(rel).parts
        if len(parts) < 3 or parts[1].lower() == "general":
            loose.append(rel)
        else:
            have[subject(parts[1])][organize.filed(rel, big) or "Not sorted yet"].append(rel)

    ws, pages = ROOT / "Weak Spots", []
    if by or have or loose or cs:
        ws.mkdir(exist_ok=True)
    elif ws.is_dir() and not any(ws.iterdir()):
        ws.rmdir()                                       # nothing to show yet, so no empty folder either
    for name in sorted(set(by) | set(have)):
        blocks, kinds = by.get(name, {}), have.get(name, {})
        n = sum(len(rows) for rows in blocks.values())
        o = [f"# {name} misses", "",
             f"*Generated by Lacuna from your notes, `System/misses.csv` and your tutoring logs. Don't edit this page: it is rebuilt every time "
             f"a block is logged, and edits are lost. Your own notes belong in `Sources/`.*", ""]
        if kinds:
            o += ["## Your notes", ""]
            order = list(organize.KINDS)
            for k in sorted(kinds, key=lambda k: (k == "Not sorted yet", k != "Notes", order.index(k) if k in order else len(order), k)):
                o += [f"**{k}:** " + " · ".join(note_link(r) for r in kinds[k]), ""]
        o += [f"{n} miss{'es' if n != 1 else ''} in {len(blocks)} block{'s' if len(blocks) != 1 else ''}, newest first. "
              f"Each topic links to its Weak Spots section." if n else "No misses logged yet.", ""]
        for source, rows in sorted(blocks.items(), key=lambda kv: (max(r["d"] for r in kv[1]), kv[0]), reverse=True):
            o += [f"## {cell(source)}", "", f"*{short(max(r['d'] for r in rows))} · {len(rows)} miss{'es' if len(rows) != 1 else ''}*", "",
                  "| Q | Topic | Status | You picked → answer | Rule | Why missed |", "|---|---|---|---|---|---|"]
            def qkey(r):
                return (0, int(r["q"]), "") if r["q"].isdecimal() else (1, 0, r["q"])
            for r in sorted(rows, key=qkey):
                c = topic[r["concept"]]
                o.append(f"| {cell(r['q'])} | {link(c, cfg)} | {c['status']} | {cell(r['picked_to_answer'])} | {cell(r['rule'])} | {r['error'] or '?'} |")
            o.append("")
        write_page(ws / f"{misses_note_name(name)}.md", "\n".join(o))
        pages.append((name, misses_note_name(name)))
    if loose:
        write_page(ws / "Not filed.md", "\n".join(
            ["# Not filed", "", "*Generated by Lacuna. These notes aren't in a subject yet. Search still finds them. Say \"organize my vault\" to file them.*", ""]
            + [f"- {note_link(r)}" for r in loose]) + "\n")
        pages.append(("Not filed", "Not filed"))
    return pages


def write_brief(cfg, nxt, live, due, right=(), check=None, roots=()):
    """Plain-text brief any AI tool can read: what to retest, what to drill, and the codes to log with."""
    b = [f"Lacuna brief, {today().isoformat()}", ""]
    b.append(f"NEXT EXAM: {nxt['name']}, {nxt['date']}, {(dt.date.fromisoformat(nxt['date']) - today()).days} days." if nxt else "NEXT EXAM: no date set (edit System/config.json).")
    b += ["", "RETEST COLD FIRST (2 or 3 per session, no warning, trap in the choices)"]
    b += [f"- [{c['slug']}] {pick(c)[0]}" for c in due[:8]] or ["- Nothing due."]
    if check:
        b += ["", "CHECK ONE FIXED TOPIC (after the retests)", f"- [{check['slug']}] {pick(check)[0]}"]
    b += roots
    b += ["", "DRILL THESE (most important first). Log with the code in [brackets]."]
    for i, c in enumerate(live[:12], 1):
        rule, swap = pick(c)
        b.append(f"{i}. [{c['slug']}] {rule}" + (f" TRAP: {swap.split('→')[0].strip()}." if "→" in swap else ""))
    if right:
        b += ["", "RIGHT SO FAR, never missed. Log with these codes too: " + ", ".join(c["slug"] for c in right[:30])]
    if not live:
        b.append("No misses yet. Ask what they want to study, or start with the biggest system on the blueprint.")
    b += ["", "SYSTEM CODES for new topics: " + ", ".join(cfg["systems"]),
          "ERROR TYPES: " + ", ".join(ERRORS),
          "ASK HOW SURE THEY ARE with each question: " + ("yes" if cfg.get("ask_confidence", True) else "no"),
          "", "Log format and tutoring rules: Tutor/Rules.md and Sessions/_template.md (with the plugin, in the plugin folder)."]
    write_own("System/brief.md", b)


# ---------------------------------------------------------------- entry points

def hello(cfg):
    """Printed into an AI session when it opens in this vault. Kept short: it costs tokens every time."""
    if (ROOT / ".lacuna/dev-mode").exists():
        print("Lacuna source repo (developer copy). Follow .lacuna/CLAUDE.md. Don't run student setup or tutoring here unless asked.")
        return 0
    if cfg is None:
        print("Lacuna is not set up yet. Before anything else, run the first-run setup with the user in this chat: follow the lacuna-setup skill (.claude/skills/lacuna-setup/SKILL.md). The vault's rules are in AGENTS.md.")
        return 0
    notes = []
    import organize
    inbox = organize.waiting()
    if inbox:
        notes.append(f"{len(inbox)} file(s) waiting in Inbox (run {command('ingest')})")
    tp = ROOT / "System/tidy-report.md"
    if tp.exists() and any(x.startswith("- ") for x in tp.read_text(encoding="utf8").splitlines()):
        notes.append("housekeeping items in System/tidy-report.md (lacuna-tidy, after the user's request, never mid-tutoring)")
    import newer
    news = newer.tell(cfg)
    if news:
        notes.append(news)
    newer.check_soon(cfg)
    # AGENTS.md is the only rules file. Older Claude Code versions, and a folder with its own CLAUDE.md, don't load it by themselves.
    rules = "AGENTS.md" if vault.HOME == ROOT else "the Lacuna rules above"
    print(f"Lacuna vault: follow {rules}." + (" Also: " + "; ".join(notes) + "." if notes else ""))
    return 0


# What the plugin tells the AI in a vault made from the ZIP. Students never type a command: they say it in words.
MOVE_HINT = ("Lacuna plugin: the Lacuna plugin is installed, but this vault still runs its own copy of Lacuna's files. "
             "When the student asks to move to the plugin or to update Lacuna (in any words), offer to move this vault "
             "onto the plugin: a one-time step that removes only Lacuna's own copies, never their notes, misses, scores "
             "or settings, and after which Lacuna updates with the plugin. Do it yourself, never mid-quiz: run "
             "{migrate} --check, tell them in plain words what it would remove and what stays, and after their OK run "
             "{migrate}. If they'd rather not, update this copy as this vault's own rules say.")


def plugin_hello():
    """The plugin's session-start hook. It runs in every project, so it says nothing outside a Lacuna vault."""
    if (ROOT / ".lacuna/dev-mode").exists():
        return 0
    try:
        cfg = load_cfg()
    except SystemExit:                                   # a typo in the settings: the AI has been told what to fix
        return 0
    if (ROOT / "System/lacuna.py").exists():
        # A vault from the ZIP: it keeps using its own copy, and its own hook already greets the AI.
        if cfg is not None and ROOT != vault.HOME:
            print(MOVE_HINT.format(migrate=f'python3 "{vault.CODE / "migrate.py"}"'))
        return 0
    if cfg is None:
        return 0
    print((vault.HOME / "AGENTS.md").read_text(encoding="utf8"))
    print(f"\nLACUNA PLUGIN FOLDER: {vault.HOME}\nThis vault uses the plugin. Wherever these rules say "
          f"`python3 System/<name>.py`, run `python3 \"{vault.CODE}/<name>.py\"` here instead; any other Lacuna "
          f"file this folder doesn't have is under the plugin folder.\n")
    return hello(cfg)


def main(argv):
    if argv[:1] == ["plugin-hello"]:
        return plugin_hello()
    if argv[:1] == ["setup"]:
        return setup(argv[1:])
    cfg = load_cfg()
    if argv[:1] == ["hello"]:
        return hello(cfg)
    if cfg is None:
        if sys.stdin.isatty():
            print("No setup found, so let's do that first.")
            return setup([])
        print(f"PROBLEM: Lacuna isn't set up yet. Run: {command()} setup")
        return 1
    if argv[:1] == ["check"]:
        errors = read(cfg).errors
        print(f"Checked. {len(errors)} problem(s).")
    else:
        with vault.one_at_a_time():
            misses, cs, ss, errors = build(cfg)
        _, nxt = next_exam(cfg)
        import newer, organize
        newer.check_soon(cfg)                            # an AI without Claude's session note runs this first
        unfiled = len(organize.unfiled_notes())
        print(f"Built: {len(misses)} misses, {len(cs)} topics, {len(ss)} sessions." + (f" Next exam: {nxt['name']} {nxt['date']}." if nxt else ""))
        if unfiled:
            print(f"{unfiled} note(s) aren't filed yet. When the student isn't mid-session, offer to organize them (lacuna-organize skill).")
        import ingest
        lost = ingest.lost_numbers()
        if lost:
            print(lost)
    for e in errors:
        print("PROBLEM:", e)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
