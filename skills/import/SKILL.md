---
name: import
description: Brings new study notes into a Lacuna study vault, from files attached in chat or dropped in Inbox/, turning each into a searchable note and keeping the original in Library/. Use for /import, or when a student in a Lacuna vault attaches notes, a handout or a review-book PDF, or says "process my inbox".
argument-hint: "[file names, or nothing for everything in Inbox]"
---

Bring the student's files into the vault. Lacuna's rules are in `AGENTS.md` (in this folder for a vault made from the ZIP, otherwise `${CLAUDE_PLUGIN_ROOT}/AGENTS.md`); follow them. Run its scripts from this folder as `python3 "${CLAUDE_PLUGIN_ROOT}/System/<name>.py"`, or as `python3 System/<name>.py` if this folder has its own `System/lacuna.py`. Follow its **New files** section.

1. Save a copy of every file attached in this chat to `Inbox/`.
2. Run `ingest.py`. It files what it can by name.
3. For each NEEDS A PLACE line, use the `lacuna-organize` skill: look, set, show the plan, and move only after a yes.
4. If it prints a CLEAN-UP PLAN for a PDF, show that list word for word and ask before running `clean.py "<note>" --yes`. Never run `--yes` without their OK.
5. If it or `organize.py` prints NO RESULTS IN IT?, settle the notes with no exam results or misses in them the way it says.
6. Say in one line what became which note, and that the originals are in `Library/`.

Files named: $ARGUMENTS
Only material the student owns goes in, and nothing about a real patient.
