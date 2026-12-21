---
name: hy-source-outline
description: Turns a high-yield review source the student owns (a review book chapter, a PDF of lecture slides, their own condensed notes) into a decision-first outline for one system or clerkship, for Step 2 CK, COMLEX Level 2 or a shelf. Use when they upload a source and ask for an outline, a "master outline", or "do the same for renal / peds / psych".
---

# High-yield source → decision-first outline

Stage 1 of the outline pipeline:
1. **this skill** builds the backbone outline from one source the student owns
2. `incorrects-merger` folds their missed questions into it, by error type
3. `core-pass-layer` condenses it into a short decision spine

The output `.md` is the student's own study note. In a Lacuna vault it goes in `Sources/<Subject>/`, or its `Outlines/` folder if there is one, and stays private: it's derived from a copyrighted source they own. Never offer to publish or share it.

## Step 1: read the whole source
Read every page, not a sample. If a page, table or diagram fails to extract, list which. If the source is only on disk as a PDF, extract its text first (`pdftotext -layout file.pdf -`, or Lacuna's `System/ingest.py`).

## Step 2: keep the decision layer, drop the mechanism layer
Step 2 and COMLEX Level 2 ask "what do you do next", not "how does it work". Walk the source and sort every fact.

**Keep:**
- presentation → diagnosis (the vignette trigger)
- **next best step** in diagnosis: which test first, what next
- **next best step** in management: first-line vs second-line, what to do now
- screening and health maintenance: ages, intervals, thresholds
- indications and contraindications for a drug or procedure
- complications; when to admit, refer, escalate or discharge
- a lab or study result *that drives a decision*
- the classic distractor: the tempting wrong next step

**Drop:** biochemistry pathways, receptor-level mechanisms (keep the clinical use and the key adverse effect), histology, embryology, and pathophysiology with no decision attached.

**Gray zone:** keep a mechanism only if it changes a decision. Ask: "Would a board question hinge on this, or only a basic-science exam?"

**Mechanism one-liners:** if the source says a mechanism still shows up as an answer choice, keep it as one line in a short "Mechanism one-liners" section near the end (about a page at most).

**Source vs current guidelines:** if the source conflicts with a current guideline, write the current answer and tag the line `**[GAP]**` with a short note of what the source said. Never invent a number; if you're unsure what's current, say so on the line.

## Step 3: decision-first sections
Use this order, adapting titles to the system:
1. Can't-miss and emergent presentations: trigger → immediate first move
2. Diagnosis: presentation → next best test (workup order)
3. Management: condition → first-line → next step (with escalation)
4. Screening and health maintenance
5. Complications and disposition
6. High-yield comparisons and distractor traps

Physiology appears only inline, where it carries a decision.

**Behavioral systems (psychiatry, ethics-heavy blocks):** organize by disorder, each with presentation → diagnosis → management → drugs (first-line, side effects, monitoring, toxicity). Add a **criteria and duration table** near the top (every time cutoff that changes the diagnosis) and an **ethics and communication** section with answer-picking rules (for example: acknowledge the patient's feelings before educating).

## Step 4: the atomic unit is a decision block
```markdown
- **[Trigger presentation]** → **NBS:** [next best step]
  - *Why:* [one-line rationale]
  - ⚠️ **TRAP:** [the tempting wrong next step, and why it's wrong]
```

Callouts (sub-bullets under the decision they modify):

| Marker | Use |
|---|---|
| `**NBS:**` | The next best step |
| `🎯 **PEARL:**` | The vignette trigger or answer pattern |
| `⚠️ **TRAP:**` | The tempting wrong next step |
| `📋 **GUIDELINE:**` | A number: age, interval, threshold |
| `**[GAP]**` | Content you added that the source didn't cover, or a correction |

Put a legend near the top:
`> *Legend: **NBS** = next best step | 🎯 Pearl | ⚠️ Trap | 📋 Guideline | **[GAP]** = added or corrected content*`

## Step 5: write it
Save as `<System> Outline.md` (in a Lacuna vault: `Sources/<Subject>/`, or its `Outlines/` folder if there is one). Every entry is a decision block, not a definition. Every screening or management number gets a `📋 GUIDELINE` line so it's findable. Write in your own words; don't paste the source's sentences.

**Optional Word copy:** if they want one and `pandoc` is installed, `pandoc "<System> Outline.md" -o "<System> Outline.docx"`. The `.md` stays the source of truth.

## Check before delivering
- [ ] Every clinical entry is a decision block (trigger → NBS)
- [ ] Mechanism trivia filtered out unless it changes a decision
- [ ] `📋` on every number; `⚠️` names a wrong *next step*, not a random wrong fact
- [ ] `[GAP]` on everything added or corrected
- [ ] Legend near the top
- [ ] Behavioral systems: per-disorder blocks, criteria table, ethics section

Tell them the next stage: "after a block of questions, run `incorrects-merger` with your misses."
