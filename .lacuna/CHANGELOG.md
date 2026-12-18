# Changelog

All notable changes to Lacuna. Versions follow [semantic versioning](https://semver.org).

## [0.2.0] - 2026-12-18

### Added
- Search finds a topic under all its names by itself. `System/find.py "MI"` also searches "myocardial infarction" and "heart attack", and the other way round, and prints the names it added on an "Also searched:" line. The tutor no longer has to remember to type every name.
- The other names come from three places: `System/synonyms.txt`, a starter list of about 200 common abbreviations and synonyms (written fresh from general medical knowledge; updates replace it); `System/my-synonyms.txt`, your own list, which updates never touch; and abbreviations your notes spell out themselves, like "diabetic ketoacidosis (DKA)".
- Plurals ("SSRIs"), apostrophes ("Ringer's") and prefixes written both ways ("non-sustained", "nonsustained") now match.
- Abbreviations that are everyday words ("ALL", "AS") only count in capitals, and ones with two meanings ("MS") search both but are never added to a search for either full name.
- When nothing matches, the `GAP` line `find.py` prints carries every name it tried, so the gap clears once a note covers any of them. Old gaps logged under an abbreviation alone now clear by themselves.

### Changed
- The plain-text version of the method for ChatGPT, Gemini and other AI tools moved from `Tutor/Prompts/` to `Tutor/Skills/`. The files are unchanged; `AGENTS.md`, setup, the README, the site and the dashboard tips now point to the new folder. If your vault still has a `Tutor/Prompts/` folder from an older version, you can delete it.
- `AGENTS.md`, the tutor skills, the method doc and the site's Technicals page describe the new search. Typing extra names after ` | ` still works for names no list knows.

## [0.1.2] - 2026-12-18

### Fixed
- One rules file for every AI: the vault's rules now live only in `AGENTS.md`, which Claude Code, Codex, Cursor and other tools read by themselves. The separate `CLAUDE.md` is gone, so the two can no longer drift apart. The rules were checked against the current scripts and skills: the folder table now lists `Archive/`, `System/tidy-report.md`, `System/review-queue.md` and the tutor's status docs, and the v0.1.1 search rules (search every name at once, log a gap only when every name misses) are unchanged.
- The session start message now points the AI to `AGENTS.md`, for older Claude Code versions and folders that already had a `CLAUDE.md` of their own.
- The setup sentence on the site and in the README now says "read AGENTS.md".

## [0.1.1] - 2026-12-17

### Fixed
- Abbreviations no longer cause false Notes gaps. Note search matches words exactly, so a search for "MI" missed a note that says "myocardial infarction" and logged a gap the notes already covered. `System/find.py` now takes several names in one search ("MI | myocardial infarction | heart attack"), and the tutor always searches the abbreviation, the full term and common synonyms together. It logs a gap only when every name misses.
- A Notes gap clears when a note covers any of its names. To clear an old gap logged under an abbreviation, the tutor logs `GAP | <old name> | <name the notes use>`.

## [0.1.0] - 2026-12-14

First public release.

### Added
- Obsidian vault template with Dashboard, Weak Spots pages, Inbox, Sources, Sessions and Tutor folders.
- The repo's top level is the vault: download Lacuna into a folder and that folder is your vault. Developer files and the website live in the hidden `.lacuna/` folder.
- First-run setup happens in the AI chat, with no terminal: a folder-safety check, a Python check, the questions (exam, date, systems and weights, sources owned, AI tool, confidence), then opening the folder in Obsidian and keeping the AI attached to it. `python3 System/lacuna.py setup` still works in a terminal.
- Engine (`System/lacuna.py`, Python 3.9+, no installs): topic status, spaced cold retests, priority weighted by exam share.
- Guesses count differently: `GUESSED` results earn no credit; optional `sure` / `unsure` on every answer; Overconfident list and a "How sure you were" section.
- Tutor cites your notes: `System/find.py` prints `file:line` for every passage and says "not in your notes" when nothing matches; `GAP` lines feed a Notes gaps list that clears itself.
- Untested systems section, biggest share of the exam first.
- `System/log.py` (validated session logging), `System/ingest.py` (Inbox to notes), `System/tidy.py` (housekeeping report).
- Claude skills: socratic-tutor, lacuna-setup, lacuna-tutor, lacuna-sync, lacuna-coach, lacuna-tidy, hy-source-outline, incorrects-merger, core-pass-layer, practice-exam-converter.
- Plain prompts for other AI tools.
- `lacuna.zip` attached to every GitHub Release (website left out); the site's Download ZIP links to the latest one.
- The website works on phones: the layout fits 360px screens, the menu bar stays readable while scrolling, and buttons are easy to tap.
- Three sample topic notes and a demo ledger; say "show me a demo" for a separate demo vault.
- Content check (`.lacuna/scripts/content_check.py`), pre-commit hook and CI; CI also builds the website and checks it loads nothing from another server.
- Tests that fail if anything saves the vault's full path, so the folder can be moved or renamed any time.
- Website (`.lacuna/site`, React + Vite): home, install guide and technicals, with Lacuna's own videos served locally and security headers for Cloudflare Pages.
