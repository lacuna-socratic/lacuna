#!/usr/bin/env python3
"""Saves result lines typed or pasted as text, for an AI or a student that writes them by hand. A tutor in this folder
uses System/record.py instead, which keeps more about each answer.

  python3 System/log.py psych "WRONG | lithium-toxicity | picked haloperidol | sure" "CORRECT | nms | cold"

Adds the lines to today's log, Sessions/YYYY-MM-DD <subject>.md. Characters a file name can't have
become a dash, so OB/GYN is saved in "... OB-GYN.md". Every line is checked first;
if any line is wrong, nothing is saved and it says why. Line formats are in Sessions/_template.md.
Then it rebuilds the Dashboard, Weak Spots and brief, so they always include the last answer.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lacuna, record, tidy, vault  # noqa: E402


def check(raw, cfg, R, rules, missed, started):
    """One typed line as it will be saved, and the topic it starts with its system, if any. `missed`: topics with a NEW line just before, `started`: those with a NEW or SEEN line. Raises NotSaved with what's wrong."""
    line = lacuna.clean_line(raw if raw.lstrip().startswith(("-", "*")) else "- " + raw)
    r = lacuna.parse_result(line, cfg["systems"])
    if r is None or r[0] is None:
        raise record.NotSaved(r[1] if r else "not a result line (CORRECT, GUESSED, HINT, WRONG, FORM-OK, SEEN, FOLLOW-UP, NEW or GAP)")
    kind, f = r
    if kind == "FIX":
        raise record.NotSaved("to correct a grade, use System/record.py with action \"fix\"")
    if kind in ("GAP", "FOLLOW-UP"):
        return line, None, None
    code = lacuna.one_name(f["concept"], R.same)
    if kind in ("NEW", "SEEN"):
        rules[code] = (rules.get(code, "") + " " + f["rule"]).strip()
        return line, code, f["system"]
    if code not in rules and R.ledger_ok:
        like = record.closest(code, f["note"], rules, 5)
        raise record.NotSaved(f"'{code}' isn't a topic yet. Missed it: NEW | subject | system | code | picked → answer | rule | error type. "
                              "Right the first time: SEEN | subject | system | code | CORRECT | what it tests"
                              + (f". Or use one that's already there: {', '.join(like)}" if like else ""))
    if kind == "WRONG" and code in started and code not in missed:
        raise record.NotSaved(f"'{code}' hasn't been missed before, so its first miss needs the whole line: "
                              f"NEW | subject | system | {code} | picked → answer | rule | error type")
    if kind != "FORM-OK" and code in R.seen and code not in {m["concept"] for m in R.misses} and code not in missed:
        s = R.seen[code]
        if kind == "WRONG":
            raise record.NotSaved(f"'{code}' hasn't been missed before, so its first miss needs the whole line: "
                                  f"NEW | {s['subject']} | {s['system']} | {code} | picked → answer | {s['rule']} | error type")
        # Never missed, so it's kept as a line that older versions of Lacuna skip.
        line = " | ".join(["- SEEN", s["subject"], s["system"], code, kind, s["rule"]] + ([f["conf"]] if f["conf"] else []))
        line += f"\n  Why: {f['note']}" if f["note"] else ""
    return line, None, None


def main(argv):
    if len(argv) < 2 or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 2
    cfg = lacuna.load_cfg()
    if cfg is None:
        print(f"NOTHING SAVED: Lacuna isn't set up yet. Run: {lacuna.command()} setup")
        return 1
    subject, lines = argv[0].strip(), [a.strip() for a in argv[1:] if a.strip()]
    with vault.one_at_a_time():
        R = lacuna.read(cfg)
        rules = record.rules_of(R)
        old, out, new, problems, missed = set(rules), [], {}, [], set()
        for raw in lines:
            try:
                line, code, system = check(record.flat(raw), cfg, R, rules, missed, new)
            except record.NotSaved as e:
                problems.append(f"{raw!r}: {e}")
                continue
            out.append(line)
            if code and lacuna.parse_result(line, cfg["systems"])[0] == "NEW":
                missed.add(code)
            if code and code not in old:
                new.setdefault(code, system)
        if problems or not out:
            print("NOTHING SAVED. Fix these and run it again:")
            for p in problems or ["there's no result line"]:
                print("  - " + p)
            return 1
        try:
            path, _ = record.write_log(subject, "\n".join(out) + "\n")
        except OSError as e:
            print(f"NOTHING SAVED: the log couldn't be written ({e.strerror or e}). Is the disk full, or the file open in another program?")
            return 1
        print(f"SAVED {len(out)} line(s) to Sessions/{path.name}")
        try:
            for code, system in new.items():
                twin = next((k for k in old if tidy.topic_key(k) and tidy.topic_key(k) == tidy.topic_key(code)), None)
                if twin:
                    print(f"NOTE: {code} looks like the topic already logged as {twin}. If it's the same, use {twin} from now on.")
                ask = record.ask_about(code, R, rules, system)
                if ask:
                    print(f"SAME OR DIFFERENT? {code} is new. Closest topics: " + "; ".join(f"{c['topic']} ({c['tests']})" for c in ask["closest"]))
                    print(f"  Settle it: {lacuna.command('record')} with {{\"action\": \"topic\", \"new\": \"{code}\", \"same_as\": \"<code>\" or null}}")
            lacuna.build(cfg)
        except Exception as e:                           # the answer is already saved: never report it as lost
            print(f"NOTE: the answer is saved, but the Dashboard couldn't be rebuilt ({e}). Run: {lacuna.command()}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
