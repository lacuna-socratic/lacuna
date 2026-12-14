# Error types

Every miss gets one of these. It's the core idea of Lacuna: **a miss isn't one thing**, and each kind needs a different fix. On clinical exams, many misses are reasoning errors rather than missing facts, so adding more content often doesn't help.

| Type | What happened | Sounds like | The fix |
|---|---|---|---|
| `knowledge` | You didn't know the fact or the management | "I've never seen that" | Learn it once, as a decision: *see this → do this* |
| `misread` | You knew it, but missed a word in the stem or took the bait | "Oh, it said *pregnant*" | Drill the stem cue you skipped. Read the last line first |
| `wrong-branch` | You knew the disease, but picked the wrong next step | "I knew it was X, I just did Y first" | Drill the algorithm: what comes first, and what would flip it |
| `guideline` | You missed a number: an age, interval, threshold or cutoff | "I thought screening started at 50" | One line with the exact number, checked against the current guideline |
| `ai-override` | You were right, then switched after asking an AI | "I changed it after I checked" | No AI during practice exams. Trust a reasoned first answer |

## How to tag a miss
Ask: *If I had read the stem perfectly, would I have known the answer?*
- No → `knowledge` (or `guideline` if it was a number).
- Yes, but I read it wrong → `misread`.
- Yes, and I read it right, but I chose a step out of order → `wrong-branch`.

## Why it matters
The Dashboard's **How you lose points** table counts your misses by type. If `wrong-branch` and `misread` outnumber `knowledge`, your problem is how you reason under time, and building a bigger outline won't fix it.
