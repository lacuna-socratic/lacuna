# Changelog

All notable changes to Lacuna. Versions follow [semantic versioning](https://semver.org).

## [0.5.0] - 2026-12-21

### Added
- **Move to the plugin in plain words.** With the plugin installed, open a vault made from the ZIP and say "move my vault to the plugin", or just "update Lacuna". Claude shows what it would remove (only Lacuna's own copied files), asks first, and does the rest. No command to remember. Tested on vaults from every release back to v0.1.0.
- **Any exam or subject.** Setup now asks what you're studying for and treats Step 2 CK, COMLEX and the clerkship shelves as a ready-made preset. For anything else it asks for the exam's main topic areas and tracks those.

### Changed
- Updating the plugin works whichever marketplace it came from, including Anthropic's plugin directory: say "update Lacuna" and Claude finds it and updates it.
- The plugin's description, keywords and README describe Lacuna as a study tool for any exam.
- The install command is written in full: `/plugin install lacuna@lacuna-socratic`.

## [0.4.0] - 2026-12-20

### Added
- **Lacuna is a Claude Code plugin.** In Claude Code or Claude's Code tab, type `/plugin marketplace add lacuna-socratic/lacuna`, then `/plugin install lacuna`. Open any folder and type `/lacuna setup`: the same questions as before, and the folder then holds only your own notes, misses, sessions, scores, settings, Weak Spots, Dashboard, Start Here and Tutor files. The tutor, scripts, skills and rules stay in the plugin, and Lacuna updates through Claude Code.
- **Commands.** `/lacuna setup`, `/lacuna status`, `/lacuna update`, `/lacuna migrate`, `/quiz`, `/log-misses` and `/import`. Plain words ("teach me", "sync") still work.
- **`/lacuna migrate`** moves a vault made from the ZIP onto the plugin. It shows what it would remove and asks first, then removes only Lacuna's own copied files that are still exactly as a release shipped them. Anything you changed stays where it is and is listed, and your notes, sessions, misses, scores, settings, Weak Spots, Archive, Start Here, Dashboard, Tutor files and Obsidian settings are never touched. Tested from every release back to v0.1.0.
- The plugin's session-start hook stays silent outside a Lacuna vault. In a plugin vault it gives the AI Lacuna's rules, the plugin folder and the usual one-line status.
- **A save guard.** While you're being tutored, Claude can't end its turn once three or more of your answers are unsaved: it logs them first. The guard only reads the session's transcript on your computer and sends nothing anywhere.
- The plugin's commands start by themselves when what you say fits ("quiz me", "log my misses"), as well as when you type them.
- The README says what the plugin runs, and that none of it sends anything anywhere.

### Changed
- **The ZIP still works, for any AI.** It comes from the same release and leaves the plugin's parts out. A vault you don't migrate keeps working as it is, and "update Lacuna" still updates it.
- Lacuna's scripts find the vault through `System/vault.py`: the folder they're in for a ZIP vault, or the folder you're working in with the plugin. Nothing stores the vault's path.
- `AGENTS.md`, the setup skill, Start Here, the README and the site's install page describe the plugin and migrating.
- The website moved to its own repo, [lacuna-socratic/lacuna-site](https://github.com/lacuna-socratic/lacuna-site), so this repo holds only Lacuna. The release ZIP is now built by `.lacuna/scripts/release_history.py --zip` instead of `.gitattributes`, with the same contents as before.

## [0.3.1] - 2026-12-19

### Added
- **"update Lacuna".** Tell your AI "update Lacuna" and it runs `System/update.py`, which downloads the latest release and replaces only Lacuna's own files. Your notes, sessions, misses, scores, settings, synonyms, Weak Spots, Library, Archive and any file you added are never read or written. It works out which version you had, lists what it changed, and shows what's new since then.
- A Lacuna file you changed is saved to `Archive/` before it's replaced. The files meant for you to edit (`Tutor/Rules.md`, `Plan.md`, `Playbook.md`, `Coach Log.md`, Obsidian and Claude settings) stay as you left them, and the new version is saved to `Archive/` so you can compare. `--check` shows what would change without changing anything.
- Files older versions shipped and this one doesn't are cleaned up: the old `CLAUDE.md` (before v0.1.2) and `Tutor/Prompts/` (before v0.2.0). If you had changed one, it's moved to `Archive/` instead.
- **Vaults from before this version** don't have the updater yet. The first time, paste the sentence under "Update Lacuna" on the site's install page into your Lacuna chat; after that, "update Lacuna" is enough. Updating was tested from every release back to v0.1.0.
- `System/release-history.json` lists the files each release shipped, which is how the updater tells Lacuna's files from yours. `.lacuna/scripts/release_history.py` rebuilds it, and a test fails if a release is missing.

### Changed
- `AGENTS.md`, Start Here, the README and the site's install page describe updating.

## [0.3.0] - 2026-12-19

### Added
- **Your own notes come first in search.** `System/find.py` now shows your own outlines and notes first, then practice forms, misses and pattern guides, then raw books and premade decks. Which folder is which is set under `layers` in `System/config.json`: setup fills it in, you can add your own folder names, and a folder on no list sits in the middle. Vaults set up before this use the same defaults.
- The order only breaks ties between passages that match equally well, so a better match is never pushed below a worse one. Every note is still searched: a fact that is only in a book still turns up, and what counts as a Notes gap is exactly the same. When the passages shown leave out a layer, an "Also matches:" line names its best match, so nothing is hidden.
- **PDFs keep their page numbers.** A converted PDF marks each page, and search shows `p. N` next to the heading so the tutor can cite the page. Bullets the PDF split across two lines are joined back.
- **Tidying converted PDFs, only with your OK.** After converting a PDF, `ingest.py` prints a clean-up plan: the cover, copyright, social-media, blank and index pages and the running headers and footers it could leave out, with the first words of each. Nothing is left out until you say OK and your AI runs `python3 System/clean.py "<note>" --yes` (`--keep 2,7` keeps pages, `--keep-headers` keeps header lines). Every check errs toward keeping a page: a short page with a table, a number or a real sentence stays, a copyright footer on every page is not a copyright page, and an index must be in the back part of the book under an "Index" heading. `clean.py` only edits notes in `Sources/`; the original PDF in `Library/` is never changed.
- **A misses note per subject.** `Weak Spots/<Subject> misses.md` lists every miss, grouped by block (practice exam, quiz or tutoring day), newest first, each linked to its Weak Spots section. It's generated and rebuilds every time a block is logged, so it never holds anything you write. The Dashboard links to it.

### Changed
- `AGENTS.md`, the setup, sync and tutor skills, the method doc, the Inbox guide and the site's Technicals page describe the new search order, the clean-up plan and the misses notes.

## [0.2.0] - 2026-12-18

### Added
- Search finds a topic under all its names by itself. `System/find.py "MI"` also searches "myocardial infarction" and "heart attack", and the other way round, and prints the names it added on an "Also searched:" line. The tutor no longer has to remember to type every name.
- The other names come from abbreviations your notes spell out themselves, like "diabetic ketoacidosis (DKA)", and from `System/synonyms.txt`, an optional list of your own. Lacuna doesn't ship one: the tutor starts it only when a search misses a note written under another name, and updates never touch it.
- Plurals ("SSRIs"), apostrophes ("Ringer's") and prefixes written both ways ("non-sustained", "nonsustained") now match.
- Abbreviations that are everyday words ("ALL", "AS") only count in capitals, and ones with two meanings ("MS") search both but are never added to a search for either full name.
- When nothing matches, the `GAP` line `find.py` prints carries every name it tried, so the gap clears once a note covers any of them. Old gaps logged under an abbreviation now clear by themselves once the notes spell it out.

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
