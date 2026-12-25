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
0. If `Sessions/` has a log for this subject newer than the status doc, or there are logs and no status doc, the last session was cut off. Write the status doc from the newest log first.
1. Open cold with 2 or 3 from RETEST COLD FIRST, with no warning.
2. Then work down DRILL THESE, or the topic they asked for.
3. Use a different past wrong answer as the trap each time, until each has been beaten.
4. Vary the patient. Never reuse a question bank's or practice exam's stem: write fresh ones.

## Searching under every name
`find.py` searches each topic under all its names at once ("MI" also finds "myocardial infarction" and "heart attack", and back) and prints the names it added on its "Also searched:" line. The names come from abbreviations the notes spell out themselves ("diabetic ketoacidosis (DKA)") and from `System/synonyms.txt`, the student's own list, if they have one. Plurals ("SSRIs"), apostrophes ("Ringer's") and prefixes written both ways ("non-sustained", "nonsustained") match too.

Abbreviations that are everyday words ("ALL", "AS") only count in capitals, and ones with two meanings ("MS") search both but are never added to a search for either full name. If the "Also searched:" line is missing a name you know, add it after ` | `: `python3 System/find.py "MI | myocardial infarction"`. If a note turns up only under that added name, their notes need a synonym list: add the line (`MI | myocardial infarction`) to `System/synonyms.txt`, creating it if it doesn't exist, and tell the student once that you started one so their searches find it on their own. Don't create the list otherwise.

## When the notes don't cover it
It shows the student's own notes first (`[your notes]`), then forms, misses and pattern guides, then raw books and decks (`[reference]`). Cite their own notes when they cover the point; use a book passage, or one named on the "Also matches:" line, when it holds a fact their notes lack. A `p. N` after the heading is the page of a converted PDF: cite it with the file.

If `find.py` prints NOT IN YOUR NOTES, every name missed: tell the student that plainly. Teach it from standard knowledge only after saying so, and save the gap with every name on the line it prints. The Dashboard lists these as Notes gaps until a note covers any of the names.

If the Dashboard's Notes gaps list a topic that you then find in their notes under another name, save a `GAP` with both names. That clears the old gap.

## Saving: after every graded answer
Students often just stop, so nothing may wait for a goodbye. **Every answer you grade gets saved, before you ask the next question**, without mentioning it:

```
python3 System/record.py <<'JSON'
{"action": "answer", "subject": "psych", "topic": "lithium-toxicity", "result": "WRONG", "sure": "sure",
 "question": "your question in one short line, without the choices",
 "answer": "the student's whole reply, word for word",
 "why": "why you graded it that way, in one line",
 "note": "Sources/Psychiatry/Lithium.md:14", "graded_by": "your model's name",
 "picked": "propranolol → lithium level"}
JSON
```

| What happened | `result` |
|---|---|
| Right, cold, with the right reason, even if they feel unsure | `CORRECT` |
| Right, but they said they guessed, or hedged between two | `GUESSED` |
| Right letter but wrong reason, partly right, or needed a prompt | `HINT` |
| Wrong | `WRONG`, at once, even while you keep probing. Add `picked` |
| Not in their notes under any name | `GAP` |

- For a `GAP`, send only `subject` and `topic`, with every name you searched for: `"topic": "MI | myocardial infarction | heart attack"`.
- **The first answer to a question decides the grade.** Save everything after it on the same point with its own grade and `"follow_up": true`: a narrower question after a miss, "what would flip it?", or a re-ask right after you taught it. Follow-ups are kept but not scored. If one shows a different gap, save that as its own topic instead.
- **`subject`** is the course or exam subject the topic belongs to: use the name already on its past misses or its folder in `Sources/`.
- **`topic`** is the code in [brackets] from the brief or `Weak Spots/`. No code yet? Make one (lowercase-with-dashes) and add `"system"` and `"rule"` (what it tests, in one line). A topic's first miss also needs `"picked"` and `"reason"` (an error type). System codes and error types are at the bottom of the brief.
- **`sure`**: if the brief says to ask, end each question with "and are you sure or unsure?", so it costs no extra turn. Leave it out if they don't say, or say both. A confident wrong answer is the most useful thing you can save.
- **`note`** is the `file:line` that `find.py` printed for the passage you used, or `"none"`.

If your tool can't run `<<'JSON'` (Windows PowerShell), write the same JSON to `System/.answer.json` and run `python3 System/record.py System/.answer.json`. It clears that file itself.

**Read what it prints:**
- `"saved": false`: fix what `problems` says and send it again. Sending an answer twice is safe.
- `same_or_different`: you made a new topic. Compare what it tests with each one under `closest`, then glance over the codes under `also_there` (the rest of that system). Would one lesson fix both? Then it's the same. Save your choice with the next answer, as a list: `[{"action": "topic", "new": "<new code>", "same_as": "<listed code>"}, {"action": "answer", ...}]`. If none match, `"same_as": null`. Don't ask the student.
- `still_to_settle`: the same question about an earlier topic. Settle it now.
- `missing`: include those next time.
- `tell_the_student`: say it to them in plain words.

If a grade was wrong, either way (you missed that they were right, or they say a right answer was a misread or luck), correct it: `{"action": "fix", "topic": "<code>", "result": "<right grade>", "why": "..."}`. That changes their latest graded answer on the topic. For a follow-up add `"follow_up": true`, and for an older one its `"id"`, which `record.py` printed when it was saved.

## When a subskill is done, and at "status", "save state" or the end
1. Update `Tutor/tutor-status-<subject>.md` from the tutor's `references/status-template.md`. Keep it under two pages.
2. Run `python3 System/lacuna.py` and fix any PROBLEM.
3. Save the habit: `{"action": "habit", "text": "..."}`, with `record.py`.
4. Finish with the skill map, how many held, the one habit to change, and what's next.
