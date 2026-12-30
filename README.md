# Lacuna

**Lacuna finds the gaps in what you know, and closes them.**

Lacuna is a free, open-source study system that pairs LLM-driven Socratic tutoring, grounded in the student's own notes, with a local engine that tracks every miss and schedules spaced retests until it's mastered. It also builds a prerequisite ontology from those misses to find the one concept behind several of them.

It comes ready for Step 2 CK, COMLEX Level 2-CE and the clerkship shelves, and setup adapts it to any other exam or subject.

![Lacuna's tutor asks about potassium in DKA, corrects a wrong answer from the student's notes, saves the miss, says when a topic isn't in the notes, and updates the Dashboard](https://lacunamethod.net/demo.gif)

*A demo with made-up notes.*

[**Set it up**](#set-it-up) · [Try a question](#try-a-question) · [Website](https://lacunamethod.net) · [How the method works](.lacuna/docs/METHOD.md)

## Try a question

> A 27-year-old has light vaginal bleeding and mild cramping six weeks after her last period. Her blood pressure is 118/74, her pulse is 78 and her abdomen is soft. A pregnancy test is positive. Transvaginal ultrasound shows nothing in the uterus and nothing beside it. Her β-hCG is 900 mIU/mL.
>
> **What's the next best step?**
>
> **A.** Give methotrexate<br>
> **B.** Repeat the β-hCG in 48 hours<br>
> **C.** Take her for laparoscopy<br>
> **D.** Reassure her and see her in four weeks<br>
> **E.** Perform dilation and curettage

Pick one, and decide whether you're sure or guessing.

<details>
<summary><b>Hint</b></summary>
<br>

At a β-hCG of 900, would you expect to see a normal early pregnancy on ultrasound yet?

</details>

<details>
<summary><b>Answer</b></summary>
<br>

**B. Repeat the β-hCG in 48 hours.** At 900 it's too early to count on seeing a normal pregnancy (the usual cutoff is somewhere from 1,500 to 3,500, depending on the hospital). So this could be a normal early pregnancy, a miscarriage or an ectopic. She's stable, so there's time for a second level to help tell them apart.

**The trap is A.** Methotrexate now could end a normal pregnancy.

Got it wrong? Lacuna would save the miss with the reason, then ask you again, cold, on another day. Guessed right? That earns no credit.

</details>

## Set it up

You need a computer, Claude's desktop app and a paid Claude plan. It takes about ten minutes, with no terminal.

1. **Add Lacuna to Claude.** Open **Customize → Plugins → Add → Add marketplace**, paste `https://github.com/lacuna-socratic/lacuna`, then press **Install** on Lacuna.
2. **Open a new folder.** Make one in Documents, then open it in Claude's **Code** tab.
3. **Say "set up Lacuna here".** Claude asks about your exam and does the rest with you.

That's it. To study, open the same folder and say **"teach me"**. To add notes, drop them in `Inbox/` and say **"sync"**.

**Using ChatGPT or another AI?** Open a new folder in its desktop app and send this:

```
Read https://lacunamethod.net/start.txt and follow it to set up or update Lacuna in this folder.
```

More help: [step-by-step guide](https://lacunamethod.net/install) · [ChatGPT and Gemini](https://lacunamethod.net/install#connect) · [update or remove](https://lacunamethod.net/install#update) · [move an older vault to the plugin](https://lacunamethod.net/install#move) · [download the ZIP](https://github.com/lacuna-socratic/lacuna/releases/latest/download/lacuna.zip)

## What it does

- **Teaches from your notes first.** It cites the file and line. When your notes don't cover something, it tells you, then teaches it from general knowledge, marked as such.
- **Records why you missed it.** You didn't know it, misread it, picked the wrong next step, missed a cutoff, or switched after asking an AI.
- **Picks what's next.** Your Dashboard puts your biggest gaps first, weighted by how much of the exam each system covers.
- **Missing Link: find the one concept behind several of your misses.** When several misses rest on one basic, Lacuna checks that basic and draws a path: the basic, the topics that rest on it, and what to do next.
- **Retests you cold.** A topic counts as fixed only after two cold right answers on different days, then a right answer on a later practice exam. Fixed topics still come back for a check.
- **Doesn't count guesses.** Topics you were sure about and got wrong get their own list, and so do systems you haven't been tested on.

Everything stays in one folder of plain files on your computer. You can read them in [Obsidian](https://obsidian.md), which is free.

## What it isn't

- **Not a question bank or a review book.** It ships no questions, explanations or flashcards. You bring material you own.
- **Not medical advice.** It's a study aid. Check numbers against current guidelines.
- **Not a promise about your score.** It shows you where your gaps are. Closing them is still your work.
- **Not a place for patient information.** Never put real patient details in your vault.

## Disclaimer

Lacuna is an independent project. It is not affiliated with or endorsed by the NBME, the NBOME, the FSMB, the USMLE, AMBOSS, Mehlman Medical, AnKing, First Aid, Jane Street, Anthropic, OpenAI, Google or Obsidian. Their names are used only to say what Lacuna can work alongside. You are responsible for only putting in material you have the right to use, and for keeping your own vault private.

USMLE is a joint program of the FSMB and the NBME. COMLEX-USA is a registered trademark of the NBOME. All other names and trademarks belong to their owners.

Lacuna is provided as is, without warranty of any kind (see the licenses). AI tutors make mistakes: check every number and cutoff against current guidelines.

## Privacy

Lacuna has no server, no accounts and no tracking, and it collects nothing. Your AI app reads the notes you use with it, under that app's own privacy terms. Lacuna's scripts contact only GitHub, to download Lacuna and to check for a new version about once a week. They send nothing from your vault.

Full details: [what Lacuna reads, writes, runs and sends](.github/SECURITY.md) · [privacy, including this project's website](https://lacunamethod.net/technicals#legal)

## Look inside

- [What each file and folder is](https://lacunamethod.net/technicals#vault)
- [What the plugin runs, and when](https://lacunamethod.net/technicals#plugin)
- [How the engine works](.lacuna/docs/ENGINE.md)
- [The website's code](https://github.com/lacuna-socratic/lacuna-site)

## Licenses

- Code and skills: [MIT](LICENSE)
- Templates, samples and docs: [CC BY 4.0](LICENSE-CONTENT)

## Credits

- The `socratic-tutor` skill is adapted from Jane Street's Socratic tutor skill (MIT). See `.claude/skills/socratic-tutor/LICENSE-janestreet`.
- Step 2 CK system weights come from the public USMLE content outline.

## Contributing

Issues and pull requests are welcome. Read [CONTRIBUTING.md](.github/CONTRIBUTING.md) first: the content rules are strict.
