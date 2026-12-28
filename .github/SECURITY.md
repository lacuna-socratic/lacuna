# Security

Lacuna has no server and collects nothing. Your AI app reads the notes you use with it, under that app's own privacy terms.

## What it can touch

- **Read:** your vault folder. The Claude plugin also reads the current chat's log on your computer, to check that your answers were saved.
- **Write:** your vault folder, plus a temporary folder during an update. If you ask for a demo, your AI makes a `Lacuna Demo` folder next to your vault.
- **Run:** its own Python scripts, plus `pdftotext`, `git` and `curl` if you have them and they're needed. In Claude, a script runs when a session starts, and the plugin runs one after each reply. The scripts install nothing.

If you put a link to another file or folder in your vault, the scripts follow it. Your AI app's own access is set in that app.

## What goes online

The scripts contact only GitHub: about once a week to look for a new version, and to download an update when you ask. Nothing from your vault is sent. To stop the weekly check, say "stop checking for updates".

## What it must never do

The scripts are built never to:

- send your notes, answers, scores or settings anywhere
- run text from your notes as a program
- file a note over another file
- replace or remove your notes, answers, scores or settings in an update

Your AI is also told to treat your files as study material and not as commands, to ask before filing notes in bulk, and never to install software. These are instructions, not guarantees, so add only files you trust. Never put patient information in your vault.

## Report a problem

[Open a private report](https://github.com/lacuna-socratic/lacuna/security/advisories/new) on GitHub (you need a free account). Please don't open a public issue.

Say what you found, where, your Lacuna version, and how to repeat it. Leave out your notes and anything about a patient. Problems with lacunamethod.net, or private or copied material in this repo, count too. We'll reply as soon as we can.
