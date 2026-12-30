#!/usr/bin/env python3
"""Lacuna's save guard: a Claude Code Stop hook that keeps graded answers from going unsaved.

Students often just stop mid-session, so the tutor saves every graded answer with System/record.py
the moment it's graded. This hook checks that it did. Each time Claude finishes a reply it reads
the session's transcript (the path Claude Code passes in), and during tutoring, once the student
has answered SEVERAL times since the last save, it tells Claude to save before it stops.

- Only in a Lacuna vault (a folder Lacuna set up), and only once tutoring has started
  (a tutor skill or /quiz). Anywhere else it does nothing.
- It asks once per stretch: if Claude has nothing to save (it was only teaching), the next stop
  goes through, and the count starts again.
- It reads the transcript only to count; it writes nothing, keeps nothing and sends nothing.
Standard library only, so it runs on any Python 3.9+.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vault import is_vault  # noqa: E402

SEVERAL = 3
TUTOR_SKILLS = ("lacuna-tutor", "socratic-tutor", "quiz")
REASON = ("Lacuna save guard: the student has answered {n} times in this tutoring session since the last "
          "save. Save every graded answer that isn't saved yet now, with one System/record.py call holding a list "
          "of them, follow-up answers included, without mentioning it to the student. If none of "
          "those replies was a graded answer (you were only teaching), say nothing about this and stop.")


def in_vault(start):
    return any(is_vault(d) for d in (start, *start.parents))


def blocks(entry):
    msg = entry.get("message") or {}
    content = msg.get("content")
    if isinstance(content, str):
        return [{"type": "text", "text": content}]
    return content if isinstance(content, list) else []


def was_saved(result):
    """Whether what record.py or log.py printed says that an answer or an exam was saved, and nothing was refused. Settling
    a topic or a link is saved too, but says nothing about the answers."""
    said = result.get("content")
    if isinstance(said, list):
        said = "\n".join(str(b.get("text", "")) for b in said if isinstance(b, dict))
    said = str(said or "")
    return bool(re.search(r'"saved":\s*true[^{}]*?"(?:id|misses)":|^SAVED \d', said, re.M)) and not re.search(r'"saved":\s*false', said)


def events(transcript):
    """The transcript as a list of: 'tutor' (tutoring started), 'saved' (record.py or log.py said so), 'answer' (the student wrote)."""
    out, saving = [], set()
    for line in transcript.read_text(encoding="utf8", errors="replace").splitlines():
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        kind = entry.get("type")
        if kind != "assistant" and "Lacuna save guard:" in line:
            out.append("saved")                  # this guard already reminded: start counting again
            continue
        for b in blocks(entry):
            if not isinstance(b, dict):
                continue
            if kind == "assistant" and b.get("type") == "tool_use":
                inp = b.get("input") or {}
                if b.get("name") == "Skill" and str(inp.get("skill", "")).split(":")[-1] in TUTOR_SKILLS:
                    out.append("tutor")
                elif b.get("name") in ("Bash", "PowerShell") and any(f"{s}.py" in str(inp.get("command", "")) for s in ("record", "log")):
                    saving.add(b.get("id"))
            elif b.get("type") == "tool_result" and b.get("tool_use_id") in saving:
                if was_saved(b):
                    out.append("saved")
            elif kind == "user" and b.get("type") == "text" and not entry.get("isMeta"):
                text = b.get("text", "")
                if "<command-name>" in text:
                    if any(f"{s}</command-name>" in text for s in TUTOR_SKILLS):
                        out.append("tutor")
                elif text.strip():
                    out.append("answer")
    return out


def unsaved_answers(evs):
    if "tutor" not in evs:
        return 0
    start = max(i for i, e in enumerate(evs) if e in ("tutor", "saved"))
    # The message that started tutoring ("quiz me") isn't an answer.
    return sum(1 for e in evs[start + 1:] if e == "answer")


def main():
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return 0
    if data.get("stop_hook_active"):
        return 0
    cwd = Path(data.get("cwd") or ".").resolve()
    transcript = Path(data.get("transcript_path") or "")
    if not in_vault(cwd) or not transcript.is_file():
        return 0
    n = unsaved_answers(events(transcript))
    if n >= SEVERAL:
        print(json.dumps({"decision": "block", "reason": REASON.format(n=n)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
