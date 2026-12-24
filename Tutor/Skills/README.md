# Prompts for any AI tool

The Lacuna method as plain prompts, for ChatGPT, Gemini or any AI that can't load Claude skills. They come with your vault, in `Tutor/Skills/`.

| Prompt | Use it to | Paste under it |
|---|---|---|
| `project-instructions.md` | Tell an AI project that the connected folder is your vault | Nothing; paste it into the project's instructions |
| `tutor.md` | Get tutored on your weakest topics | `System/brief.md`, plus the notes for that topic |
| `log-format.md` | Have the AI write results Lacuna can read | Nothing; paste it once at the start |
| `outline.md` | Turn a review source you own into a decision-first outline | The source's text |
| `merge-incorrects.md` | Fold your misses into that outline, by error type | The outline, then your misses |
| `core-pass.md` | Condense the merged outline into a short spine | The merged outline |
| `convert-practice-exam.md` | Turn a practice exam's incorrects into a review note | The incorrects export |
| `weekly-review.md` | Judge what's working | `Dashboard.md` |

After a tutoring session in another AI, copy the result lines it gave you into a file in `Sessions/` and run `python3 System/lacuna.py`. Or run `python3 System/log.py` with them, which saves them and updates the Dashboard in one step.

The Claude skills in `.claude/skills/` are the fuller versions of these prompts.
