# Lacuna — public repo

## What this is
Free, open-source scaffold for an AI-tutored Obsidian vault for
Step 2 CK / COMLEX Level 2 and clerkship shelf prep. Ships the METHOD
(structure, templates, engine, skills, prompts, error taxonomy), never content.

## Hard rules
- Never add third-party question-bank, review-book, flashcard-deck or
  practice-exam text: no question stems, explanations, answer keys or card exports.
- Never add patient information or rotation case details.
- Never reference or read any private vault.
- Sample notes are written fresh from public guidelines.
- No claims of score improvement anywhere.
- Run `python3 .lacuna/scripts/content_check.py` before every commit (the pre-commit
  hook does this; enable it with `git config core.hooksPath .githooks`).

## Licenses
MIT for code and skills (`LICENSE`); CC BY 4.0 for templates and docs (`LICENSE-CONTENT`).

## Architecture
The repo's top level IS the student's vault: they download Lacuna into a folder, open it in their AI, and setup runs in chat. So the root `AGENTS.md` is the tutor's instructions, not these. This file is for contributors; `.lacuna/dev-mode` (untracked, `touch` it once per clone) tells the AI and the session hook this copy is for development.
- Top level — the Obsidian vault: `Start Here.md`, `Dashboard.md`, `Sources/`, `Inbox/`, `Sessions/`, `Tutor/`, `Library/`, `.obsidian/` (`Weak Spots/` and `Archive/` are made when needed). Student data in them is gitignored.
- `System/` — the engine (Python 3.9+, stdlib only).
- `.claude/skills/` — Claude skills (SKILL.md folders); `lacuna-setup` is the whole first run.
- `System/organize.py` — files notes by subject (kind folders only for books, decks and subjects with more than 10 notes), plan first, logged, with undo. The build in `System/lacuna.py` makes every link (subject pages, topic → passage). Never create a folder or file before the student needs it.
- `Tutor/Skills/` — the same method as plain prompts for any other AI tool.
- `.lacuna/samples/` — three topic notes and a small demo ledger, written from scratch.
- `.lacuna/scripts/content_check.py` — the content check.
- `System/update.py` — the student's updater; `System/release-history.json` (built by `.lacuna/scripts/release_history.py`) lists what each release shipped.
- The website (lacunamethod.net) is its own repo, `lacuna-socratic/lacuna-site` (React + Vite, built and hosted by Cloudflare Pages).
- Releases: publishing a GitHub Release (tag `vX.Y.Z`) runs `.github/workflows/release-zip.yml`, which attaches `lacuna.zip` (built by `release_history.py --zip`, which leaves out `ZIP_LEAVES_OUT`; no export-ignore, which Anthropic's plugin directory refuses). The site's Download ZIP links to `releases/latest/download/lacuna.zip`, and GitHub counts those downloads.
- The Claude Code plugin: the repo is both the marketplace (`.claude-plugin/marketplace.json`, name `lacuna-socratic`) and the plugin `lacuna` (`.claude-plugin/plugin.json`, source `./`). Plugin-only parts: `skills/` (the `/lacuna`, `/quiz`, `/log-misses`, `/import` commands), `hooks/hooks.json` (SessionStart prints the rules, silent outside a vault (`vault.is_vault()` decides, by settings only setup writes); Stop runs `System/guard.py`, which blocks stopping while 3+ tutoring answers are unsaved). No `bin/` (claude.ai refuses it): skills call `${CLAUDE_PLUGIN_ROOT}/System/<tool>.py`. Its skills are `.claude/skills/`. The ZIP leaves the plugin-only parts out, so ZIP vaults never look like the plugin. `System/vault.py` decides where the vault is; `System/migrate.py` is `/lacuna migrate`. The plugin's `version` must equal `VERSION` in `System/update.py` (a test checks), and users only get a new plugin version when it changes.
- `.lacuna/docs/METHOD.md` — the single source for the method. `.lacuna/docs/ENGINE.md` — how the scripts connect, what each reads and writes, and what an upgrade must not break.
- `System/record.py` — `save()`, the one function every save goes through. A rule about saving goes there, not in a skill, so every AI and any later tool follows it.
- `.lacuna/private-words.txt` (untracked) — your own name, school or private project names for the content check to block. Never commit it.
- `.lacuna/tests/` — `python3 -m unittest discover -s .lacuna/tests`.
- Nothing may store the vault's full path (a test checks), so students can move the folder.

## Error taxonomy (core concept)
knowledge | misread | wrong-branch | guideline | ai-override

## Audience and voice
Med students, many non-technical. Plain language, short steps,
Mac and Windows parity. No hype.

## Workflow
- Plan mode for structural changes; stop for review between steps.
- Semantic version tags; update .lacuna/CHANGELOG.md every release.
- Each release PR: set `VERSION` in `System/update.py` and `version` in `.claude-plugin/plugin.json` to the new version and run `python3 .lacuna/scripts/release_history.py` so the updater knows every earlier release (tests check both). The file leaves out the version being built, so it stays right after tagging.
- Students update with "update Lacuna" (`System/update.py`): it replaces only files a release ships. A new student-owned file must be gitignored or live in a student folder, and a shipped file students are meant to edit goes in `YOURS_TO_EDIT`.
- Keep the README quickstart under 10 steps.
- Engine changes need a test in `.lacuna/tests/` and must stay Python 3.9-compatible with no dependencies.
