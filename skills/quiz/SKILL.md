---
name: quiz
description: Start a Lacuna tutoring session, Socratic, one question at a time, on the weakest topic or the one named.
argument-hint: "[topic or subject]"
disable-model-invocation: true
---

Start a Lacuna tutoring session with the `lacuna-tutor` skill, which runs `socratic-tutor`. Lacuna's rules are in `AGENTS.md` (in this folder for a ZIP vault, otherwise `${CLAUDE_PLUGIN_ROOT}/AGENTS.md`); follow them. Run its scripts with `lacuna` (or `python3 "${CLAUDE_PLUGIN_ROOT}/bin/lacuna"` if the shell can't find it), or as `python3 System/<name>.py` in a folder that has its own `System/lacuna.py`.

Topic or subject asked for: $ARGUMENTS
If that's empty, take the top topic from `System/brief.md`. If `System/config.json` doesn't exist, this folder isn't set up yet: offer `/lacuna setup` first.
