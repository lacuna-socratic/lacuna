# How the engine works (v0.8.0)

Lacuna is a folder of plain files, a set of local Python scripts that do the bookkeeping, and written instructions that tell an AI how to tutor. The scripts contain no AI and contact only GitHub: to download a new release when asked, and about once a week to read the latest version's number.

This file describes the engine as it stands at v0.8.0, so a change can be compared with it. The study method, scoring formula and topic statuses are in [METHOD.md](METHOD.md). The folder tour and file formats are on [Technicals](https://lacunamethod.net/technicals). This page covers how the parts connect, what each one touches, and what an upgrade must not break.

## How the parts connect

```mermaid
flowchart TD
    AI["The AI, following AGENTS.md and the skills<br>Asks, grades and explains"]
    ING["ingest.py, organize.py<br>File new material by subject"]
    FIND["find.py<br>Search notes, cite file and line"]
    LOG["record.py<br>Check and save answers, exams, corrections and topic choices, then rebuild"]
    BUILD["lacuna.py<br>Score every topic, rebuild the views"]
    NOTES["Notes<br>Sources/, Library/"]
    REC["Record<br>Sessions/, misses.csv, exams.csv"]
    VIEWS["Rebuilt views<br>Dashboard.md, Weak Spots/, System/brief.md"]
    AI --> ING --> NOTES
    AI --> FIND
    NOTES --> FIND
    AI --> LOG --> REC
    AI --> BUILD
    REC --> BUILD
    LOG --> BUILD
    NOTES --> BUILD
    BUILD --> VIEWS
    VIEWS -->|"brief.md picks the next question"| AI
```

The AI is the only part that uses judgment. The loop closes through `System/brief.md`: the AI reads it to choose the next question, saves the graded answer, and that save rebuilds the brief. `lacuna.py` also reads `Sources/`, to link each weak topic to a note and to clear gaps a new note covers.

Everything the AI saves goes through one function, `save()` in `record.py`. It takes named fields and returns named fields, prints nothing and never raises for a bad entry. The command line is a thin layer over it, and another program, such as an MCP tool, can call the same function and get the same rules. `log.py` is the second, smaller door: it takes result lines pasted as text and saves them with the same helpers.

## How a session log reads

Each result line starts with a word the engine knows. Lines that start with anything else are ignored, which is how older versions can open a newer vault.

| Line | Since | Scored |
|---|---|---|
| `CORRECT`, `GUESSED`, `HINT`, `WRONG`, `FORM-OK`, `NEW`, `GAP` | v0.1.0 | Yes, except `GAP` |
| `SEEN`: an answer on a topic never missed | v0.7.0 | Yes. With nothing but right answers, the topic is only listed |
| `FOLLOW-UP`: a later answer on the same point | v0.7.0 | No |
| `FIX`: read line N of this log as this instead, or not at all (`VOID`) | v0.7.0 | The corrected line is |
| Indented `Q:`, `Said:`, `Why:`, `Note:`, `Graded by:` | v0.7.0 | No. `Note:` links the topic to that passage |

`Sessions/_topics.md` holds which topics are the same (`ASK`, `SAME`, `DIFFERENT`) and, since v0.8.0, the other names a topic was given (`ALSO`). The last line about a topic counts. Joins are applied when the record is read, so no log is ever rewritten.

`Sessions/_builds-on.md` (v0.8.0) holds the Missing Link records: `BUILDS-ON | basic | system | rule | topics`, `NO | basic` when the student doesn't want it, and `LOOKED | date | system`. The last line about a basic counts. Older versions skip the file. `basics.py` works out the order, the paths and what to ask from it on every rebuild; nothing about a path is stored.

## What each script reads and writes

Sixteen Python scripts, about 6,700 lines, no packages to install. Each command prints plain text for the AI to act on.

| Script | Reads | Writes |
|---|---|---|
| `lacuna.py` (rebuild) | Settings, misses, scores, session logs, all notes, Inbox names, coach log | Dashboard, `Weak Spots/`, `brief.md`; the short `AGENTS.md` in a plugin vault |
| `lacuna.py setup` | The setup answers | `config.json`, empty `misses.csv` and `exams.csv`; starter files with the plugin; then a rebuild |
| `lacuna.py check`, `hello` | Settings; `check` also reads the record | Nothing |
| `find.py` | Notes in `Sources/`, `synonyms.txt`, the search order in settings | `System/.search-index`: each note's words, by a fingerprint of what the note says |
| `basics.py` (used by `lacuna.py` and `record.py`) | The links and topic statuses it is given | Nothing; it returns the order, the paths and the brief's lines |
| `record.py` | JSON on standard input or in a file; the record | Takes a logged exam's file off the review queue and adds it to `System/.settled.json`; adds to `Sessions/`, `misses.csv`, `exams.csv`, `Sessions/_topics.md`, `Sessions/_builds-on.md`; a copy in `Archive/` before it turns a CSV saved another way back to UTF-8; then a rebuild |
| `log.py` | Typed result lines, the record | Adds lines to today's file in `Sessions/`, all or none; then a rebuild |
| `ingest.py` | `Inbox/` | A note in `Sources/`, the original in `Library/`, the move log, the review queue. Every new note goes on the queue, except one that was settled first (`plain`, or its exam logged). `System/.settled.json`: which files were settled, by a fingerprint of what each says |
| `ingest.py reread` (the check is run by `lacuna.py`, not by a save) | Notes made from a file, and that file in `Library/` | `System/.reread.json`: what was checked. With `--yes`, the lines that lost a raised number, in notes nobody has edited |
| `formats.py` (used by `ingest.py`) | One file: slides, documents, spreadsheets, e-books, transcripts | Nothing; it returns the text, with raised text written as `10^9` |
| `pdftext.py` (used by `ingest.py`) | One PDF, with where its text sits and how big it is | Nothing; it returns the text, with raised numbers written as `10^9`, and the numbers it isn't sure of |
| `newer.py` (started by `lacuna.py`) | GitHub's address for the latest release, about weekly, in the background | `System/.newer.json`: the version number and when it asked |
| `organize.py` | Notes, Inbox, loose study files | Moves files; keeps a plan and a move log; `undo` reverses the last batch; then a rebuild |
| `clean.py` | One converted PDF note | That note, only with `--yes` |
| `tidy.py` | Notes, topic codes | `tidy-report.md`; removes empty folders |
| `guard.py` | The Claude session transcript | Nothing; it can tell Claude to save before stopping |
| `migrate.py` | Fingerprints of every past release | Removes Lacuna's own unchanged files from an older vault; then a rebuild |
| `update.py` | The latest release from GitHub | Lacuna's own files, with changed copies saved to `Archive/` |

`vault.py` is the shared piece that finds the vault. In a folder copy, that is the folder the scripts sit in. With the plugin, it is the nearest folder that Lacuna set up.

## Which files are the record

An upgrade can throw away and rebuild the views. It must never lose or reinterpret the record.

| Kind | Files | If deleted |
|---|---|---|
| Record | `Sources/`, `Library/`, `Sessions/`, `misses.csv`, `exams.csv`, `config.json`, `synonyms.txt`, `Tutor/` | Gone, unless the student has a backup |
| Rebuilt views | `Dashboard.md`, Lacuna's pages in `Weak Spots/`, `brief.md` | Back on the next run of `lacuna.py` or save |
| Housekeeping | `review-queue.md`, `organize-log.csv`, `organize-plan.csv`, `tidy-report.md`, `tidy-keep.txt`, `.settled.json`, `.search-index` | Notes survive, and the search index is made again; undo, pending plans or "already reviewed" marks are lost |

Topic status and score are never stored. They are worked out from the misses and session lines on every rebuild, so a formula change re-scores a student's whole history.

The topic code, such as `siadh-workup`, ties a miss, its retests and its note together. Changing how codes are written splits a topic's history.

## Skills, commands and hooks

Skills are instructions, not code. The daily ones call the scripts like this:

| Skill | Scripts it runs | What it writes itself |
|---|---|---|
| `lacuna-setup` | `lacuna.py setup` | The setup answers file; small settings changes |
| `lacuna-tutor`, which runs `socratic-tutor` | `lacuna.py`, `find.py`, `record.py` | The tutor status page; `synonyms.txt` when a search needs it |
| `lacuna-sync` | `ingest.py`, `clean.py`, `record.py`, `lacuna.py` | A new exam date in the settings |
| `lacuna-organize` | `organize.py` | Nothing |
| `lacuna-tidy` | `tidy.py`, `record.py`, `lacuna.py` | Moves copies to `Archive/`; renames notes |
| `lacuna-coach` | `lacuna.py`, after a sync | The playbook and coach log |

The four note-building skills (`hy-source-outline`, `incorrects-merger`, `core-pass-layer`, `practice-exam-converter`) write new notes. The plugin adds four commands, `/lacuna`, `/quiz`, `/log-misses` and `/import`, which point to these same skills.

The tutoring loop, `socratic-tutor`, is adapted from [Jane Street's Socratic tutor skill](https://github.com/janestreet/agent_skills) (MIT).

Two hooks run without being asked:

- **Session start:** prints the rules and a short status. With the plugin it prints all of `AGENTS.md`, about 11 KB, and only inside a vault.
- **Before Claude stops (plugin only):** `guard.py` asks Claude to save if the student has replied three or more times since the last save.

## What depends on Claude

The scripts and data files work with any AI that can open the folder and run Python. The automatic parts are Claude's.

| Part | Claude with the plugin | Another AI that can run commands in the folder | An AI that can't |
|---|---|---|---|
| Scripts and data files | Yes | Yes, from the ZIP copy | No |
| Rules in `AGENTS.md` | Loaded at session start | Read if the app supports it, or from pasted project instructions | No |
| Skills | Load by themselves | Read as files, or use the prompts in `Tutor/Skills/` | Paste the prompts |
| Commands | Yes | No | No |
| Save guard | Yes | No | No |
| Saving answers | Automatic | The AI must remember to run `record.py` | The student copies result lines back |
| Updates | Claude's Plugins page | "update Lacuna" | By hand |

This table shows what the design allows. The full loop in Cowork, ChatGPT and Gemini has not been tested end to end.

## Rules that must not change

Some rules are enforced by code, so they hold every time. Others are only instructions, so they hold only as well as the AI follows them. Check those whenever Lacuna moves to a new app.

| Rule | What holds it in place |
|---|---|
| A guess or hint earns no credit | Code and tests |
| A right answer on the day of a miss, wrong answer, hint or guess earns no credit | Code and tests |
| One credit per topic per day, from tutoring or a practice exam | Code and tests |
| "Fixed" needs two cold right answers on different days, then a later practice exam | Code and tests |
| A Fixed topic is asked again at 60, 120, then every 180 days, one a day | Code and tests |
| A link between topics never changes a score, status or date | Code and tests |
| A basic isn't shown to the student before they've been asked it cold | Code and tests for the Dashboard; an instruction for the tutor |
| The search index never changes what a search finds | Test: the same as v0.7.0 on 102 searches, after adding, editing, moving and deleting notes |
| Notes are never deleted or overwritten when filed, and moves can be undone | Code and tests |
| A rebuild never deletes a file in `Weak Spots/` that Lacuna didn't make | Code and tests: pages are recognized by the line under their title and their file name |
| Setup and rebuilds never write over a student's own `Dashboard.md` or `System/brief.md` | Code and tests: Lacuna's are recognized by their wording; any other is renamed first |
| Updates never touch the student's files | Code and tests, from every past release |
| Lacuna stays silent in folders it didn't set up | Code and tests |
| Session lines are added, never rewritten: corrections and joins are new lines | Code and tests |
| A practice exam is saved whole or not at all, never twice, with its weight set from how it was taken | Code and tests |
| A new topic is compared with the closest ones | Code asks until it's settled, and the Dashboard shows it; the choice is the AI's |
| Two saves at once take turns | Code and tests, on Linux, Mac and Windows |
| No script sends notes or answers anywhere | Code: only `update.py` uses the network, to download and to read the latest version's number |
| The vault can be moved or renamed | Test: no full path is ever saved |
| No copyrighted study text or patient details in the repo | Automatic content check on every change |
| Teach only from the student's notes, and say when something isn't there | Instruction; `find.py` reports the miss |
| Save every graded answer at once | Instruction; the save guard backs it up in the plugin |
| Every miss gets a reason | Code and tests, for exams and for a topic's first miss in tutoring |
| Ask before moving files or trimming a PDF | The scripts need `--yes`; asking first is an instruction |
| No help during a practice exam or real exam | Instruction |
| Credit Jane Street for the tutor | License file shipped with the skill |

## Known limits at v0.8.0

1. **Edits inside a generated page are lost.** A rebuild keeps any file in `Weak Spots/` that Lacuna didn't make, but text typed into one of Lacuna's own pages is replaced.
2. **"Didn't transfer" doesn't check for tutoring.** A topic answered right on one practice exam and missed on the next gets this status even if it was never tutored.
3. **Saving rebuilds everything.** `record.py` runs the full rebuild after each save. In a test vault of 300 long notes that took 0.7 seconds, down from 1.3 at v0.7.1; with 1,500, 3.4 seconds, down from 6.6.
4. **The hooks' commands look odd.** Python has a different name on many Windows computers, and Claude Code runs hooks in Git Bash or PowerShell there. One line has to work in all of them: `sh` runs the first half and PowerShell the second. Tested by running the commands on Windows, not inside the Claude app.
5. **Search matches words, not meaning.** It knows abbreviations the notes spell out and the student's own synonym list.
6. **File types.** PDFs need `pdftotext` or `pypdf`. Pictures, scans, recordings and older `.doc`, `.ppt` and `.xls` files aren't read; the student is told what to do instead. Pictures inside a file don't carry over; charts in PowerPoint and Word are named at the top of the note. In a PDF, raised numbers are worked out from where text sits and its size. In test PDFs about 80% were kept and many of the rest were named for checking. Text in Word or RTF that was only moved up by hand, not made superscript, still loses its raised part.
7. **An older version sees less.** v0.6.2 can open a v0.7.0 vault, but it skips right answers on never-missed topics, follow-ups, corrections and joins, and says "no results found" for a log that holds only those.
8. **Whether two topics are the same is the AI's call.** In a v0.7.0 test, it matched 48 of 50 renamed topics and kept all 40 different ones apart. Harder renames, with no word in common, are only found by the other names a tutor gives: 120 of 120 were listed with them and 19 without, in made-up pairs. Topics from before v0.8.0 have no other names yet.
9. **Missing Link suggestions come from the AI.** In made-up records the tutor found all five planted basics in each of nine tries and suggested none already known. A second AI marked 27 of 30 law and statistics suggestions useful, but found a topic that didn't belong, or loose wording, in 12 of those 27. No one has tested whether it raises scores.
10. **Medicine is still in the engine.** The Step 2 systems, subject nicknames and the tutor's board-exam style are built in. Other exams work through setup, but the tutor's examples are clinical.

## Comparing an upgrade with this baseline

The sample vault in `.lacuna/samples` gives a fixed result to compare. Copy its files into a fresh copy of the ZIP version, set the date with `LACUNA_TODAY=2026-12-10`, and run `lacuna.py setup --defaults`. v0.8.0 reports, the same as every version since v0.6.2, 10 misses, 9 topics, 3 sessions and no problems:

| Topic | Status | Cold in a row | Score |
|---|---|---|---|
| `siadh-workup` | Open | 0 | 2.58 |
| `hcm-preload` | Open | 0 | 1.73 |
| `orthostatic-meds` | Open | 0 | 1.24 |
| `vasovagal-workup` | Open | 0 | 1.03 |
| `ectopic-mtx-contraindications` | Open | 0 | 0.79 |
| `siadh-normal-saline` | Holding | 2 | 0.53 |
| `sodium-correction-rate` | Holding | 2 | 0.40 |
| `ectopic-unstable` | Retesting | 1 | 0.40 |
| `syncope-head-ct` | Fixed | 3 | 0.06 |

For each upgrade, answer these before merging:

1. Do the tests still pass (387 at v0.8.0), and does the sample vault give the same table? If not, was the change intended?
2. Does a vault made with v0.7.0 or later open and keep its full history?
3. Which rules above moved from code to instruction, or the other way?
4. Does it add an install, an account, a network call or a paid plan?
5. Does it still work without the plugin, and without Claude?
6. Were METHOD.md, the Technicals page and this file updated to match?
