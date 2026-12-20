---
name: log-misses
description: Log a practice exam or question block in Lacuna, tagging every miss with why it was missed, then rebuild the Dashboard.
argument-hint: "[what you took, and how: timed? any lookups?]"
disable-model-invocation: true
---

Log the student's results with the `lacuna-sync` skill (and `practice-exam-converter` for a practice exam's incorrects). Lacuna's rules are in `AGENTS.md` (in this folder for a ZIP vault, otherwise `${CLAUDE_PLUGIN_ROOT}/AGENTS.md`); follow them. Run its scripts with `lacuna` (or `python3 "${CLAUDE_PLUGIN_ROOT}/bin/lacuna"` if the shell can't find it), or as `python3 System/<name>.py` in a folder that has its own `System/lacuna.py`.

What they said: $ARGUMENTS
Results can be an attached export, a file in `Inbox/`, or misses typed in chat. Ask how they took it (timed, alone, no lookups?) if they haven't said, because it decides whether the score counts. Never invent a score.
