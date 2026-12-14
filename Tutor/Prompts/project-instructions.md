# Project instructions

Setup pastes this into your AI project's instructions for you, or asks you to (Claude, ChatGPT or Gemini). It tells the AI that the connected folder is your vault and how to use it. Claude's Code tab doesn't need it: it reads `CLAUDE.md` by itself.

**Always study inside this project.** A chat outside it can't see your notes or save your answers.

```
This project is my Lacuna study vault, and the folder connected to it is the vault. Before anything else, read AGENTS.md (or CLAUDE.md) in that folder and follow it. If System/config.json doesn't exist yet, run the first-run setup with me in this chat, following .claude/skills/lacuna-setup/SKILL.md; you run any commands, I don't use a terminal. When I attach a file here, save a copy to the folder's Inbox/ and file it with python3 System/ingest.py. Tutor me only from my notes in Sources/, cite the file and line, say so when something isn't in my notes, and save every graded answer with python3 System/log.py.
```

If your AI can't open folders on your computer (ChatGPT or Gemini on the web, or a phone), it can't follow the file steps above. Use `tutor.md` instead, and upload `System/brief.md` plus the notes for today's topic at the start of each session. Uploaded copies don't update by themselves, so upload fresh ones each time.
