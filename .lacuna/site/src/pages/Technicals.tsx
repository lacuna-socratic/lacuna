import type { ReactNode } from "react";
import { motion } from "framer-motion";
import { Footer, Label, Navbar, PageHeader, Section, Serif, fadeIn, fadeUp, stagger } from "@/components/site";
import { LINKS } from "@/lib/utils";

const A = ({ href, children }: { href: string; children: ReactNode }) => (
  <a href={href} className="text-foreground underline decoration-foreground/30 underline-offset-4 hover:decoration-foreground">
    {children}
  </a>
);
const C = ({ children }: { children: ReactNode }) => <code>{children}</code>;

const LAYERS = [
  { name: "Files", text: "Everything is plain Markdown and CSV in one folder. Obsidian reads it; nothing lives on a server." },
  { name: "Engine", text: <>Five small Python scripts in <C>System/</C>. Python 3.9 or newer, standard library only, no network.</> },
  { name: "AI", text: "Skills and prompts tell the AI how to tutor. It reads and writes the vault through the engine's scripts." },
];

const TREE: [string, ReactNode][] = [
  ["Start Here.md", "First page to open in Obsidian."],
  ["Dashboard.md", "What to do next, built by the engine. Don't edit it by hand."],
  ["Sources/", "Your notes, as Markdown. The tutor teaches only from these."],
  ["Inbox/", <>Drop new files here. <C>ingest.py</C> turns each into a note once.</>],
  ["Library/", "Your originals (PDF, Word). Left alone, and kept out of git."],
  ["Weak Spots/", "One page per system listing your misses, built by the engine."],
  ["Sessions/", <>Tutoring logs, one file per session, written by <C>log.py</C>.</>],
  ["Tutor/", "Your rules, the weekly plan, the coach's log, saved tutor progress, and the plain prompts."],
  ["System/", <>The engine, your settings (<C>config.json</C>), the miss ledger and exam scores.</>],
  [".claude/skills/", "The ten skills. Hidden in Obsidian."],
  ["AGENTS.md", "The rules any AI follows in this folder, including how to run first-time setup."],
  [".obsidian/", "Lacuna's Obsidian settings, so the folder opens ready to use. Hidden in Obsidian."],
  [".lacuna/", "For developers: this website, tests, sample data and the content check. Hidden in Obsidian."],
];

const ENGINE: [string, ReactNode][] = [
  ["lacuna.py", <>Builds the Dashboard, <C>Weak Spots/</C> (with a misses note per subject, grouped by block) and <C>System/brief.md</C> from your misses and session logs. <C>setup</C> runs first-run setup; <C>check</C> only validates.</>],
  ["find.py", <>Searches your notes under every name for a topic (<C>MI</C> also finds <C>myocardial infarction</C>) and prints matches as <C>file:line</C>, or <C>NOT IN YOUR NOTES</C>. Your own outlines come first, then forms and misses, then raw books, but every note is searched. This is how the tutor cites.</>],
  ["synonyms.txt", <>Optional: your own other names for topics, read by <C>find.py</C>. Not included; your AI starts it only if a search misses a note written under another name. Abbreviations your notes spell out, like <C>diabetic ketoacidosis (DKA)</C>, are learned without it.</>],
  ["log.py", "Appends result lines to today's session log and refuses lines it can't read."],
  ["ingest.py", <>Turns files in <C>Inbox/</C> into notes. Markdown, text, CSV, HTML and Word work out of the box; PDFs need <C>pdftotext</C> or <C>pypdf</C> and keep their page numbers.</>],
  ["clean.py", <>Lists the pages of a converted PDF with nothing to study (cover, copyright, blank, index) and its running headers, and leaves them out only after you say OK. The original PDF is never changed.</>],
  ["tidy.py", "Finds duplicates and leftovers and writes a housekeeping report."],
];

const STATUSES = [
  { name: "Open", text: "Missed, not yet answered right cold." },
  { name: "Retesting", text: "One cold correct answer. Next retest in 3 days." },
  { name: "Holding", text: "Two in a row on different days. Next retest in 10 days, then every 30." },
  { name: "Fixed", text: "Two cold correct answers on different days, then right on a later practice exam." },
  { name: "Didn't transfer", text: "Passed in tutoring, missed again on a practice exam. Ranked highest." },
];

const SKILLS: { group: string; items: [string, string, string][] }[] = [
  {
    group: "Every day",
    items: [
      ["lacuna-setup", "set me up", "The whole first run, in chat: checks your folder, asks about your exam and sources, builds your Dashboard, and walks you through Obsidian and your AI project. Also changes settings later."],
      ["lacuna-tutor", "teach me", "Starts or resumes a session on your weakest topics and saves every answer."],
      ["socratic-tutor", "runs inside the tutor", "The question loop: diagnostic, skill map, one question at a time, strict grading."],
      ["lacuna-sync", "sync", "Turns new files in Inbox/ into notes, logs practice exam misses and scores, and rebuilds the Dashboard."],
      ["lacuna-coach", "weekly review", "Looks at real results, changes at most one thing, and tells you what to do next week."],
      ["lacuna-tidy", "tidy", "Cleans up housekeeping: duplicate note names and leftover download names."],
    ],
  },
  {
    group: "Building your notes",
    items: [
      ["hy-source-outline", "outline this chapter", "Turns a review source you own into a decision-first outline: finding, next step, trap."],
      ["incorrects-merger", "merge my incorrects", "Folds your missed questions into that outline, each tagged by why you missed it."],
      ["practice-exam-converter", "convert my practice exam", "Turns a practice exam's incorrects into a review note, in your own words, by system."],
      ["core-pass-layer", "give me the core", "Condenses an outline to the short list of decisions the exam tests most."],
    ],
  },
];

const SESSION_LINES = `- CORRECT | siadh-workup | cold, right reason | sure
- GUESSED | hcm-preload | between two
- HINT | ectopic-unstable | needed a prompt
- WRONG | hcm-preload | gave a nitrate | sure
- NEW | subject | system | new-code | picked → answer | rule | error type
- GAP | topic the notes didn't cover`;

const CHECK = `touch .lacuna/dev-mode
git config core.hooksPath .githooks
python3 .lacuna/scripts/content_check.py --all
python3 -m unittest discover -s .lacuna/tests`;

function Code({ children }: { children: string }) {
  return (
    <pre className="liquid-glass overflow-x-auto rounded-2xl p-6 font-mono text-sm leading-relaxed text-hero-subtitle">
      {children}
    </pre>
  );
}

function Rows({ rows }: { rows: [string, ReactNode][] }) {
  return (
    <dl className="border-b border-border/30">
      {rows.map(([k, v], i) => (
        <motion.div key={k} {...fadeUp(stagger(i))} className="grid gap-1 border-t border-border/30 py-5 sm:grid-cols-[14rem_minmax(0,1fr)] sm:gap-8">
          <dt className="font-mono text-sm text-foreground">{k}</dt>
          <dd className="text-sm leading-relaxed text-muted-foreground">{v}</dd>
        </motion.div>
      ))}
    </dl>
  );
}

function Heading({ label, children }: { label: string; children: ReactNode }) {
  return (
    <>
      <motion.div {...fadeIn(0)}><Label>{label}</Label></motion.div>
      <motion.h2 {...fadeUp(0)} className="mb-12 max-w-4xl text-4xl font-medium tracking-[-1.5px] md:text-6xl">
        {children}
      </motion.h2>
    </>
  );
}

export default function Technicals() {
  return (
    <div className="min-h-screen bg-background">
      <Navbar current="technicals" />
      <main>
        <PageHeader label="Technicals" title={<>Under the <Serif>hood</Serif></>}>
          You don't need this page to use Lacuna. It's for the curious, and for anyone who wants to check the work or
          help build it.
        </PageHeader>

        <section className="px-6 sm:px-8 pb-24 md:px-28 md:pb-32">
          <div className="mx-auto grid max-w-6xl gap-8 md:grid-cols-3">
            {LAYERS.map((l, i) => (
              <motion.div key={l.name} {...fadeUp(stagger(i))} className="liquid-glass rounded-2xl p-8">
                <span className="mb-6 block font-serif text-4xl italic">{l.name}</span>
                <p className="text-sm leading-relaxed text-muted-foreground">{l.text}</p>
              </motion.div>
            ))}
          </div>
        </section>

        <Section id="vault">
          <Heading label="The vault folder">One folder. <Serif>Everything</Serif> in it.</Heading>
          <motion.p {...fadeUp(0)} className="mb-12 max-w-3xl text-base leading-relaxed text-muted-foreground">
            The repo's top level is the vault. When you download Lacuna into a folder, that folder becomes your vault, and
            setup happens in your AI chat, not a terminal. Everything you add (notes, misses, scores, settings, logs) is
            kept out of git, so updating Lacuna never touches it.
          </motion.p>
          <Rows rows={TREE} />
          <p className="mt-8 text-sm text-muted-foreground">
            Nothing stores a full path, so you can move or rename the folder; a test fails if anything ever does. Reopen it
            in Obsidian and your AI afterwards. When Claude opens the folder, a small hook runs <C>python3 System/lacuna.py hello</C>{" "}
            to print a one-line status. It's local code only and never touches the network.
          </p>
        </Section>

        <Section id="engine">
          <Heading label="The engine">Five scripts. <Serif>No network.</Serif></Heading>
          <Rows rows={ENGINE} />
        </Section>

        <Section id="formats">
          <Heading label="Data formats">Rows are added, <Serif>never deleted.</Serif></Heading>
          <div className="grid gap-12 md:grid-cols-2">
            <motion.div {...fadeUp(0)}>
              <p className="mb-4 text-sm leading-relaxed text-muted-foreground">
                Misses live in <C>System/misses.csv</C>, one row per missed question.
              </p>
              <Code>id,date,subject,source,q,system,concept,picked_to_answer,rule,error,error_by,weight</Code>
              <p className="mb-4 mt-10 text-sm leading-relaxed text-muted-foreground">
                Exam scores live in <C>System/exams.csv</C>: <C>date,subject,exam,kind,score,conditions</C>. Settings are
                in <C>System/config.json</C>: your exams and dates, subjects, systems with their share of the exam, the
                sources you own, your AI, and whether to ask "sure or unsure?".
              </p>
              <p className="text-sm leading-relaxed text-muted-foreground">
                Error types: knowledge (didn't know it), misread, wrong-branch (right facts, wrong next step), guideline
                (missed a cutoff), and ai-override (switched after asking an AI).
              </p>
            </motion.div>
            <motion.div {...fadeUp(0)}>
              <p className="mb-4 text-sm leading-relaxed text-muted-foreground">
                Session results are one line per graded answer in <C>Sessions/</C>. The last field, <C>sure</C> or{" "}
                <C>unsure</C>, is optional.
              </p>
              <Code>{SESSION_LINES}</Code>
            </motion.div>
          </div>
        </Section>

        <Section id="ranking" glow="left">
          <Heading label="How the Dashboard ranks topics">Each topic earns a <Serif>status.</Serif></Heading>
          <div className="mb-12 grid gap-8 sm:grid-cols-2 md:grid-cols-5">
            {STATUSES.map((s, i) => (
              <motion.div key={s.name} {...fadeUp(stagger(i))} className="border-t border-border/30 pt-5">
                <h3 className="mb-2 font-serif text-2xl italic">{s.name}</h3>
                <p className="text-sm leading-relaxed text-muted-foreground">{s.text}</p>
              </motion.div>
            ))}
          </div>
          <motion.p {...fadeUp(0)} className="max-w-4xl text-base leading-relaxed text-hero-subtitle">
            A topic's score is the square root of its evidence (recent misses count more, halving every 180 days), times
            a status factor (Didn't transfer 1.5, Open 1, Retesting 0.6, Holding 0.3, Fixed 0.05), times 1.25 if you
            missed it on more than one source, times the system's share of the exam relative to the average system. A
            guess, a hint or a wrong answer resets the streak, and only one correct answer a day counts.
          </motion.p>
        </Section>

        <Section id="skills" glow="right">
          <Heading label="Skills and prompts">Ten skills come with <Serif>the vault.</Serif></Heading>
          <motion.p {...fadeUp(0)} className="mb-16 max-w-3xl text-base leading-relaxed text-muted-foreground">
            A skill is a set of instructions your AI follows for one job. Each is a folder with a <C>SKILL.md</C> file: a
            description that tells Claude when to use it, then the steps. They live in the vault's{" "}
            <C>.claude/skills/</C>, where Claude finds them by itself. The same method is in <C>Tutor/Skills/</C> as plain text for ChatGPT, Gemini or any other
            AI. The tutoring loop is adapted from Jane Street's open-source <A href={LINKS.janeStreet}>Socratic tutor skill</A> (MIT).
          </motion.p>
          <div className="grid gap-16 md:grid-cols-2">
            {SKILLS.map((g) => (
              <div key={g.group}>
                <h3 className="mb-6 text-xs uppercase tracking-[3px] text-muted-foreground">{g.group}</h3>
                <ul className="border-b border-border/30">
                  {g.items.map(([name, say, text], i) => (
                    <motion.li key={name} {...fadeUp(stagger(i))} className="border-t border-border/30 py-5">
                      <div className="mb-1 flex flex-wrap items-baseline justify-between gap-x-4">
                        <span className="font-mono text-sm text-foreground">{name}</span>
                        <span className="font-serif text-lg italic text-muted-foreground">
                          {say === "runs inside the tutor" ? say : `"${say}"`}
                        </span>
                      </div>
                      <p className="text-sm leading-relaxed text-muted-foreground">{text}</p>
                    </motion.li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </Section>

        <Section id="checks">
          <div className="grid gap-16 md:grid-cols-2">
            <div>
              <Heading label="The content check">Nothing copied. <Serif>No patients.</Serif></Heading>
              <motion.p {...fadeUp(0)} className="mb-8 text-sm leading-relaxed text-muted-foreground">
                <C>.lacuna/scripts/content_check.py</C> runs before every commit and in CI. It blocks text copied from question
                banks and review books (export markers, copyright lines, product names outside the README and site),
                patient identifiers (record numbers, dates of birth, phone numbers, initials), and file types that are
                usually copyrighted (PDF, Word, slide decks, flashcard decks).
              </motion.p>
              <Code>{CHECK}</Code>
              <p className="mt-4 text-sm text-muted-foreground">CI runs the check and the tests on Python 3.9 and on the newest Python.</p>
            </div>
            <div>
              <Heading label="Contribute">Help <Serif>build it.</Serif></Heading>
              <motion.p {...fadeUp(0)} className="text-sm leading-relaxed text-muted-foreground">
                Fixes to the engine, setup, skills and docs are welcome. Engine changes need a test and must stay Python
                3.9-compatible with no dependencies; setup is the <C>lacuna-setup</C> skill, so keep its steps working on Mac and Windows. Read{" "}
                <A href={LINKS.contributing}>CONTRIBUTING.md</A> first, and never submit study material you don't have
                the rights to, or anything about a patient.
              </motion.p>
              <motion.p {...fadeUp(0)} className="mt-6 text-sm leading-relaxed text-muted-foreground">
                Code and skills are <A href={LINKS.license}>MIT</A>. Templates and docs are{" "}
                <A href={LINKS.licenseContent}>CC BY 4.0</A>. The full method is in <A href={LINKS.method}>METHOD.md</A>.
              </motion.p>
            </div>
          </div>
        </Section>

        <Section id="legal">
          <div className="grid gap-16 md:grid-cols-2">
            <div>
              <Heading label="Privacy">Your notes <Serif>stay yours.</Serif></Heading>
              <motion.p {...fadeUp(0)} className="text-sm leading-relaxed text-muted-foreground">
                Lacuna has no accounts, no server and no tracking inside the vault. Its scripts never send anything over
                the network. The only download is Lacuna itself, from GitHub, when you set it up.
              </motion.p>
              <motion.p {...fadeUp(0)} className="mt-6 text-sm leading-relaxed text-muted-foreground">
                The AI app you connect reads the files you let it read, under that app's own privacy terms. Lacuna
                can't change what it does with them, so check its settings before you add anything sensitive, and
                never add patient information.
              </motion.p>
              <motion.p {...fadeUp(0)} className="mt-6 text-sm leading-relaxed text-muted-foreground">
                This website sets no cookies and has no forms. It is hosted on Cloudflare, which handles visitors' IP
                addresses to serve and protect the site, and it counts page views with Cloudflare Web Analytics,
                which is cookie-free and doesn't track you across sites. GitHub counts downloads of the ZIP.
              </motion.p>
            </div>
            <div>
              <Heading label="Legal">The <Serif>fine print.</Serif></Heading>
              <motion.p {...fadeUp(0)} className="text-sm leading-relaxed text-muted-foreground">
                Lacuna is a study aid, not medical advice, and not a substitute for a question bank, a review book or
                your school's teaching. AI tutors make mistakes: check every number and cutoff against current
                guidelines. Lacuna can't promise any score.
              </motion.p>
              <motion.p {...fadeUp(0)} className="mt-6 text-sm leading-relaxed text-muted-foreground">
                It is provided as is, without warranty of any kind, under the <A href={LINKS.license}>MIT</A> and{" "}
                <A href={LINKS.licenseContent}>CC BY 4.0</A> licenses. Only add material you have the right to use.
              </motion.p>
              <motion.p {...fadeUp(0)} className="mt-6 text-sm leading-relaxed text-muted-foreground">
                Lacuna is independent and not affiliated with or endorsed by any organization named on this site.
                USMLE is a joint program of the FSMB and the NBME. COMLEX-USA is a registered trademark of the NBOME.
                All other names and trademarks belong to their owners and are used only to describe what Lacuna works
                alongside.
              </motion.p>
            </div>
          </div>
        </Section>
      </main>
      <Footer />
    </div>
  );
}
