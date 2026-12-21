# Lacuna

**Lacuna finds the gaps in what you know, and closes them.**

A free study vault and AI tutor for any exam, built from your own notes. It comes ready for Step 2 CK, COMLEX Level 2-CE and the clerkship shelves, and setup adapts it to any other exam or subject.

Lacuna is one folder you keep on your computer. Open it in [Obsidian](https://obsidian.md) to read your notes and see what to study next. Open it with an AI such as Claude, and the AI becomes your tutor: it quizzes you on your weak spots, teaches only from your notes, and keeps score. Everything stays in plain files you own.

Website: https://lacunamethod.net · Method: [METHOD.md](.lacuna/docs/METHOD.md)

<!-- Demo GIF goes here -->

## What it does

- **Your notes become the textbook.** Drop your notes in `Inbox/`. The tutor teaches only from them, cites the file and line, and tells you when something isn't there.
- **Every miss is tagged with why.** Didn't know it, misread it, right idea but wrong next step, missed a cutoff, or switched after asking an AI.
- **The Dashboard picks what's next.** Your biggest gaps, weighted by how much of the exam each system covers.
- **Cold retests, spaced out.** A topic only counts as fixed after two cold right answers on different days and a right answer on a later practice exam.
- **Honest about guesses.** A lucky guess earns no credit, and topics you were *sure* about and got wrong get their own list.
- **Shows what's untested.** Systems with no evidence yet are listed, so silence isn't mistaken for strength.

## Quickstart

No terminal. Your AI does the setup with you.

1. **Make a folder for your vault**, in Documents or a backed-up folder like iCloud Drive or OneDrive. Not Downloads or the Desktop.
2. **Open that folder in your AI.** Claude's desktop app (recommended): the **Code** tab, then choose the folder.
3. **Paste this into the chat:**
   > Set up Lacuna in this folder. Download https://github.com/lacuna-socratic/lacuna/releases/latest/download/lacuna.zip, unzip it here, and move everything from the lacuna folder inside it into this folder, hidden files too. Don't delete or overwrite anything already here. Then read AGENTS.md and set me up, one question at a time.

   Rather do it by hand? [Download the ZIP](https://github.com/lacuna-socratic/lacuna/releases/latest/download/lacuna.zip), unzip it into your folder, and say **"set me up"**.
4. **Answer its questions.** It checks the folder, checks Python, asks about your exam and the sources you own, builds your Dashboard, and walks you through opening the folder in [Obsidian](https://obsidian.md).
5. **Study in that same chat or project every time.** Attach your notes, then say **"teach me"**. A chat that isn't attached to the folder can't see your notes or save your answers.

Want to look around first? Once Lacuna is in your folder, say **"show me a demo"**.

### Or install the Claude Code plugin

In Claude Code (or Claude's Code tab), Lacuna also comes as a plugin. Your folder then holds only your own notes, misses, Weak Spots, Dashboard and settings, and Lacuna updates through Claude Code.

1. In Claude Code, type `/plugin marketplace add lacuna-socratic/lacuna`, then `/plugin install lacuna@lacuna-socratic`.
2. Open the folder you want as your vault and say **"set up Lacuna here"** (or type `/lacuna setup`).

Then just talk to it; `/quiz`, `/log-misses` and `/import` are there if you like commands. Three to try:

- "Quiz me on my weakest cardiology topic."
- "I just finished a practice exam. Log my misses."
- "Turn the PDF I attached into notes I can study from."

Already have a vault from the ZIP? Install the plugin, open your vault and say **"move my vault to the plugin"** (or just "update Lacuna"). Claude shows what it will remove, only Lacuna's own copied files, and asks first; your notes, misses, scores and settings stay. Vaults that don't move keep working, and "update Lacuna" still updates them.

**Updating:** say **"update Lacuna"** in that chat. It replaces only Lacuna's own files and never touches your notes, misses or settings. Set up before v0.3.1? The first time, paste the sentence under [Update Lacuna](https://lacunamethod.net/install#update) instead.

Step by step, with ChatGPT and Gemini too: [the install guide](https://lacunamethod.net/install).

## Works with

Use one AI chat or project for Lacuna, attached to your vault folder, and study only there. That's where you add files and get tutored. Step by step for each app: [Connect your AI](https://lacunamethod.net/install#connect).

| AI | How it connects |
|---|---|
| Claude (recommended) | Desktop app, Code tab: choose the vault folder (or a Cowork project made from it). The skills load by themselves |
| ChatGPT | Desktop app: make a project, then Edit project → Add folder. Setup asks you to paste `Tutor/Skills/project-instructions.md` |
| Gemini | Mac app: add the vault under Connected folders. On the web, paste a prompt and upload your brief each session |

It works with what you already use: question-bank exports, a review book you own, NBME or COMSAE practice exams, your own notes. It doesn't come with any of them.

## What's in this repo

The top level of this repo **is** the vault, so the folder you download Lacuna into becomes your vault.

| Path | What it is |
|---|---|
| `Start Here.md`, `Dashboard.md`, `Sources/`, `Inbox/`, `Sessions/`, `Tutor/`, … | The Obsidian vault. Your own notes and data in it stay out of git |
| `System/` | The engine (Python 3.9+, no installs) |
| `.claude/skills/` | Claude skills: setup, tutor, sync, coach, tidy, outline builders |
| `Tutor/Skills/` | The same method as plain prompts for any AI tool |
| `AGENTS.md` | What the AI follows in your vault, including setup |
| `.lacuna/` | For developers: tests, sample data, the method and the content check. Hidden in Obsidian |
| `.claude-plugin/`, `skills/`, `hooks/` | The Claude Code plugin and its marketplace. Left out of the ZIP |

You can move or rename your vault folder any time. Nothing stores where it lives.

When Claude opens the folder, a small hook in `.claude/settings.json` runs `python3 System/lacuna.py hello` to print a one-line status. It's local code only and never touches the network.

The website lives in its own repo, [lacuna-socratic/lacuna-site](https://github.com/lacuna-socratic/lacuna-site).

## What the plugin runs

The plugin is the same files as the ZIP. Everything it runs is local Python with no dependencies, and none of it sends anything anywhere.

- **When a session starts**, `System/lacuna.py plugin-hello` prints Lacuna's rules and a one-line status for the AI to read. Outside a Lacuna vault (a folder without `System/config.json`) it prints nothing.
- **When Claude is about to stop**, `System/guard.py` reads that session's transcript, which Claude Code keeps on your computer. If you're being tutored and have answered three or more questions since your answers were last saved, it asks Claude to save them first. It writes nothing and runs nothing else.
- **The commands** (`/lacuna`, `/quiz`, `/log-misses`, `/import`) and the skills in `.claude/skills/` run the scripts in `System/` on your vault folder. They read and write only that folder.
- **Updates** come through Claude Code: say "update Lacuna" and Claude runs `claude plugin update` for you. The plugin never downloads anything itself. Only a vault from the ZIP uses `System/update.py`, which downloads the latest release from GitHub when you ask it to. That download, from github.com, is the only network address in Lacuna's code, and `plugin.json` declares it.

No account, no analytics, no data collected. Lacuna is a study aid for exams, not medical advice, and it isn't for real patient information.

## What it isn't

- **Not a question bank or a review book.** It ships no questions, explanations or flashcards. You bring material you own.
- **Not medical advice.** It's a study aid. Check numbers against current guidelines.
- **Not a promise about your score.** It shows you where your gaps are. Closing them is still your work.
- **Not a place for patient information.** Never put real patient details in your vault.

## Disclaimer

Lacuna is an independent project. It is not affiliated with or endorsed by the NBME, the NBOME, the FSMB, the USMLE, UWorld, AMBOSS, Mehlman Medical, AnKing, First Aid, Jane Street, Anthropic, OpenAI, Google or Obsidian. Their names are used only to say what Lacuna can work alongside. You are responsible for only putting in material you have the right to use, and for keeping your own vault private.

USMLE is a joint program of the FSMB and the NBME. COMLEX-USA is a registered trademark of the NBOME. All other names and trademarks belong to their owners.

Lacuna is provided as is, without warranty of any kind (see the licenses). AI tutors make mistakes: check every number and cutoff against current guidelines.

## Privacy

Lacuna has no accounts, no server and no telemetry. Its scripts never send anything over the network, and your vault's notes, misses and settings stay in your folder. The AI app you connect reads the files you let it read, under that app's own privacy terms. The website sets no cookies, is hosted on Cloudflare, and counts page views with cookie-free Cloudflare Web Analytics. GitHub counts ZIP downloads.

## Licenses

- Code and skills: [MIT](LICENSE)
- Templates, samples and docs: [CC BY 4.0](LICENSE-CONTENT)

## Credits

- The `socratic-tutor` skill is adapted from Jane Street's Socratic tutor skill (MIT). See `.claude/skills/socratic-tutor/LICENSE-janestreet`.
- Step 2 CK system weights come from the public USMLE content outline.

## Contributing

Issues and pull requests are welcome. Read [CONTRIBUTING.md](.github/CONTRIBUTING.md) first: the content rules are strict.
