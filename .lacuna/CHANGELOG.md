# Changelog

All notable changes to Lacuna. Versions follow [semantic versioning](https://semver.org).

## Unreleased

### Fixed
- **"Needs attention" stops asking about files that are done.** Every new note stayed listed as "Filed but not logged yet", even one with nothing to log, and a practice exam came back when its file was moved out of Inbox after logging. Your tutor now settles plain notes as it adds them, and a logged file stays settled.

## [0.8.0] - 2026-12-28

**Missing Link: find the one concept behind several of your misses.** Several misses can come from one basic you never got. Lacuna now looks for it, checks it, and shows the path from it. Your scores stay the same. One date changes: a Fixed topic now comes back after 60 days.

### Added
- **Missing Link.** When several of your open topics rest on one basic, your tutor suggests it and asks you about it cold. Get it right and it's dropped. Miss it and it goes on your list just above the topics that rest on it. Don't want it? Say so, and it isn't suggested again. A right answer on a basic never counts for the topics above it: each is still asked itself.
- **A study path you can see.** The Dashboard draws the basic, the topics that rest on it, where each one stands, and what to do next. Ask "what should I study?" and your tutor shows it in the chat.
- **Fixed topics come back.** A topic you've fixed is asked again after 60 days, then 120, then every 180. There's at most one a day, so a long break doesn't bring a pile. Miss it and it's open again.
- **Diagrams and footnotes from your files.** Text in PowerPoint's SmartArt diagrams and in Word and OpenDocument footnotes now comes into your notes. A chart or an embedded object in PowerPoint or Word can't be read, so it's named at the top of the note. So is a SmartArt diagram in Word.

### Changed
- **Search is faster.** With 300 long notes, a search took 1.5 seconds and now takes about 0.3. It finds the same passages. The first search after an update takes as long as before.
- **A renamed topic is easier to spot.** Your tutor now keeps two or three other names for each new topic, so it's found when it comes back under one of them.

### Fixed
- **Raised numbers in PDFs keep their raised part.** "10⁹/L" came in as "109/L". It's now "10^9/L". Where Lacuna can't be sure, it leaves the number alone and usually names it at the top of the note, so you can check the page. PDFs you already imported are checked too, and nothing is changed without your yes.
- A stray quote mark in `misses.csv` no longer hides the misses after it. The Dashboard names the line.
- "SIADH" and "siadh" are one topic. Names show common abbreviations in capitals, like "AVNRT" and "AV node", where they used to say "Avnrt". A name you set yourself in `System/config.json` still wins.
- A weight typed as "1,5" is read as 1.5.
- An exam is only called saved once it can be read back.
- The save reminder no longer counts a refused save as saved.
- Folders you made inside a subject are left as they are.

## [0.7.1] - 2026-12-26

Three fixes for wrong numbers and exam results. No topic moves, and no answer, miss or note is changed without your yes.

### Fixed
- **Raised numbers keep their raised part.** "10⁹/L", typed with a raised 9 in Word, PowerPoint, Excel, OpenDocument, RTF, a web page or an e-book, came into your notes as "109/L", so your tutor could teach a wrong number. It now reads "10^9/L", and "Na⁺" reads "Na^+". Lowered text still reads in line, like "H2O".
- **Notes you already imported are checked.** Lacuna reads your originals again and names the notes that lost a raised number. If you say yes, it corrects those lines in notes you haven't edited. In a note you have edited, it shows you which lines to check, because it can't tell your numbers from its own.
- **Two exams with one name on one day stay apart.** With a "Quiz 1" in psychiatry and a "Quiz 1" in medicine on the same day, the second was refused, or its score was left out. Now both are saved, and the Dashboard shows which subject each belongs to.
- **"Yes, two questions" no longer counts as "no".** When your AI said in a phrase that you'd looked something up, the exam was saved as if you hadn't, so those answers earned credit. Now only a clear yes or no is accepted, and nothing is saved until your AI sends one.

PDFs aren't covered: a PDF reader gives Lacuna plain text, so check a raised number against the page. Neither is text that was only nudged up by hand (Word's "Position" setting).

## [0.7.0] - 2026-12-25

**Some topics may move a little.** Follow-up questions no longer lower a topic, so new sessions score differently from old ones. Answers you already saved keep the score they had. No answer, miss or note is changed or lost.

### Added
- **Every graded answer is kept.** A right answer or a guess on a topic you'd never missed used to be refused, and follow-up questions often left no record. Now each one gets a line. The Dashboard has a new list, **Right so far**.
- **One name for each topic.** When your tutor adds a topic, Lacuna shows it the closest ones you already have, and it decides whether they're the same. If they are, their history counts as one. Your logs aren't rewritten, and a join can be undone.
- **A fuller record of each answer:** the question in short, your whole reply, why it was graded that way, the note it came from, and which AI graded it.
- **Wrong grades can be corrected.** Tell your tutor. The first line stays, with the correction under it.
- **PowerPoint, Excel and more.** Drop in slides (with their speaker notes), spreadsheets, OpenDocument, RTF and EPUB files, and lecture transcripts, with nothing to install. For a file Lacuna can't read, such as a photo or an older `.doc`, it says what to do instead.
- **A notice when a new version is out.** About once a week Lacuna asks GitHub for the latest version's number. It sends nothing about you, and stays silent when you're offline. Say "stop checking for updates" to turn it off.

### Changed
- **Follow-up questions don't affect your score.** Only your first answer to a question does.
- **Practice exams are checked before they're saved.** Dates, topics, reasons and repeats are checked by a script. If anything is wrong, nothing is saved and your AI is told what to fix.
- Studying past midnight counts as the same day, until 4 in the morning.
- A weak topic links to the note your tutor used, so it's less often "not found" when your notes cover it.
- Your AI saves with one new command, `System/record.py`. `System/log.py` still works for result lines pasted as text.

### Fixed
- **`misses.csv` saved by Excel no longer stops saving.** An older text format, Excel's hidden mark and semicolons between columns are all read, and the Dashboard says how to fix the file.
- Two chats saving at the same moment take turns, so the Dashboard always has both answers.
- Symbols like ≤ no longer stop search on Windows.
- On Windows, the start-up message and the save reminder now run when Python isn't called `python3`, with or without Git installed.
- A date in the future is reported and counts as today, so a mistyped year can't hide a retest.
- Text and CSV files saved in an older Windows or Excel format keep their symbols when they're imported.
- Word files with tracked changes show the final text. Words the author had deleted used to come back.
- Dates that Excel rewrote in `misses.csv`, like 11/20/2026, are read when it's clear which number is the month. When it isn't, Lacuna asks.
- When `System/config.json` is damaged, every command says so in plain words.
- With "C" and "C#" as two subjects, misses for C# no longer show on C's page.
- "Update Lacuna" no longer says you changed a file you never touched.
- A very long subject name no longer stops a save.
- A practice exam score shows on the Dashboard even before you've logged a miss.
- If the disk fills up partway through a save, the file goes back to how it was and you're told the answer wasn't saved.

## [0.6.2] - 2026-12-24

**Some topics may move back to Open, Retesting or Holding.** Statuses are worked out again from your saved answers with the stricter rule below. No answer, miss or note is changed or lost.

### Fixed
- **Right again minutes after a miss isn't a cold retest.** It counted as one, so a topic could be marked learned too early. Now a right answer on the same day as a miss, a wrong answer, a hint or a guess earns no credit, and the retest comes back the next day.
- **Every topic you type at setup is kept.** Names in scripts such as Japanese or Arabic merged into one topic, and so did names like "C++" and "C#". If yours did, say "change my settings" and give your topics again.
- **One unreadable file no longer stops everything.** A locked note or a link to a missing file in `Sources/` stopped search and the Dashboard. Now it's skipped, and the Dashboard names it.
- **Setup keeps your own `Dashboard.md`.** If the folder already had a note with that name, setup used to write over it. Now yours is renamed to `Dashboard (your note).md` and you're told. The same goes for `System/brief.md`. Every other file you already have was, and is, left alone.
- **Answers saved under a subject with a slash count.** "OB/GYN" was saved into a folder Lacuna never read, though it said SAVED. Now the slash becomes a dash in the file name, and answers already saved that way are picked up at the next rebuild. Topics may move because of them.
- **Saving an answer is fast again in a big vault.** v0.6.1 updates the Dashboard after every answer, and that took several seconds with hundreds of notes. It still updates every time, and search and rebuilds are faster too, with the same results.

### Changed
- The README asks for your own notes on the questions you missed instead of question-bank exports.

## [0.6.1] - 2026-12-24

**Some topics may move from Fixed back to Holding, Retesting or Open.** Statuses are worked out again from your saved answers, now with the stricter rule below. No answer, miss or note is changed or lost. Those topics were marked Fixed too early, so they come back into your study list.

### Fixed
- **"Fixed" is earned again.** Several right answers on one practice exam used to count as several cold answers, so a single exam could mark a topic Fixed. Now a topic gets one credit per day, in tutoring or on an exam. Fixed takes right answers on two different days, then a right answer on a practice exam on a later day. Right and wrong on the same exam counts as a miss.
- **"Didn't transfer" can clear on practice exams.** Only tutoring could clear it before. Now two cold right answers on different days clear it, whether they come from tutoring, practice exams or one of each.
- **Rebuilding never deletes a note you put in `Weak Spots/`.** Before, every Markdown file there was removed. Now only pages Lacuna made are replaced, including pages from older versions. If your note has a name Lacuna needs, it is renamed, not overwritten. Text typed into one of Lacuna's own pages is still replaced, so keep your notes in `Sources/`.
- **The Dashboard updates after every saved answer**, not only at the start or end of a session.
- The Gemini instructions match Google's current app: click Task first, then add the folder. It works on Mac and on Windows 11 (24H2 or later), and Google's help pages list no paid plan as a requirement. We haven't tested whether Gemini can run Lacuna's scripts.

## [0.6.0] - 2026-12-21

### Fixed
- **The plugin no longer mistakes other projects for a Lacuna vault.** Before, any folder with a `System/config.json` counted. Now it looks for settings only Lacuna's setup writes, and its scripts refuse to touch a folder Lacuna didn't set up. Vaults from every earlier version are still recognized.
- Several answers on one topic in one day count in the order you gave them. They used to count in alphabetical order.
- A topic area with a slash in its name ("Trusts/Wills") no longer stops the Dashboard from building, and "psych" and "Psychiatry" share one page.
- A typo in `System/config.json` is reported as one, instead of as an error.
- "update Lacuna" gives the right steps when the plugin was installed in the Claude app.

### Added
- **"Organize my vault".** Lacuna files your notes by subject. Books and flashcard decks get their own folder inside it, and a subject that grows past 10 notes is also sorted into Outlines, Practice Forms and Incorrects, so a small vault stays simple. It places what it can from names, your AI reads the start of the rest, and you see the whole plan before anything moves. It never deletes, renames or edits a note, never moves one onto another, and leaves a note where it is if moving it would break a link. "Undo the last organize" puts everything back.
- **Every note is connected.** Each subject's page in `Weak Spots/` links all your notes on it, next to your misses. Each weak topic links to the passage in your own notes, or says it isn't there. Links are rebuilt from where your files are, so moving or renaming a note doesn't break them for long.
- The Dashboard says how many notes aren't filed yet. "Tidy" also finds exact copies and one topic logged under two codes.
- A vault that uses the plugin gets a short `AGENTS.md`, so an AI that opens it without the plugin still knows the rules.

### Changed
- **Each topic you type at setup is a subject**, with its own folder for notes. For Step 2 CK, COMLEX and the shelves, setup asks whether to group notes by body system or by clerkship subject. There is no General folder any more. A dropped file whose name doesn't say its subject waits in `Inbox/` until you say where it goes.
- **No empty folders.** Setup used to make a folder per subject, and the plugin also made Library, Archive, Sessions and Weak Spots. Each is now made when there's something to put in it.
- `AGENTS.md` opens with seven short rules for keeping a vault simple.
- The outline, merge, core-pass and practice-exam skills save into the subject's folder.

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
