---
name: practice-exam-converter
description: Converts a student's practice exam (self-assessment) incorrects export, usually a PDF, into a private, retrieval-friendly Markdown review note organized by system, with each miss as cue → what they picked vs the answer → why → a one-line pearl, written in their own words. Use when they upload a practice exam's incorrects and ask to convert, organize or "do this again" for another form.
---

# Practice exam incorrects → review note

Turns one practice exam's misses into a Markdown note the tutor can search, and that the student can review without reopening the PDF. In a Lacuna vault, save it in `Sources/<Subject>/` (`Sources/Mixed/` if it covers several), or the `Practice Forms/` folder there if there is one, and then run `lacuna-sync` so every miss also lands in `System/misses.csv`.

**Copyright:** practice exams belong to the companies that wrote them. The output summarizes each miss **in your own words**: never transcribe a question stem, the answer choices or the explanation. The note stays in the student's private vault; never offer to publish or share it.

## Step 1: inventory the export
Each page usually holds one question: the stem, the choices, the student's pick, the correct answer, an explanation, and a final teaching point. Read every page in order; don't skip ones that look easy. Typical marks: the correct answer is highlighted, the student's pick has a filled circle. If both marks are on one choice, they got it right but it was exported for review: include it, noted "right, flagged". Struck-out choices matter only if they explain the miss (for example, they struck the right answer).

## Step 2: extract, in your own words
| Field | What to write |
|---|---|
| **Cue** | 1-2 sentences: who, the deciding findings, and what's asked. **Bold** the finding that decides it. Paraphrase; don't copy |
| **Picked → answer** | The student's pick and the correct answer, as short phrases (not letters alone) |
| **Why** | 2-4 sentences on why the answer wins and the pick loses |
| **Error type** | knowledge / misread / wrong-branch / guideline / ai-override. Ask the student if you can't tell; mark the ones you inferred |
| **🎯 Pearl** | One board-style line, at most 2 sentences: "X = Y", a trap callout, or a decision rule |

Good pearls: "Fixed split S2 → think ASD." "Ascitic fluid neutrophils ≥ 250 → treat as SBP." "Stable, chronic → medical before surgical."

## Step 3: organize by system
Group by the systems in the student's `System/config.json` if they have one; otherwise: Biostatistics · Cardiovascular · Respiratory · GI · Renal and electrolytes · Endocrine and reproductive · Pregnancy · Blood and immune · Infection · Neuro · MSK and skin · Behavioral and ethics. File a pharmacology question under its organ system.

## Step 4: format
```markdown
# <Exam name> — Incorrects

**Taken:** <date> · <timed? one sitting? anything looked up?> · **Score:** <raw>

## Contents
- [Cardiovascular](#cardiovascular)
- ...

## Cardiovascular

### Q<n>: <short topic>
**Cue:** <paraphrased cue with the **deciding finding** bolded>
**Picked → answer:** <pick> ✗ → <answer> ✓ · **Error:** wrong-branch
**Why:** <2-4 sentences>
> 🎯 **Pearl:** <one line>
```

Use a comparison table whenever two diagnoses or drugs need separating, and write out calculations step by step for biostatistics.

## Step 5: deliver
Save as `<Exam name> Incorrects.md`. Report in a few lines: how many misses, the error-type split, the two systems with the most misses, and any topic that repeats from an earlier exam. In a Lacuna vault, end with: "say 'sync' and I'll log these so the Dashboard counts them."
