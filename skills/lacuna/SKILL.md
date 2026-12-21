---
name: lacuna
description: Sets up a Lacuna study vault in this folder, moves a vault made from the Lacuna ZIP onto this plugin, updates Lacuna, or shows where the student stands. Use when a student says, in any words, "set up Lacuna here", "move my vault to the plugin", "switch to the plugin", "update Lacuna" or "where do I stand", or types /lacuna setup, migrate, organize, update or status.
argument-hint: setup | migrate | organize | update | status
---

# /lacuna $ARGUMENTS

Lacuna's rules are in `AGENTS.md` (in this folder for a vault made from the ZIP, otherwise `${CLAUDE_PLUGIN_ROOT}/AGENTS.md`); follow them. Run its scripts from this folder as `python3 "${CLAUDE_PLUGIN_ROOT}/System/<name>.py"`, or as `python3 System/<name>.py` if this folder has its own `System/lacuna.py`.

Do what the first word asks, or what the student asked for in words. With neither, say what the five do in one line each and ask which they want.

## setup
Make the folder this chat is open in a Lacuna vault. Use the `lacuna-setup` skill and follow it from start to finish, one question at a time, with one change: Lacuna is already installed as this plugin, so in part 1 skip the download and unzip steps. Still check where the folder is. Run setup with `python3 "${CLAUDE_PLUGIN_ROOT}/System/lacuna.py" setup --answers System/.answers.json` (it creates `System/` and copies in Start Here, the Tutor files and the Obsidian settings). If `System/config.json` already exists, it's set up: ask whether they want to change a setting instead.

## migrate
For a vault made from the ZIP (it has its own `System/lacuna.py`), now that the plugin is installed. Students ask in plain words ("move my vault to the plugin", "update Lacuna"); you run everything.
1. Run `python3 "${CLAUDE_PLUGIN_ROOT}/System/migrate.py" --check` and tell the student in plain words what it would remove (Lacuna's own copies: the scripts, skills, rules and guides), what it would leave because they changed it, and that their notes, sessions, misses, scores, settings, Weak Spots, Start Here, Dashboard and Tutor files stay.
2. Ask for their OK. Only then run `python3 "${CLAUDE_PLUGIN_ROOT}/System/migrate.py"`, and show what it printed.
3. If it lists files they changed, say they can keep or delete them; Lacuna no longer needs them.
4. If it says some notes aren't filed yet, offer to organize them (see organize). Don't start without a yes.

Never migrate mid-quiz, and never in a developer copy (`.lacuna/dev-mode`).

## organize
File their notes by subject and kind with the `lacuna-organize` skill. "Undo" puts the last batch back.

## update
- With the plugin (no `System/lacuna.py` in this folder), the update depends on where Lacuna was installed:
  - **In the Claude app** (the usual way; `claude plugin list` doesn't show it, or there is no `claude` command): you can't do this one for them. Ask them to open **Customize**, then **Plugins**, **Add**, **Manage marketplaces**, and choose **Check for updates** for Lacuna's, then start a new session.
  - **From a terminal** (`claude plugin list` shows it): run `claude plugin marketplace update <marketplace>` and `claude plugin update lacuna@<marketplace>`, with the marketplace that list names, and tell them to start a new session (or type `/reload-plugins`).
- After an update, run `lacuna.py`. If it says some notes aren't filed yet, offer to organize them.
- A vault from the ZIP updates itself: run `python3 System/update.py` as `AGENTS.md` describes, unless the plugin is installed: then offer to move the vault onto it instead (see migrate), since that is the update from now on.

## status
Rebuild the Dashboard (`lacuna.py` with no arguments), fix any PROBLEM it prints, then read `System/brief.md` and give the next exam, the top three topics to study and anything waiting in Inbox, in four lines or fewer.
