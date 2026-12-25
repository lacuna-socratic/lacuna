# Contributing to Lacuna

Thanks for helping. Lacuna ships the *method* (structure, templates, engine, skills, prompts), never study content someone else owns.

## The content rules

These are checked automatically, and a pull request that breaks them can't be merged.

- **No third-party study material.** No question stems, explanations, answer keys, flashcard exports or practice-exam text, even paraphrased closely.
- **No patient information** and no rotation case details, ever.
- **Sample notes are written fresh** from public guidelines, with numbers marked as commonly cited where sources differ.
- **No claims about score improvement** anywhere.
- **No school branding.**

Before you commit:

```bash
touch .lacuna/dev-mode                  # once: tells the AI this copy is for development, not studying
git config core.hooksPath .githooks     # once: runs the content check on every commit
python3 .lacuna/scripts/content_check.py --all
python3 -m unittest discover -s .lacuna/tests
```

To keep your own name, school or private project names out of commits, list them one per line in `.lacuna/private-words.txt`. It's git-ignored, and the content check blocks every word in it.

The website lacunamethod.net lives in its own repo, [lacuna-socratic/lacuna-site](https://github.com/lacuna-socratic/lacuna-site).

The repo's top level is the vault students get, so the root `AGENTS.md` is for the tutor. Contributor notes are in `.lacuna/CLAUDE.md`. Never commit your own study data: the `.gitignore` keeps notes, misses, scores and settings out, so don't force-add them.

If the check flags a line that is genuinely safe (for example, an example in documentation), end the line with `content-check: allow` and explain why in the pull request.

## Code

- The engine (`System/`) is Python 3.9+, standard library only. No dependencies.
- Every engine change needs a test in `.lacuna/tests/`.
- Never save a full path anywhere in the vault: students move and rename the folder. A test checks this.
- Setup is the `lacuna-setup` skill, run in chat. Keep its steps working on Mac and Windows.

## Writing

The people using this are medical students, many of them not technical.

- Plain language, short steps.
- Say what to click or type, on Mac and on Windows.
- No hype.

## The method

`.lacuna/docs/METHOD.md` is the single source for how Lacuna works, and `.lacuna/docs/ENGINE.md` shows how the scripts connect and what a change must not break. If you change how the engine scores, retests or labels anything, update it in the same pull request.

## Reporting a problem

Use the issue templates: **Setup help** if you're stuck installing, **Bug** if something behaves wrong. Never paste your notes, your misses, or anything about a patient into an issue. Security problems go through the private report described in [SECURITY.md](SECURITY.md), not an issue.
