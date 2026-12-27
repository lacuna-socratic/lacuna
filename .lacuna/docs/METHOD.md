# The Lacuna method

A *lacuna* is a gap. This method finds the gaps in what you know and closes them, judged by timed, unassisted practice exams and never by how a study session felt.

This file is the one place the method is written down. The vault, the skills and the plain prompts all follow it.

## The three parts

1. **Your notes** (`Sources/<Subject>/`; books and decks in their own folder inside it, and a subject with many notes sorted by kind). Markdown you made or own. The tutor teaches only from them and cites the file and line. When something isn't there, it says so.
2. **Your misses** (`System/misses.csv`). Every wrong answer, one row each, tagged with *why* you missed it.
3. **Your tutor.** Asks one question at a time, puts your old trap in the answer choices, and saves every graded answer to `Sessions/`: the question in short, what you said, the grade, why, and the note it came from.

A small Python engine (`System/lacuna.py`) reads the misses and the session logs and rebuilds the **Dashboard**: what to study next, what's due for a cold retest, where you're overconfident, and which systems have no evidence yet.

## The loop

```
practice exam (timed, alone)  ->  misses.csv  ->  Dashboard picks the biggest gap
        ^                                              |
        |                                              v
  later exam confirms it   <-  cold retests on spaced days  <-  tutor drills the decision
```

## Why you missed it: five error types

| Type | What happened | What fixes it |
|---|---|---|
| `knowledge` | You didn't know the fact | Learn it from your notes, then retest cold |
| `misread` | You misread the stem or took the bait | Slow reading habits: underline the ask, name the age and setting |
| `wrong-branch` | Right idea, wrong next step | Drill the decision point: "what comes before that?" |
| `guideline` | You missed a number, cutoff or interval | One-line rule cards, retested cold |
| `ai-override` | You were right, asked an AI, and switched | Commit to an answer and a reason before you ask anything |

When most misses are `wrong-branch` or `misread`, more content won't help. The Dashboard says so.

## How a topic moves

Each topic you've missed, guessed or needed help on (a short code like `siadh-workup`) has a status:

| Status | Means |
|---|---|
| **Open** | Missed, no cold right answer since |
| **Retesting** | One cold right answer |
| **Holding** | Two or more cold right answers, on different days |
| **Fixed** | Holding, then right again on a practice exam on a later day |
| **Didn't transfer** | You got it right, then missed it on a practice exam. Two cold right answers on different days clear it |

- A topic you've only ever got right is listed under **Right so far**. It has no status until you miss it, guess it or need a hint, and only a practice exam shows it holds.
- *Cold* means the tutor asked it without teaching it first in that session, or you got it right on a practice exam with nothing looked up.
- A right answer later on the same day as a miss, a wrong answer, a hint or a guess isn't cold, so it earns no credit. The retest comes back the next day.
- Only one cold right answer counts per day, in tutoring or on an exam, however many questions you got: spacing, not cramming.
- Right and wrong on the same practice exam counts as a miss. Only a later exam can show the topic is fixed.
- A wrong answer, a hint, or a guess resets the count.
- **Only your first answer to a question is scored.** Later answers on the same point (a narrower question after a miss, "what would flip it?", a re-ask right after you were taught) are kept as follow-ups. They earn nothing and cost nothing.
- A study day ends at 4 in the morning, so studying past midnight counts as one day.
- **A wrong grade can be corrected.** The first line stays in the log, with the correction under it, and the topic is scored on the corrected grade.
- Retests come back 0, 3, 10 and 30 days after each cold right answer.
- **A Fixed topic comes back too:** after 60 days, then 120, then every 180. At most one is asked a day, the longest overdue first. Right when it's due moves it to the next wait. Right before then only starts the same wait again. Anything else opens it.

## Missing Link: the one concept behind several misses

Several misses can come from one basic, like how the AV node slows conduction under missed questions on heart block, AVNRT and digoxin.

1. **Look.** When a system has three or more open topics not on a path yet, the tutor reads their rules side by side and asks what one fact would have got them all right. It looks at one system a day, and at the same one at most once a week. Finding nothing is a fine answer.
2. **Check it cold.** The basic is asked once, with no hint of what rests on it. One new basic a day. Right means it isn't the gap, and it's dropped.
3. **Show the path.** Missed means it's your missing link: a gap like any other, listed just above the most important topic that rests on it. The Dashboard draws the basic, the topics on it, where each stands, and what's next. Next is the basic while it's open, then the most important open topic on it.

- The topics on a basic rest on the basic, not on each other, so a path branches. A basic can itself rest on another.
- **A link changes the order only.** It never changes a score, a status or a date, and a right answer on a basic earns nothing for the topics on it.
- Only open topics are linked. A basic you already get right cold isn't suggested, and one you say no to isn't suggested again.
- The tutor finds the links, so they can be wrong. Whether working this way raises scores hasn't been tested.

## One name for each topic

One weakness logged under two names would look like two small ones. So each new topic is compared with the eight most like it, by code and rule, and by the other names your tutor gives it, and your AI decides whether it's the same. If it is, both histories count as one. The choice is kept in `Sessions/_topics.md`: your logs are never rewritten, and a join can be undone. Topics you already had are joined only if you say so.

## How priority is set

Each topic gets a score:

```
score = sqrt(evidence) x status multiplier x system weight / average system weight
```

- **Evidence** is the misses on that topic, each fading by half every 180 days, plus a little extra for wrong answers (0.7) and hints or guesses (0.3) in tutoring. Follow-ups add nothing.
- A miss on a real exam weighs 1.5, on a timed practice exam 1.0, on one that was untimed or looked up 0.6, and a topic's first miss in tutoring 0.7.
- **Square root**, so the sixth miss on a topic adds less than the first.
- **Status multiplier:** Didn't transfer 1.5, Open 1.0, Retesting 0.6, Holding 0.3, Fixed 0.05.
- **System weight** is the middle of the published exam range for that system. For Step 2 CK these come from the USMLE content outline. Setup lets you change them.
- Missing the same topic from two different sources adds 25%.

## Guesses and confidence

Every answer can carry `sure` or `unsure`, and a right answer can be logged as `GUESSED`.

- **A guess earns no credit.** `GUESSED` resets the cold count like a hint does.
- **Overconfident:** topics where you said *sure* and were wrong. These feel known, so they're the easiest to skip. The Dashboard lists them.
- **How sure you were:** how often *sure* and *unsure* answers were right. If *unsure* is right as often as *sure*, trust yourself more on test day; if *sure* is often wrong, slow down.

## Grounded in your notes

- The tutor searches your notes with `System/find.py` and cites `file:line` for every explanation.
- It searches every name for a topic at once: "DKA" also finds "diabetic ketoacidosis", and back. The other names come from abbreviations your notes spell out themselves, like "diabetic ketoacidosis (DKA)", and from your own synonym list (`System/synonyms.txt`), which the tutor starts only if a search misses a note written under another name. Plurals, apostrophes and hyphens match too, and the names it added are printed on an "Also searched:" line.
- Abbreviations that are everyday words ("ALL") only count in capitals, and ones with two meanings ("MS") search both but are never added to a search for either full name, so a search can't drift to the wrong topic.
- **Your own notes first.** Search shows your own outlines and notes first, then practice forms, misses and pattern guides, then raw books and premade decks. Which folder is which is set under `layers` in `System/config.json`, filled in at setup; a folder on no list sits in the middle. The order only breaks ties between passages that match equally well, so a better match is never pushed below a worse one, every note is still searched, and a fact that is only in a book still turns up. When the shown passages leave out a layer, an "Also matches:" line names its best match.
- If no name is in the notes, it says "that's not in your notes", teaches from standard knowledge marked as such, and logs `GAP | topic | other names`.
- The Dashboard's **Notes gaps** lists those topics. Add a note to `Sources/` that covers one, and it clears by itself.
- **Tidy PDFs, with your OK.** A converted PDF keeps a mark at each page so answers can cite the page, and bullets the PDF split across lines are joined back. Lacuna then lists the pages with nothing to study (cover, copyright, social-media, blank and index pages) and running headers, and leaves them out only after you say OK. Every check errs toward keeping a page: a short page with a table, a number or a real sentence stays. The original PDF is never changed.
- **Every miss by block.** Each subject gets a generated misses note in `Weak Spots/`, every miss grouped by practice exam, quiz or tutoring day, each linked to its Weak Spots section. It rebuilds every time a block is logged, so don't write in it.

## Untested isn't strong

A system with no misses might be strong, or might never have been tested. The **Untested** section lists systems with fewer than three data points, biggest share of the exam first, so silence isn't mistaken for strength.

## Practice exams

- Take them timed, in one sitting, with nothing looked up. Write how you took it in `exams.csv` under `conditions`.
- A score taken any other way teaches the system the wrong thing.
- Never ask an AI for help during a practice exam, graded quiz or real exam.

## What goes in, and what doesn't

- Only material you own: your notes, your own exports, review books you bought. Keep them in your private vault, never in a public repo.
- Nothing about real patients.
- The tutor never invents a score, date, cutoff or guideline number. Unknown is "unknown".
- This is a study aid, not medical advice.
