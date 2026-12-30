---
name: lacuna-coach
description: Weekly review for a Lacuna vault. Judge what is working from real results, change at most one strategy, and tell the student what to do next week. Use for "weekly review", "how am I doing" or "what should change".
---

# Weekly review

Run `lacuna-sync` first. Then answer these from the data, not from impressions:

1. **Did scores move?** Compare timed, unassisted practice exams only (`System/exams.csv`, conditions column). Assisted or repeated exams don't count.
2. **Did tutoring carry over?** Count topics marked "Didn't transfer" on the Dashboard. If more than a quarter of tutored topics were missed again on an exam, the tutoring method is the problem, not the student.
3. **Which error type grew or shrank?** ("How you lose points.")
4. **Is confidence honest?** ("How sure you were" and "Overconfident.") Sure-and-wrong topics need cold retests before anything new.
5. **What's untested?** Big systems with no data are unknowns, not strengths. Suggest a practice block in one of them.
6. **Is one basic holding several topics back?** ("Missing Link.") If a path's basic is still open, that's next week's focus.
7. **Is the plan realistic?** Compare days left with topics still open.

## Change the playbook
In `Tutor/Playbook.md`, make **at most one** change per week: keep, change or drop one strategy. It needs evidence from at least two exams or two weeks of sessions. With less, write "not enough data" and change nothing. Move dropped strategies to Dropped with the reason. If a rule in `Tutor/Rules.md` should change, propose it; don't edit it yourself.

## Write it up
Add an entry to the top of `Tutor/Coach Log.md` (under the title): `## <date>: <headline>` and at most four bullets: what changed, what it means, next week's one focus, anything needed from the student. Say plainly when things are going badly. Then run `python3 System/lacuna.py` so the Dashboard shows it.

Never predict a score you can't back with their own timed exams, and never promise improvement.
