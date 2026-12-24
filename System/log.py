#!/usr/bin/env python3
"""Saves tutoring results the moment they're graded, so a session that just stops is still logged.

  python3 System/log.py psych "WRONG | lithium-toxicity | picked haloperidol | sure" "CORRECT | nms | cold"

Adds the lines to today's log, Sessions/YYYY-MM-DD <subject>.md. Characters a file name can't have
become a dash, so OB/GYN is saved in "... OB-GYN.md". Every line is checked first;
if any line is wrong, nothing is saved and it says why. Line formats are in Sessions/_template.md.
Then it rebuilds the Dashboard, Weak Spots and brief, so they always include the last answer.
"""
import datetime as dt, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lacuna, organize  # noqa: E402

TEMPLATE_HEAD = "# Session {date} {subject}\n\nwhere: {where}\n\n"


def main(argv):
    if len(argv) < 2 or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 2
    cfg = lacuna.load_cfg()
    if cfg is None:
        print(f"NOTHING SAVED: Lacuna isn't set up yet. Run: {lacuna.command()} setup")
        return 1
    subject, lines = argv[0].strip(), [a.strip() for a in argv[1:] if a.strip()]
    misses, *_ = lacuna.load(cfg)
    known = {r["concept"] for r in misses}
    out, problems, twins = [], [], []
    for raw in lines:
        line = lacuna.clean_line(raw if raw.lstrip().startswith(("-", "*")) else "- " + raw)
        r = lacuna.parse_result(line, cfg["systems"])
        if r is None or r[0] is None:
            problems.append(f"{raw!r}: {r[1] if r else 'not a result line (CORRECT, GUESSED, HINT, WRONG, FORM-OK, NEW or GAP)'}")
            continue
        kind, f = r
        if kind == "NEW":
            if f["concept"] not in known:
                import tidy
                twins += [(f["concept"], k) for k in known if tidy.topic_key(k) == tidy.topic_key(f["concept"])]
            known.add(f["concept"])
        elif kind != "GAP" and f["concept"] not in known:
            problems.append(f"{raw!r}: '{f['concept']}' isn't a topic yet. Use NEW | subject | system | code | picked → answer | rule | error type")
            continue
        out.append(line)
    if problems:
        print("NOTHING SAVED. Fix these and run it again:")
        for p in problems:
            print("  - " + p)
        return 1
    day = lacuna.today().isoformat()
    path = lacuna.ROOT / "Sessions" / f"{day} {organize.safe_name(' '.join(subject.split()))}.md"
    path.parent.mkdir(exist_ok=True)
    if not path.exists():
        path.write_text(TEMPLATE_HEAD.format(date=day, subject=subject, where="AI tutor"), encoding="utf8")
    with open(path, "a", encoding="utf8") as f:
        f.write("\n".join(out) + "\n")
    print(f"SAVED {len(out)} line(s) to Sessions/{path.name}")
    for new, old in twins:
        print(f"NOTE: {new} looks like the topic already logged as {old}. If it's the same, use {old} from now on.")
    try:
        lacuna.build(cfg)
    except Exception as e:                               # the answer is already saved: never report it as lost
        print(f"NOTE: the answer is saved, but the Dashboard couldn't be rebuilt ({e}). Run: {lacuna.command()}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
