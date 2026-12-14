---
name: incorrects-merger
description: Merges a student's missed questions (a question bank export, a flashcard export of their misses, or Lacuna's own ledger) into their decision-first outline, classifying each miss by error type (knowledge / misread / wrong-branch / guideline) and folding it in as a next-step correction, a trap or a guideline number. Use when they ask to merge, integrate or enrich an outline with their incorrects, or "do what you did for renal" for another system.
---

# Incorrects → outline merge

Stage 2 of the outline pipeline (after `hy-source-outline`, before `core-pass-layer`).

**Why error type matters:** a flashcard or an export stores the *fact*. It doesn't store *why* the student missed the question. On clinical boards most misses are reasoning errors: a misread stem, the wrong branch of an algorithm, a wrong threshold. So this skill tags each miss by error type and merges it by type, so the outline captures the decision gap, not just another fact.

## Inputs
1. **Backbone:** the decision-first outline (`.md`). It's the source of truth: don't change its structure or remove content.
2. **Misses**, any of:
   - a CSV or tab-separated export from their question bank or flashcard app
   - plain text they paste
   - in a Lacuna vault, rows from `System/misses.csv` for this system (filter on the `system` column)

Peek at a big export first (`head -5`, `wc -l`); don't print the whole file.

## Step 1: parse the misses
Write a short Python script for the export's real columns. Clean it as you go:
- cloze markup (double curly braces with a number, like `c1::`) → just the hidden text
- HTML tags → plain text
- keep only rows for this system (match on a tag or column)
- if a row carries an error tag (for example `err::wrong-branch`), use it

Print the count and the error-type distribution, and sanity-check them with the student.

## Step 2: classify each miss
| Error type | What it means | How it enters the outline |
|---|---|---|
| `knowledge` | Didn't know the fact or management | A new **NBS** decision, or `[GAP]` if the backbone lacks the topic |
| `misread` | Knew it; missed a qualifier in the stem | A `🎯 **PEARL:**` on the stem cue they missed |
| `wrong-branch` | Picked a plausible but wrong next step | A `⚠️ **TRAP:**` naming that step and why the right branch wins |
| `guideline` | Missed an age, interval or threshold | A `📋 **GUIDELINE:**` with the number |
| `ai-override` | Was right, switched after asking an AI | A `⚠️ **TRAP:**` noting the original reasoning was right |
| untagged | — | Infer from the explanation; default `knowledge`, and say how many you inferred |

Then match each miss to the backbone:
| Situation | Action |
|---|---|
| Concept present; the miss adds exam framing | Attach the callout to the existing decision block |
| Concept present; the miss shows the wrong-answer pull | Add a `⚠️ TRAP` under that block |
| Concept absent | A new `[GAP]` decision block in the right section |
| Fully redundant | Skip it |

Never flatten a `wrong-branch` or `guideline` miss into a plain fact bullet: the correction *is* the point.

## Step 3: edit a copy of the outline
Insert each callout under its anchor line (the decision block it belongs to). Rules:
- Don't summarize, shorten or remove backbone content. Don't duplicate what's there.
- No separate "question bank notes" section: integrate inline.
- Write every line in your own words. **Never paste a question stem or an explanation** from the export.
- Keep the legend at the top.

Example, for a `wrong-branch` miss:
```markdown
- **Pregnant, bacteria on urine culture, no symptoms** → **NBS:** treat with antibiotics
  - ⚠️ **TRAP:** "no symptoms, so observe": in pregnancy it's treated to prevent pyelonephritis
```

## Step 4: deliver
Save the merged outline next to the original as `<System> Outline (merged).md` and tell them to keep using it as the new backbone. Report a one-line error-type summary, for example "18 misses: 7 wrong-branch, 5 guideline, 4 knowledge, 2 misread". If reasoning errors (wrong-branch + misread) outnumber knowledge, say so plainly: more content won't fix that; drilling decisions will.

In a Lacuna vault, also offer to add any misses that aren't in `System/misses.csv` yet (via `lacuna-sync`), so the Dashboard counts them.
