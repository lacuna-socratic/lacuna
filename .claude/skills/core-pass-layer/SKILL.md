---
name: core-pass-layer
description: Condenses a student's merged, decision-first outline into a short "core pass layer", the load-bearing decision spine for one shelf or system, chosen by how often the exam tests it rather than by how often the student missed it. Use when they ask to condense, compress or distill an outline; ask for a "core", "skeleton", "fundamentals" or "high-yield only" version; or ask what they "need to nail".
---

# Core pass layer

Stage 3 of the outline pipeline:
1. `hy-source-outline` → the backbone (from a source)
2. `incorrects-merger` → the merged outline (backbone + their misses)
3. **this skill** → a short decision spine to hang the rest on

## The problem this skill exists to solve
**A merged outline is a record of what the student got wrong, not a map of what the exam tests.** Every added line exists because a question was missed. So:
- topics they reliably know never produced a miss → the outline is **silent** on them
- topics they reliably miss are heavily elaborated → the outline **over-weights** them

Condensing by "keep what the outline emphasizes most" just produces a shorter gap list. Select by **how often the exam tests a topic**, using your own knowledge of the exam. Use the outline for **phrasing, decision logic and traps** where it covers that material. Then **add back** the high-frequency fundamentals it never captured, and mark them as unverified.

Explain this to the student before or with the delivery.

## Inputs
- **Required:** the merged outline `.md`. Read all of it first.
- **Optional:** error-type tallies (in a Lacuna vault, the Dashboard's "How you lose points"), a differentiator sheet.
- With no outline, say so and ask. Don't build a core layer from general knowledge alone.

## Workflow
1. Read the outline end to end; note its sections and legend.
2. **Build the base-rate list first, without looking at the outline:** what this exam tests heavily in this system.
3. **Intersect:** for each base-rate topic, take the outline's decision logic and traps, compressed to a line where you can.
4. **Find the silences:** base-rate topics the outline doesn't cover. Add them, marked ⭐. Never present them as if they came from the outline.
5. **Cut hard** (rules below).
6. **Write Section 0, the reflexes, last**, once you can see the pattern of traps across the whole outline.
7. Write the honest framing (below).
8. Save as `<System> Core Pass Layer.md` next to the outline, and tell them what you added and why.

## Keep a line only if
- (a) it's tested on nearly every form of the exam, or
- (b) it's a **discrimination** whose failure costs several questions (one framework, four questions).

**Cut:** mechanism that doesn't change a decision; rare entities, however memorable; second-order detail when the first-order decision is already there; adjacent-system appendices; drug tables beyond the drugs that are themselves answers; long risk-factor lists (keep the single most-tested one); anything that's only there because of one idiosyncratic miss.

**Target length:** about 10-20% of the outline. Longer means the cuts weren't real. A core layer that can't be read in one sitting has failed.

## Output
```markdown
# <System> — Core Pass Layer

> **What this is:** the load-bearing decision spine. Every line is tested on nearly every
> form, or is a discrimination that costs several questions if missed.
> **What this is NOT:** a replacement for `<outline file>`. This is the skeleton; the outline is the muscle.
> **How it was chosen:** by how often the exam tests a topic, not by how often you missed it.
> Lines marked ⭐ are fundamentals your outline doesn't cover (likely because you don't miss them).
> Check that you own them; don't assume.
>
> *Legend: **NBS** = next best step | ⚠️ = the trap answer | ⭐ = added here, unverified*

## 0. The reflexes
[5-8 numbered gates, applied before any content reasoning]

## 1..N. [Topic sections, most-tested first]
[Tables for parallel discriminations; bullets for decision chains]

## Fast discriminations
[Paired one-liners for drilling]

## How to use this
[The three points below]
```

Keep `NBS` and `⚠️`; drop the other provenance markers. Put any guideline change inline: `**Screening:** <exam-safe answer>. (Changed in <year>: <new answer>.)`

## Section 0: the reflexes
Usually the highest-value page, and derived, not copied: read the density of ⚠️ traps across the whole outline. If it's full of traps, the student's misses are gate-order failures (knowing the fact but applying it at the wrong point), and more content won't fix them. Typical gates, adapted to the system:
1. The screening reflex for the population (reproductive-age patient with any complaint → pregnancy test first)
2. Stability: unstable → stabilize first; never work up an unstable patient
3. Can't-miss diagnosis before the comfortable one
4. Confirm before treating
5. Asymptomatic or incidental → observe
6. Stable and chronic → medical before surgical; unstable or suspected cancer → skip the medical trial
7. ⚠️ "Least invasive" is a tiebreaker after the gates clear, not a rule. Exams punish reflexive conservatism.

## Honest framing (required; don't soften it)
1. **Scaffold, not substitute.** If they can't recite a section without hesitating, that's where their time goes. If they can, close this file and go back to the outline: the margin above passing lives in the detail this file deleted.
2. **⭐ items are unverified.** They never produced a miss, which is an inference, not evidence. Cheap to check, expensive to be wrong about.
3. **Section 0 matters most.** If their error types show more traps than gaps, the fix is Section 0, not more content.

Also say plainly: this method is unvalidated. The test is a timed practice exam after a few days on the core layer. If errors stay trap-shaped, the outline's size was never the problem.

## Failure modes to avoid
- **A shorter gap list:** no ⭐ items, or one or two. The base-rate list in step 2 wasn't built independently.
- **Too long:** over 20% of the source.
- **Laundering provenance:** presenting ⭐ additions as if they came from the outline.
- **Softening the framing** because the student seems invested.
