---
name: lacuna
description: Lacuna's main command. "/lacuna setup" makes this folder a study vault, "/lacuna migrate" moves a vault made from the ZIP onto this plugin, "/lacuna update" updates Lacuna, "/lacuna status" shows where things stand.
argument-hint: setup | migrate | update | status
disable-model-invocation: true
---

# /lacuna $ARGUMENTS

Lacuna's rules are in `AGENTS.md` (in this folder for a ZIP vault, otherwise at `${CLAUDE_PLUGIN_ROOT}/AGENTS.md`); follow them. Run Lacuna's scripts with the `lacuna` command. If the shell can't find it, use `python3 "${CLAUDE_PLUGIN_ROOT}/bin/lacuna"` in its place. In a folder that still has its own `System/lacuna.py` (a vault made from the ZIP), use `python3 System/<name>.py` as `AGENTS.md` writes it.

Do what the first word asks. With no word, or one you don't recognise, say what the four do in one line each and ask which they want.

## setup
Make the folder this chat is open in a Lacuna vault. Use the `lacuna-setup` skill and follow it from start to finish, one question at a time, with one change: Lacuna is already installed as this plugin, so in part 1 skip the download and unzip steps. Still check where the folder is. Run setup with `lacuna setup --answers System/.answers.json` (it creates `System/` and copies in Start Here, the Tutor files and the Obsidian settings). If `System/config.json` already exists, it's set up: ask whether they want to change a setting instead.

## migrate
For a vault made from the ZIP, now that the plugin is installed.
1. Run `lacuna migrate --check` and tell the student in plain words what it would remove (Lacuna's own copies: the scripts, skills, rules and guides), what it would leave because they changed it, and that their notes, sessions, misses, scores, settings, Weak Spots, Start Here, Dashboard and Tutor files stay.
2. Ask for their OK. Only then run `lacuna migrate`, and show what it printed.
3. If it lists files they changed, say they can keep or delete them; Lacuna no longer needs them.
Never migrate mid-quiz, and never in a developer copy (`.lacuna/dev-mode`).

## update
- With the plugin (no `System/lacuna.py` in this folder): run `claude plugin marketplace update lacuna-socratic`, then `claude plugin update lacuna@lacuna-socratic`, and tell them to start a new session (or type `/reload-plugins`) to use it. If the `claude` command isn't available, ask them to type `/plugin`, open **Marketplaces**, pick **lacuna-socratic** and update it there. Mention once that turning on auto-update for that marketplace in the same place makes this automatic.
- A vault from the ZIP updates itself: run `python3 System/update.py` as `AGENTS.md` describes, and mention that `/lacuna migrate` would move it onto the plugin's updates.

## status
Run `lacuna` (it rebuilds the Dashboard), fix any PROBLEM it prints, then read `System/brief.md` and give the next exam, the top three topics to study and anything waiting in Inbox, in four lines or fewer.
