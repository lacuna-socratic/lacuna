---
name: lacuna-setup
description: First-run setup for a Lacuna study vault, done entirely in chat, and later changes to its settings (exam, dates, subjects, systems, sources, AI tool). Use when System/config.json is missing, or the student says "set me up", "change my exam date", "add a shelf", "change my settings" or "show me a demo".
---

# Lacuna setup

The student should never need a terminal. You run every command; they answer questions and click a few things in Obsidian and their AI app. Setup has five parts. Say so in one line at the start, then go part by part, one question per message:

1. Check the folder is a safe home for the vault
2. Check Python, which runs Lacuna's bookkeeping
3. Seven questions about their exam
4. Connect the folder to Obsidian
5. Connect the folder to their AI, and agree where every session happens

Plain words throughout. Many students aren't technical: never paste a command and ask them to run it.

## 1. The folder
The vault is this folder: the one you were opened in. Everything Lacuna keeps (notes, misses, session logs, settings) lives inside it.

- **With the Lacuna plugin** (you were started by `/lacuna setup`, or this folder has no `System/lacuna.py` and the plugin's folder is known): skip the download. Any folder can be the vault, even an empty one, and setup fills it. Run every command below from the plugin's copy, in this folder (`python3 "<plugin folder>/System/lacuna.py" setup --answers System/.answers.json`), and do the rest of this part as written.
- Otherwise, check that `System/lacuna.py` is directly inside it. If it isn't, and there's no Lacuna ZIP here yet, download the latest release, https://github.com/lacuna-socratic/lacuna/releases/latest/download/lacuna.zip (it's counted, so please don't clone the repo instead), with whatever tool works here (`curl -L -o lacuna.zip <url>` on Mac and Linux, `Invoke-WebRequest <url> -OutFile lacuna.zip` on Windows). If there's a Lacuna ZIP (often `lacuna.zip` or `lacuna-main.zip`), unzip it here first (`unzip`, or `Expand-Archive` on Windows). If Lacuna landed in a subfolder (often `lacuna-main` or `lacuna`), move everything in it up one level, hidden files too (`.claude`, `.obsidian`, `.lacuna`, `.gitignore`), never overwriting a file of theirs, then remove the empty subfolder and the ZIP.
- Check where the folder is and warn, in one line each, if:
  - it's in **Downloads** (often cleaned out), on the **Desktop** (easy to tidy away), or in a temporary folder
  - a folder above it already has a `.obsidian` folder (it would sit inside another vault)
- iCloud Drive, OneDrive, Dropbox or Google Drive are fine and give a backup. If it's in none of these, suggest they turn on a backup (Time Machine on a Mac, File History or OneDrive on Windows).
- If they want to move it: close this chat and Obsidian, move the folder in Finder or File Explorer, then open it again from the new place. **Nothing in Lacuna stores the folder's location, so moving or renaming it never breaks anything.** If they move it, stop here; setup carries on in the new place.

## 2. Python
Lacuna's engine is a small Python program. Find a Python 3.9 or newer:
- Mac and Linux: `python3 --version`
- Windows: `py -3 --version`, then `python --version`

Use whichever works for every command after this (the examples below say `python3`).

If none works, don't install anything yourself. Tell them how:
- **Mac:** the first `python3` usually opens a box asking to install "command line developer tools". Ask them to click **Install**, wait for it to finish (a few minutes), and say "done". If no box appears, they can install Python from python.org.
- **Windows:** install Python from python.org (or "Python 3" in the Microsoft Store). In the python.org installer they must tick **Add python.exe to PATH**. Then they close and reopen this app and come back to this folder.

If you can't run commands at all in this app, say so plainly: Lacuna's setup and Dashboard need an AI that can run commands in the folder, such as Claude's Code tab or a Claude Cowork project. Recommend that, and stop.

## 3. The questions
Ask one at a time. Offer the default; accept "skip".

1. **What are you studying for?** Any exam or subject works. Lacuna has a ready-made preset for Step 2 CK, COMLEX Level 2-CE and clerkship shelf exams; anything else (the bar, a board exam, a course final) is `other`, with its name.
2. **When is it?** A date (YYYY-MM-DD), or "not sure yet". A goal score if they have one.
3. **Medical preset only: which clerkship subjects are you on now, if any?** Family Medicine, Internal Medicine, Surgery, Pediatrics, OB-GYN, Psychiatry, Neurology, Emergency Medicine. Ask for any shelf dates. Then ask **how they want their notes grouped: by clerkship subject, or by body system** (`folders`). Suggest subject if they named clerkships, system if they didn't.
4. **Which topics should we track?** Each topic they type also gets its own folder for notes. For the medical preset, the Step 2 CK blueprint systems (default) or their own list. For anything else, ask for the exam's main topic areas, 5 to 15 of them (from its syllabus or outline if they have one), and use `systems: "custom"`.
5. **Which resources do you own?** A question bank, a high-yield review book or PDF, a flashcard deck, practice exams, lecture notes, their own notes. Lacuna only works with material they own.
6. **Which AI app is this?** Don't ask if you know. Claude's Code tab or Claude Code is `claude-code`; a Claude Cowork project is `claude-app`; anything else is `other-ai`.
7. **Should I ask how sure you were after each answer?** Default yes: it catches lucky guesses.

Lacuna files notes in `Sources/<Subject>/` and makes each folder when its first note arrives. Don't make folders ahead of time. If they already sort notes into folders by kind, with names of their own (`Class notes`, `Pharm book`), and want to keep those, add the names as `"layers"` below (`own` for their own notes, `reference` for books and decks); otherwise skip it.

Write the answers to `System/.answers.json` (inside the vault, so this works the same on Mac and Windows), run setup with it, then delete that file:

```json
{"exam": "step2", "exam_date": "2027-03-15", "goal": "",
 "shelves": ["psych", "peds"], "shelf_dates": {"psych": "2027-01-20"},
 "folders": "subject", "systems": "blueprint", "custom_systems": [],
 "sources": ["A question bank", "My own notes"],
 "ai_tool": "claude-code", "ask_confidence": true,
 "layers": {"own": ["Class notes"], "reference": ["Pharm book"]}}
```

```bash
python3 System/lacuna.py setup --answers System/.answers.json
```

Keys: `exam` is one of `step2`, `comlex2`, `shelves`, `other` (with `exam_name`). Shelf keys: `fm`, `im`, `surgery`, `peds`, `obgyn`, `psych`, `neurology`, `em`. `folders` is `subject` or `system`, for the medical preset only. `systems` is `blueprint` or `custom` (with `custom_systems`, a list of names). `ai_tool` is `claude-code`, `claude-app` or `other-ai`. If it prints PROBLEM, fix that before going on. If it prints NOTE that a note of theirs was renamed (they already had a `Dashboard.md`, say), tell them its new name. If it says the folder already has a `System/config.json` that isn't Lacuna's, this is another project's folder: ask them to make a new one.

## 4. Obsidian
Obsidian is the free app they read their notes and Dashboard in. The folder already holds Lacuna's Obsidian settings (the hidden `.obsidian` folder), so they only need to open it once:

1. If they don't have Obsidian: download it from **obsidian.md** and install it like any app.
2. Open Obsidian. On the first screen choose **Open folder as vault**. (If a vault is already open: click the vault name at the bottom left, then **Manage vaults** → **Open folder as vault**.)
3. Pick this folder. Tell them its name and where it is, in plain words ("the folder called Step 2 Vault in your Documents").
4. Open **Start Here**, then **Dashboard**.

Ask them to say "done" or tell you what they see. If Obsidian asks whether to trust the vault's author, Lacuna has no plugins, so either answer is fine. Obsidian saves as they type, and you can edit the same files while it's open.

## 5. The AI, and where sessions happen
**Every study session must happen in an AI chat that's attached to this folder.** A chat anywhere else can't see their notes and can't save their answers, so the Dashboard never learns from it. Make this the one thing they remember.

Set it up for the app you're in, then tell them exactly where to go each day:
- **Claude, Code tab (or Claude Code):** this is already attached. Each day: open Claude, go to the Code tab, choose this folder (it stays in the recent list) and start a new session. Optional: a Cowork project made from this folder works too.
- **A Claude Cowork project:** this project is the place. Each day, start a new task inside it.
- **ChatGPT desktop:** in the project's menu choose **Edit project** → **Add folder** and pick this folder if it isn't added yet, then paste `Tutor/Skills/project-instructions.md` (the part in the box) into the project's instructions. Each day, start a new chat inside that project.
- **Gemini desktop (Mac, or Windows 11 24H2 or later):** click **Task** below the text box, then add this folder. Mac: under **Connected folders**, click **Add Mac folder**. Windows: **Folder** → **Add new folder**. Start each session as a task with it attached. Whether Gemini can run Lacuna's scripts is untested: if you can't run them here, say so and recommend Claude.
- **Any other app:** tell them what you found. If it can't keep the folder attached, recommend Claude for tutoring.

If the app has a project instructions field, paste `Tutor/Skills/project-instructions.md` there for them, or show it and ask them to paste it. Claude's Code tab reads `AGENTS.md` by itself (with the plugin, the plugin gives it the rules), so it needs nothing.

## Finish
End with four short lines:
- what's set (exam, date, subjects)
- where to study: the exact project or folder, in their app's words
- what the Dashboard shows now
- the next step: "Attach your notes here or drop them in `Inbox/`, then say 'teach me'."

If the folder already had their notes in it, setup prints how many aren't filed yet: offer to organize them (`lacuna-organize`) as the next step.

## Changing a setting later
Edit `System/config.json` directly for small changes (an exam date, a goal, `ask_confidence`, `check_for_updates` for the weekly new-version check, a folder name under `layers`), keeping its JSON valid, then run `python3 System/lacuna.py` and fix any PROBLEM. Changing exams or subjects is easier through the questions again: setup overwrites the config but never touches `misses.csv`, `exams.csv`, `Sources/` or `Sessions/`.

Don't rename or remove a system key that `System/misses.csv` already uses; the engine will report every row that uses it.

## "Show me a demo"
Make a separate folder next to the vault called `Lacuna Demo`. Copy into it everything in the vault except `.git`, `.lacuna` and their own notes, then copy `.lacuna/samples/Sources`, `.lacuna/samples/Sessions` and `.lacuna/samples/System/*.csv` into the matching folders, and run `python3 System/lacuna.py setup --defaults` inside it. They open it in Obsidian as a second vault. It's made-up data; they delete the folder when they're done. Never put demo data in their real vault.

## Never
- Never ask for their school, name, email, or anything about patients. Lacuna doesn't need them.
- Never invent an exam date or blueprint weight. Unknown stays blank.
- Never install software for them, and never change settings outside this folder.
