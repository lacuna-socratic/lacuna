# Lacuna vault (for AI tools that read AGENTS.md)

Read `CLAUDE.md` in this folder: it has the full rules, and they apply to every AI tool, not only Claude.

## First run
If `System/config.json` doesn't exist, set the vault up before anything else, in chat, one question at a time. Follow `.claude/skills/lacuna-setup/SKILL.md` from start to finish: the folder check, Python, the questions (then `python3 System/lacuna.py setup --answers System/.answers.json`), opening the folder in Obsidian, and keeping this AI attached to the folder. The student never needs a terminal; you run the commands.

If `.lacuna/dev-mode` exists, this is a contributor's copy of the Lacuna repo: follow `.lacuna/CLAUDE.md` instead.

## Where sessions happen
Every study session must run in an AI chat or project attached to this folder. Answers given anywhere else aren't saved, so the Dashboard can't learn from them. Remind the student of this if they seem to be working somewhere else.

## Files the student attaches in chat
Save a copy to `Inbox/`, then run `python3 System/ingest.py` so it becomes a note in `Sources/`. Never put anything about a real patient in the vault.

## Skills and prompts
If your tool can't load the skills in `.claude/skills/`, use the plain prompts in `Tutor/Prompts/` instead:
- `tutor.md` for tutoring, with `System/brief.md` pasted under it
- `log-format.md` for how to write results so `System/lacuna.py` can read them
- `outline.md`, `merge-incorrects.md`, `convert-practice-exam.md`, `core-pass.md` and `weekly-review.md` for the rest of the method

Commands say `python3`; on Windows use `py -3` or `python` if that fails. Save results with `python3 System/log.py <subject> "RESULT | code | note"` after every graded answer, then run `python3 System/lacuna.py`.
