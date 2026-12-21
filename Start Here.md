# Start Here

**Open the [[Dashboard]]. Study the top topic. Claude (or your AI) does the bookkeeping.**

Lacuna is a study vault that finds the gaps in what you know and closes them. It has three parts:

1. **Your notes** live in `Sources/`. The tutor teaches only from them, and tells you when something isn't there.
2. **Your misses** live in `System/misses.csv`. Every wrong answer is tagged with *why* you missed it (see [[Tutor/Error Types|error types]]).
3. **Your tutor** asks one question at a time, puts your old trap in the answer choices, and logs every answer, so the [[Dashboard]] always shows what's actually weak.

## Where you study
**Always study in the AI chat or project that's attached to this folder** (in Claude: the Code tab with this folder open, or your Lacuna project). A chat anywhere else can't see your notes or save your answers, so the Dashboard never learns from it.

## What you do
| When | Do this |
|---|---|
| First time | Open this folder in your AI and say "set me up". It asks a few questions and does the rest |
| Daily | Read **Do this next** on the Dashboard, then say "teach me" |
| After a practice exam | Drop the results file in `Inbox/` with one line on how you took it (timed? looked anything up?), then say "sync" |
| Notes in a mess | Say "organize my vault". It shows you every move first, and "undo the last organize" puts them back |
| Sunday | Say "weekly review" |
| New exam date or goal | Tell your AI, or edit `System/config.json` |
| A new Lacuna version is out | Say "update Lacuna" (with the plugin, Claude shows you where to click). Your notes, misses and settings stay as they are |

## Your folders
Each one appears when there's something to put in it.

| Folder | What it's for |
|---|---|
| `Inbox` | Drop anything new here. It empties itself when you say "sync", or when you attach a file in your AI chat |
| `Sources` | Your notes, by subject. **This is what the tutor reads.** Move, rename and edit freely: links to them are rebuilt from where they are |
| `Library` | Originals (PDF, Word) for you to read. Kept out of git, **so back it up** |
| `Sessions` | One log per tutoring session. Written for you |
| `Weak Spots`, `Dashboard` | Rebuilt from your data. Don't edit them |
| `Tutor` | How the tutor works with you: rules, playbook, plan |

## Moving this folder
You can move or rename this folder whenever you like. Nothing in Lacuna stores where it lives. Close Obsidian and your AI first, move it, then open it again from the new place in both.

## Five habits that keep it honest
1. **Take practice exams timed, alone, with no lookups.** Otherwise it learns from scores that aren't yours.
2. **Answer before you look, with a reason.** Say "guessed" when you guessed: a lucky guess shouldn't count as knowing it.
3. **Just stop when you're done.** Every answer is saved as you go.
4. **Don't edit** the Dashboard or Weak Spots. Put your own notes in `Sources`.
5. **Only material you own goes in.** Your notes, your exports, your review books. Never share them publicly.

## Don't
- Don't ask any AI for help during a practice exam, graded quiz or real exam.
- Don't put anything about real patients in this vault.

*Lacuna is a study aid, not medical advice. Check numbers against current guidelines.*
