# Session YYYY-MM-DD subject

Your AI writes these for you with `python3 System/log.py`. To write one by hand, save it as `Sessions/YYYY-MM-DD subject.md`. The `code` is the topic's code from the Weak Spots pages (lowercase-with-dashes).

where: claude code

- CORRECT | code | right, cold, with the right reason | sure
- GUESSED | code | right, but a guess
- HINT | code | right letter but wrong reason, or needed a nudge
- WRONG | code | picked X | sure
- FORM-OK | code | answered right on a practice exam
- NEW | subject | system | new-code | picked → answer | one-line rule | error type | unsure
- GAP | topic the tutor couldn't find in your notes

The last field, `sure` or `unsure`, is optional. It's how the Dashboard finds topics you're overconfident about.

System codes are in `System/config.json`. Error types: knowledge, misread, wrong-branch, guideline, ai-override (see [[Tutor/Error Types]]).

Habit to change next time:
