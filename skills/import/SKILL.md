---
name: import
description: Bring new notes into a Lacuna vault, from files attached in chat or dropped in Inbox/, turning each into a searchable note.
argument-hint: "[file names, or nothing for everything in Inbox]"
disable-model-invocation: true
---

Bring the student's files into the vault. Lacuna's rules are in `AGENTS.md` (in this folder for a ZIP vault, otherwise `${CLAUDE_PLUGIN_ROOT}/AGENTS.md`); follow its **Files attached in chat** section. Run its scripts with `lacuna` (or `python3 "${CLAUDE_PLUGIN_ROOT}/bin/lacuna"` if the shell can't find it), or as `python3 System/<name>.py` in a folder that has its own `System/lacuna.py`.

1. Save a copy of every file attached in this chat to `Inbox/`.
2. Run `lacuna ingest`.
3. If it prints a CLEAN-UP PLAN for a PDF, show that list word for word and ask before running `lacuna clean "<note>" --yes`. Never run `--yes` without their OK.
4. Say in one line what became which note, and that the originals are in `Library/`.

Files named: $ARGUMENTS
Only material the student owns goes in, and nothing about a real patient.
