# Lacuna

**Lacuna finds the gaps in what you know, and closes them.**

A free study vault and AI tutor for any exam, built from your own notes. It comes ready for Step 2 CK, COMLEX Level 2-CE and the clerkship shelves, and setup adapts it to any other exam or subject.

Lacuna is one folder you keep on your computer. Open it in [Obsidian](https://obsidian.md) to read your notes and see what to study next. Open it with an AI such as Claude, and the AI becomes your tutor: it quizzes you on your weak spots, teaches only from your notes, and keeps score. Everything stays in plain files you own.

Website: https://lacunamethod.net · Method: [METHOD.md](.lacuna/docs/METHOD.md)

<!-- Demo GIF goes here -->

## What it does

- **Your notes become the textbook.** Drop your notes in `Inbox/`, in any mess. Lacuna files them by subject (for Step, by body system or clerkship, your choice), shows you every move first, and links each one to the topics you've missed. The tutor teaches only from them, cites the file and line, and tells you when something isn't there.
- **Every miss is tagged with why.** Didn't know it, misread it, right idea but wrong next step, missed a cutoff, or switched after asking an AI.
- **The Dashboard picks what's next.** Your biggest gaps, weighted by how much of the exam each system covers.
- **Root Gaps: the gap under your gaps.** When several misses rest on one basic, Lacuna checks that basic and draws a path: the basic, the topics that rest on it, and what to do next.
- **Cold retests, spaced out.** A topic only counts as fixed after two cold right answers on different days and a right answer on a later practice exam. Fixed topics still come back for a check.
- **Honest about guesses.** A lucky guess earns no credit, and topics you were *sure* about and got wrong get their own list.
- **Shows what's untested.** Systems with no evidence yet are listed, so silence isn't mistaken for strength.

## Quickstart

No terminal. You need Claude's desktop app and a paid Claude plan.

1. **Add Lacuna to Claude.** Open **Customize**, then **Plugins**, **Add**, **Add marketplace**, and paste `lacuna-socratic/lacuna`.
2. **Press Install on Lacuna.** ("Lacuna Research" is an unrelated plugin by someone else.)
3. **Make a folder for your vault**, in Documents or a backed-up folder like iCloud Drive or OneDrive. Not Downloads or the Desktop.
4. **Open that folder in the Code tab** and start a new session.
5. **Say "set up Lacuna here".** It asks about your exam, one question at a time, builds your Dashboard, and walks you through opening the folder in [Obsidian](https://obsidian.md).

Then drop your notes in `Inbox/`, say **"sync"**, and say **"teach me"**. Three more to try:

- "Organize my vault."
- "I just finished a practice exam. Log my misses."
- "Quiz me on my weakest topic."

**Already have a vault from the ZIP?** Do steps 1 and 2, open your vault in the Code tab and say **"move my vault to the plugin"**. Claude shows what it will remove, only Lacuna's own copied files, and asks first; your notes, misses, scores and settings stay. Vaults that don't move keep working, and "update Lacuna" still updates them.

**Updating the plugin:** Customize → Plugins → Add → Manage marketplaces → Check for updates. Your vault isn't touched.

**Using Claude Code in a terminal?** `/plugin marketplace add lacuna-socratic/lacuna`, then `/plugin install lacuna@lacuna-socratic`, then `/lacuna setup` in your vault's folder.

### With ChatGPT, Gemini or another AI

Make a folder, open it in your AI, and send this. It sets Lacuna up, or updates it if it's already there:

> Read https://lacunamethod.net/start.txt and follow it to set up or update Lacuna in this folder.

Rather do it by hand? [Download the ZIP](https://github.com/lacuna-socratic/lacuna/releases/latest/download/lacuna.zip), unzip it into your folder, and say **"set me up"**.

Step by step: [the install guide](https://lacunamethod.net/install). Want to look around first? Say **"show me a demo"** once Lacuna is set up.

## Works with

Use one AI chat or project for Lacuna, attached to your vault folder, and study only there. That's where you add files and get tutored. Step by step for each app: [Connect your AI](https://lacunamethod.net/install#connect).

| AI | How it connects |
|---|---|
| Claude (recommended) | Desktop app, Code tab, with the plugin. The plugin hasn't been tested in Cowork yet |
| ChatGPT | Desktop app: make a project, then Edit project → Add folder. Setup asks you to paste `Tutor/Skills/project-instructions.md` |
| Gemini | Mac app, or Windows app on Windows 11 24H2 or later: click **Task** below the text box, then add the vault (Mac: Connected folders → Add Mac folder; Windows: Folder → Add new folder). Google limits this to adults with a personal account, outside the EEA, UK, Switzerland and Nigeria. We haven't tested whether Gemini can run Lacuna's scripts. Without them, paste a prompt from `Tutor/Skills/` and upload your brief each session |

It works with what you already have: your own notes, including your notes on the questions you missed, a review book you own, and NBME or COMSAE practice exams. It doesn't come with any of them.

## What's in this repo

The top level of this repo **is** the vault, so the folder you download Lacuna into becomes your vault.

| Path | What it is |
|---|---|
| `Start Here.md`, `Dashboard.md`, `Sources/`, `Inbox/`, `Sessions/`, `Tutor/`, … | The Obsidian vault. Your own notes and data in it stay out of git |
| `System/` | The engine (Python 3.9+, no installs) |
| `.claude/skills/` | Claude skills: setup, tutor, sync, organize, coach, tidy, outline builders |
| `Tutor/Skills/` | The same method as plain prompts for any AI tool |
| `AGENTS.md` | What the AI follows in your vault, including setup |
| `.lacuna/` | For developers: tests, sample data, the method and the content check. Hidden in Obsidian |
| `.claude-plugin/`, `skills/`, `hooks/` | The Claude Code plugin and its marketplace. Left out of the ZIP |

You can move or rename your vault folder any time. Nothing stores where it lives.

When Claude opens the folder, a small hook in `.claude/settings.json` runs `System/lacuna.py hello` to print a one-line status. About once a week it also checks for a new version (see [Privacy](#privacy)).

The website lives in its own repo, [lacuna-socratic/lacuna-site](https://github.com/lacuna-socratic/lacuna-site).

## What the plugin runs

The plugin is the same files as the ZIP. Everything it runs is local Python with no dependencies, and none of it sends anything about you anywhere.

- **When a session starts**, `System/lacuna.py plugin-hello` prints Lacuna's rules and a one-line status for the AI to read. In a folder Lacuna didn't set up, it prints nothing. About once a week it checks in the background whether a newer version is out, so you can be told.
- **When Claude is about to stop**, `System/guard.py` reads that session's transcript, which Claude Code keeps on your computer. If you're being tutored and have answered three or more questions since your answers were last saved, it asks Claude to save them first. It writes nothing and runs nothing else.
- **The commands** (`/lacuna`, `/quiz`, `/log-misses`, `/import`) and the skills in `.claude/skills/` run the scripts in `System/` on your vault folder. They read and write only that folder, and refuse to run in one Lacuna didn't set up.
- **Updates** come through Claude's Plugins page. The plugin never downloads anything itself. Only a vault from the ZIP uses `System/update.py`, which downloads the latest release from GitHub when you ask it to. That download and the weekly version check go to github.com, the only network address in Lacuna's code, and `plugin.json` declares it.

No account, no analytics, no data collected. Lacuna is a study aid for exams, not medical advice, and it isn't for real patient information.

## What it isn't

- **Not a question bank or a review book.** It ships no questions, explanations or flashcards. You bring material you own.
- **Not medical advice.** It's a study aid. Check numbers against current guidelines.
- **Not a promise about your score.** It shows you where your gaps are. Closing them is still your work.
- **Not a place for patient information.** Never put real patient details in your vault.

## Disclaimer

Lacuna is an independent project. It is not affiliated with or endorsed by the NBME, the NBOME, the FSMB, the USMLE, AMBOSS, Mehlman Medical, AnKing, First Aid, Jane Street, Anthropic, OpenAI, Google or Obsidian. Their names are used only to say what Lacuna can work alongside. You are responsible for only putting in material you have the right to use, and for keeping your own vault private.

USMLE is a joint program of the FSMB and the NBME. COMLEX-USA is a registered trademark of the NBOME. All other names and trademarks belong to their owners.

Lacuna is provided as is, without warranty of any kind (see the licenses). AI tutors make mistakes: check every number and cutoff against current guidelines.

## Privacy

Lacuna has no accounts, no server and no telemetry. Its scripts never send your notes or answers anywhere, and your vault's notes, misses and settings stay in your folder. About once a week, Lacuna asks GitHub for the number of the latest version, so it can tell you about an update. That request holds nothing about you or your vault; like any web page you open, GitHub sees your internet address. To turn it off, tell your AI "stop checking for updates". The AI app you connect reads the files you let it read, under that app's own privacy terms. The website sets no cookies, is hosted on Cloudflare, and may count page views with cookie-free Cloudflare Web Analytics. GitHub counts ZIP downloads.

## Licenses

- Code and skills: [MIT](LICENSE)
- Templates, samples and docs: [CC BY 4.0](LICENSE-CONTENT)

## Credits

- The `socratic-tutor` skill is adapted from Jane Street's Socratic tutor skill (MIT). See `.claude/skills/socratic-tutor/LICENSE-janestreet`.
- Step 2 CK system weights come from the public USMLE content outline.

## Contributing

Issues and pull requests are welcome. Read [CONTRIBUTING.md](.github/CONTRIBUTING.md) first: the content rules are strict.
