---
name: lacuna-tutor
description: Start or resume a tutoring session in a Lacuna vault, aimed at the student's weakest topics and logged answer by answer. Use for "teach me", "tutor me", "quiz me", "drill me", "let's study", "resume", and the tutor's "status" or "save state".
---

# Tutor

**The tutor is the `socratic-tutor` skill.** Load it first and follow it exactly: its question loop, strict grading, skill map and commands. This file only says where Lacuna keeps what it needs, and how to save.

If a practice exam, graded quiz or real exam is in progress, stop and say so. If `System/config.json` is missing, run `lacuna-setup` first.

## Where the tutor finds things
| It needs | In Lacuna |
|---|---|
| What to drill | Run `python3 System/lacuna.py`, then read `System/brief.md`: RETEST COLD FIRST, then DRILL THESE |
| Past misses on a topic | Search `Weak Spots/` for the topic's code and read only that section. Don't show it to the student first |
| Their notes | `python3 System/find.py "<topic>"` (add `--in "<Subject>"`). It searches every name for the topic; see below. Teach from what it prints and cite the `file:line` |
| Status doc | `Tutor/tutor-status-<subject>.md`. If it exists, resume from it |
| Their rules | `Tutor/Rules.md`, plus `Tutor/answer-rules-<subject>.md` if there is one |

## Choosing what to ask
0. If `Sessions/` has a log for this subject newer than the status doc, the last session was cut off. Bring the status doc up to date from that log first.
1. Open cold with 2 or 3 from RETEST COLD FIRST, with no warning.
2. Then work down DRILL THESE, or the topic they asked for.
3. Use a different past wrong answer as the trap each time, until each has been beaten.
4. Vary the patient. Never reuse a question bank's or practice exam's stem: write fresh ones.

## Searching under every name
`find.py` searches each topic under all its names at once ("MI" also finds "myocardial infarction" and "heart attack", and back) and prints the names it added on its "Also searched:" line. The names come from abbreviations the notes spell out themselves ("diabetic ketoacidosis (DKA)") and from `System/synonyms.txt`, the student's own list, if they have one. Plurals ("SSRIs"), apostrophes ("Ringer's") and prefixes written both ways ("non-sustained", "nonsustained") match too.

Abbreviations that are everyday words ("ALL", "AS") only count in capitals, and ones with two meanings ("MS") search both but are never added to a search for either full name. If the "Also searched:" line is missing a name you know, add it after ` | `: `python3 System/find.py "MI | myocardial infarction"`. If a note turns up only under that added name, their notes need a synonym list: add the line (`MI | myocardial infarction`) to `System/synonyms.txt`, creating it if it doesn't exist, and tell the student once that you started one so their searches find it on their own. Don't create the list otherwise.

## When the notes don't cover it
It shows the student's own notes first (`[your notes]`), then forms, misses and pattern guides, then raw books and decks (`[reference]`). Cite their own notes when they cover the point; use a book passage, or one named on the "Also matches:" line, when it holds a fact their notes lack. A `p. N` after the heading is the page of a converted PDF: cite it with the file.

If `find.py` prints NOT IN YOUR NOTES, every name missed: tell the student that plainly. Teach it from standard knowledge only after saying so, and log the gap line it prints, which carries every name: `GAP | MI | myocardial infarction | heart attack`. The Dashboard lists these as Notes gaps until a note covers any of the names.

If the Dashboard's Notes gaps list a topic that you then find in their notes under another name, log `GAP | <listed name> | <name the notes use>`. That clears the old gap.

## Saving: after every graded question
Students often just stop, so nothing may wait for a goodbye. Before asking the next question, run this without mentioning it:

```
python3 System/log.py <subject> "RESULT | code | note | sure"
```

- right, cold, with the right reason → `CORRECT`
- right, but they said they guessed, or hedged between two → `GUESSED`
- right letter but wrong reason, or needed a prompt → `HINT`
- wrong → `WRONG` at once, even while you keep probing
- right only because you just taught it → no line
- wrong on a topic with no code yet → `NEW | subject | system | new-code | picked → answer | one-line rule | error type`
- not in their notes under any name → `GAP | topic | other names`

If `ask_confidence` is true in `System/config.json`, ask "sure or unsure?" before you grade, and add `sure` or `unsure` as the last field. A confident wrong answer is the most useful thing you can log.

It also updates the Dashboard and the brief. If it prints NOTHING SAVED, fix the line and run it again. Use only codes from the brief or `Weak Spots/`; system codes and error types are listed at the bottom of the brief.

## When a subskill is done, and at "status", "save state" or the end
1. Update `Tutor/tutor-status-<subject>.md` from the tutor's `references/status-template.md`. Keep it under two pages.
2. Run `python3 System/lacuna.py` and fix any PROBLEM.
3. Finish with the skill map, how many held, the one habit to change, and what's next.
