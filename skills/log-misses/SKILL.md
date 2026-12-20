---
name: log-misses
description: Logs a practice exam or question block in a Lacuna study vault, tagging every miss with why it was missed, then rebuilds the Dashboard. Use for /log-misses, or when a student in a Lacuna vault shares practice exam results, a question-block export or a list of misses, or says "log this form" or "sync".
argument-hint: "[what you took, and how: timed? any lookups?]"
---

Log the student's results with the `lacuna-sync` skill (and `practice-exam-converter` for a practice exam's incorrects). Lacuna's rules are in `AGENTS.md` (in this folder for a vault made from the ZIP, otherwise `${CLAUDE_PLUGIN_ROOT}/AGENTS.md`); follow them. Run its scripts from this folder as `python3 "${CLAUDE_PLUGIN_ROOT}/System/<name>.py"`, or as `python3 System/<name>.py` if this folder has its own `System/lacuna.py`.

What they said: $ARGUMENTS
Results can be an attached export, a file in `Inbox/`, or misses typed in chat. Ask how they took it (timed, alone, no lookups?) if they haven't said, because it decides whether the score counts. Never invent a score.
