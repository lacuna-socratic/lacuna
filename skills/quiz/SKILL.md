---
name: quiz
description: Starts a Lacuna tutoring session in a Lacuna study vault, Socratic and one question at a time, on the student's weakest topic or the one they name, saving every graded answer. Use for /quiz, or when a student in a Lacuna vault says "quiz me", "teach me", "drill me on" a topic or "let's study".
argument-hint: "[topic or subject]"
---

Start a Lacuna tutoring session with the `lacuna-tutor` skill, which runs `socratic-tutor`. Lacuna's rules are in `AGENTS.md` (in this folder for a vault made from the ZIP, otherwise `${CLAUDE_PLUGIN_ROOT}/AGENTS.md`); follow them. Run its scripts from this folder as `python3 "${CLAUDE_PLUGIN_ROOT}/System/<name>.py"`, or as `python3 System/<name>.py` if this folder has its own `System/lacuna.py`.

Topic or subject asked for: $ARGUMENTS
If that's empty, take the top topic from `System/brief.md`. If `System/config.json` doesn't exist, this folder isn't set up yet: offer `/lacuna setup` first. Never tutor during a timed practice exam, graded quiz or real exam.
