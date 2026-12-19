import { useEffect, useRef } from "react";
import { motion, useScroll, useTransform, type MotionValue } from "framer-motion";
import { ArrowRight, FileText, MessageCircleQuestion, Target } from "lucide-react";
import {
  CopyBox, Footer, Label, LogoMark, LoopVideo, Navbar, Section, Serif, fadeIn, fadeUp, scrollToSection, stagger,
} from "@/components/site";
import { Button } from "@/components/ui/button";
import { LINKS, SETUP_SENTENCE, VIDEOS } from "@/lib/utils";

const PARTS = [
  {
    name: "Your notes",
    icon: FileText,
    text: "Plain Markdown files you own. Drop material in, it becomes searchable, and the tutor teaches only from it.",
  },
  {
    name: "Your misses",
    icon: Target,
    text: "Every wrong answer, tagged with why you missed it. Patterns surface immediately instead of hiding in old blocks.",
  },
  {
    name: "Your tutor",
    icon: MessageCircleQuestion,
    text: (
      <>
        An AI that reads the same folder, whichever one you already use. It teaches with the Socratic method, adapted
        from Jane Street's open-source{" "}
        <a className="text-foreground underline underline-offset-4" href={LINKS.janeStreet}>Socratic tutor</a>: one
        question at a time, aimed at your gaps.
      </>
    ),
  },
];

const FEATURES = [
  { title: "Inbox", text: "Drop your own notes, lecture handouts, or exports from material you own into Inbox/. Lacuna turns each file into a clean Markdown note and files it by subject." },
  { title: "Outline", text: "Turn chapters from a review book you own into decision-first blocks built for clinical stems: the finding, the next best step, and the trap." },
  { title: "Misses", text: "Five specific error reasons, because each one has a different fix. When most misses are reasoning, more reading won't solve it, and Lacuna tells you." },
  { title: "Retest", text: "Missed topics return cold 3, 10 and 30 days out, and only reach Fixed after cold recall on separate days plus a later practice exam." },
  { title: "Honest", text: "A lucky guess earns zero credit. Sure-and-wrong answers get their own list, and systems never tested are listed, biggest share of the exam first." },
  { title: "Skills", text: "Ten skills come with the vault. Claude picks the right one when you say the phrase; other AIs get the same steps as plain prompts." },
];

const SESSION = [
  { title: "Cold retests, no warning", text: "Two or three questions on things you missed before. No hint about what's coming, so it tests recall, not recognition." },
  { title: "A quick check before teaching", text: "A new topic is split into 4 to 10 smaller skills, with 3 to 5 questions before teaching anything, then a skill map rated 0 to 5." },
  { title: "One question at a time", text: "A fresh board-style case with five choices, your own past wrong answer planted among them. Give the letter, one line of reasoning, and whether you're sure." },
  { title: "Wrong? It asks, it doesn't tell", text: "A narrower question shows where your reasoning broke. It explains only after two or three tries, citing your notes, then tests again from another angle." },
  { title: "Levels are earned", text: "A skill moves up only after two separate correct answers, at least one from cold recall with the right reason." },
  { title: "It ends with a plan", text: "When the hour is up, it shows the skill map, names the one habit to change, and saves where you stopped." },
];

const CLIPS = [
  { video: VIDEOS.search, title: "It searches under every name", text: "Ask about DKA and it also searches \"diabetic ketoacidosis\", using the names your own notes spell out." },
  { video: VIDEOS.miss, title: "It teaches from your notes", text: "Every correction cites the file and line it came from, and the miss is saved the moment it's graded." },
  { video: VIDEOS.gap, title: "It says when your notes don't cover it", text: "No answer from memory. The topic is logged as a gap, and clears once you add a note." },
  { video: VIDEOS.dashboard, title: "Your Dashboard rebuilds itself", text: "Your biggest gaps first, weighted by how much of the exam each system covers. Open Obsidian, study the top line." },
];

const PHRASES = ["just tell me", "harder", "easier", "show progress", "save state", "resume"];

const BOUNDARIES = [
  { title: "Not a question bank", text: "Ships no questions, explanations, or flashcards. You bring study material you already own." },
  { title: "Not in the cloud", text: "Plain Markdown and CSV files on your computer. No accounts, no servers, no subscription." },
  { title: "Not medical advice", text: "Built strictly as a study aid. Always verify numbers and cutoffs against current guidelines." },
  { title: "Not a promise about scores", text: "It maps where your gaps are and retests them cold. Closing them is still your work." },
];

function Hero() {
  return (
    <section className="relative flex min-h-screen min-h-[100dvh] items-center justify-center overflow-hidden px-6 pb-24 pt-28 md:pt-32">
      <LoopVideo {...VIDEOS.hero} className="absolute inset-0 h-full w-full object-cover" />
      <div className="pointer-events-none absolute inset-x-0 bottom-0 h-64 bg-gradient-to-t from-background to-transparent" />
      <div className="relative z-10 mx-auto flex w-full min-w-0 max-w-5xl flex-col items-center text-center">
        <motion.h1 {...fadeUp(0)} className="text-[2.75rem] font-medium leading-[1.04] tracking-[-1.5px] min-[400px]:text-5xl min-[400px]:tracking-[-2px] md:text-7xl lg:text-8xl">
          Find the <Serif>gaps</Serif> in what you know. Close&nbsp;them.
        </motion.h1>

        <motion.p {...fadeUp(0.08)} className="mt-6 max-w-xl text-base text-hero-subtitle">
          One folder on your computer. Read your notes in Obsidian, then open it with an AI that quizzes you on your weak
          spots, teaches only from your notes, and organizes according to your gaps.
        </motion.p>

        <motion.div {...fadeUp(0.14)} className="liquid-glass mt-10 flex w-full max-w-lg flex-col items-stretch gap-2 rounded-3xl p-2 sm:flex-row sm:items-center sm:rounded-full">
          <p className="min-w-0 flex-1 px-4 pb-1 pt-2 text-center text-sm text-muted-foreground sm:truncate sm:py-0 sm:text-left">
            Make a folder. Open it in your AI. Say "set me up".
          </p>
          <motion.a
            href="#get"
            whileHover={{ scale: 1.03 }}
            whileTap={{ scale: 0.98 }}
            className="shrink-0 rounded-full bg-foreground px-8 py-3.5 text-center text-sm font-semibold tracking-wide text-background sm:py-3"
          >
            GET LACUNA
          </motion.a>
        </motion.div>

        <motion.a
          {...fadeIn(0.18)}
          href="install.html"
          className="mt-4 inline-flex min-h-11 items-center gap-1.5 px-3 text-sm text-muted-foreground transition-colors hover:text-foreground"
        >
          Install guide <ArrowRight className="h-3.5 w-3.5" />
        </motion.a>
      </div>
    </section>
  );
}

function PartIcon({ Icon }: { Icon: typeof FileText }) {
  return (
    <div className="liquid-glass mx-auto mb-8 grid h-[200px] w-[200px] place-items-center rounded-full">
      <div className="grid h-32 w-32 place-items-center rounded-full border border-foreground/15">
        <div className="grid h-16 w-16 place-items-center rounded-full border border-foreground/30">
          <Icon className="h-7 w-7 text-foreground" strokeWidth={1.4} />
        </div>
      </div>
    </div>
  );
}

function Parts() {
  return (
    <section className="px-6 sm:px-8 pb-6 pt-32 md:px-28 md:pb-9 md:pt-40">
      <div className="mx-auto max-w-6xl text-center">
        <motion.h2 {...fadeUp(0)} className="text-5xl font-medium tracking-[-2px] md:text-7xl lg:text-8xl">
          Three parts. One <Serif>loop.</Serif>
        </motion.h2>
        <motion.p {...fadeUp(0.08)} className="mx-auto mb-24 mt-8 max-w-2xl text-lg text-muted-foreground">
          la·cu·na (noun) · a gap; a missing piece. Your notes, your misses and your tutor live in one folder, so every
          answer you give changes what you study next.
        </motion.p>
        <div className="mb-16 grid gap-12 md:grid-cols-3 md:gap-8">
          {PARTS.map((p, i) => (
            <motion.div key={p.name} {...fadeUp(stagger(i))}>
              <PartIcon Icon={p.icon} />
              <h3 className="mb-2 text-base font-semibold">{p.name}</h3>
              <p className="mx-auto max-w-xs text-sm text-muted-foreground">{p.text}</p>
            </motion.div>
          ))}
        </div>
        <motion.p {...fadeIn(0)} className="text-center text-sm text-muted-foreground">
          Not a question bank. You bring study material you already own.
        </motion.p>
      </div>
    </section>
  );
}

type Word = { w: string; hi?: boolean };

function RevealWord({ word, progress, range }: { word: Word; progress: MotionValue<number>; range: [number, number] }) {
  const opacity = useTransform(progress, range, [0.15, 1]);
  return (
    <motion.span style={{ opacity }} className={word.hi ? "text-foreground" : "text-hero-subtitle"}>
      {word.w}{" "}
    </motion.span>
  );
}

function RevealText({ words, progress, from, to, className }: {
  words: Word[]; progress: MotionValue<number>; from: number; to: number; className: string;
}) {
  const step = (to - from) / words.length;
  return (
    <p className={className}>
      {words.map((word, i) => (
        <RevealWord key={i} word={word} progress={progress} range={[from + i * step, from + (i + 1) * step]} />
      ))}
    </p>
  );
}

const toWords = (s: string, hi: string[] = []): Word[] =>
  s.split(" ").map((w) => ({ w, hi: hi.includes(w.replace(/[.,]/g, "")) }));

const MISSION_1 = toWords(
  "Getting it today doesn't mean it stuck. Every miss comes back cold at 3, 10 and 30 days, and counts as fixed only once you get it right on separate days and on a practice exam.",
  ["isn't", "proof", "it", "stuck"]
);
const MISSION_2 = toWords(
  "Guesses earn no credit. Silence isn't strength. Lacuna tracks confidence alongside accuracy so luck never hides a gap and untouched organ systems never look mastered."
);

function Mission() {
  const ref = useRef<HTMLDivElement>(null);
  const { scrollYProgress } = useScroll({ target: ref, offset: ["start 0.85", "end 0.45"] });
  return (
    <section className="px-6 sm:px-8 pb-24 pt-0 md:px-28 md:pb-32">
      <div className="mx-auto max-w-5xl">
        <motion.div {...fadeUp(0)} className="mx-auto mb-16 aspect-square w-full max-w-[800px]">
          <LoopVideo {...VIDEOS.graph} className="h-full w-full object-cover" />
        </motion.div>
        <motion.p {...fadeIn(0)} className="-mt-10 mb-16 text-center text-xs text-muted-foreground/70">
          A vault growing: notes by subject, gaps linked to Weak Spots. Demo vault with made-up notes.
        </motion.p>
        <div ref={ref}>
          <RevealText
            words={MISSION_1}
            progress={scrollYProgress}
            from={0}
            to={0.6}
            className="text-2xl font-medium leading-snug tracking-[-1px] md:text-4xl lg:text-5xl"
          />
          <RevealText
            words={MISSION_2}
            progress={scrollYProgress}
            from={0.55}
            to={1}
            className="mt-10 text-xl font-medium leading-snug md:text-2xl lg:text-3xl"
          />
        </div>
      </div>
    </section>
  );
}

function HowItWorks() {
  return (
    <section id="how" className="border-t border-border/30">
      <div className="px-6 sm:px-8 pb-12 pt-28 md:px-28 md:pt-36">
        <div className="mx-auto max-w-6xl">
          <motion.div {...fadeIn(0)}><Label>How it works</Label></motion.div>
          <motion.h2 {...fadeUp(0)} className="max-w-4xl text-4xl font-medium tracking-[-1.5px] md:text-6xl">
            Every miss, tagged with <Serif>why.</Serif> Ranked by exam coverage.
          </motion.h2>
        </div>
      </div>
      <div className="px-6 sm:px-8 pb-8 md:px-28">
        <div className="mx-auto flex max-w-6xl flex-col gap-16 md:gap-24">
          {CLIPS.map((c, i) => (
            <motion.figure
              key={c.title}
              {...fadeUp(0)}
              className={`grid items-center gap-6 md:gap-14 ${i % 2 ? "md:grid-cols-[minmax(0,4fr)_minmax(0,7fr)]" : "md:grid-cols-[minmax(0,7fr)_minmax(0,4fr)]"}`}
            >
              <div className={`overflow-hidden rounded-2xl border border-border/40 bg-card ${i % 2 ? "md:order-2" : ""}`}>
                <LoopVideo {...c.video} className="block aspect-[720/852] w-full object-cover md:aspect-[1080/658]" />
              </div>
              <figcaption className={i % 2 ? "md:order-1" : ""}>
                <span className="mb-3 block font-serif text-2xl italic text-muted-foreground">{i + 1}</span>
                <h3 className="mb-3 text-2xl font-medium tracking-[-0.5px] md:text-3xl">{c.title}</h3>
                <p className="text-base leading-relaxed text-muted-foreground">{c.text}</p>
              </figcaption>
            </motion.figure>
          ))}
        </div>
        <motion.p {...fadeIn(0)} className="mx-auto mt-16 max-w-6xl text-xs text-muted-foreground/70">
          Real output from Lacuna's scripts, run on a demo vault with made-up notes.
        </motion.p>
      </div>
      <div className="px-6 sm:px-8 pb-24 pt-16 md:px-28 md:pb-32">
        <div className="mx-auto grid max-w-6xl gap-x-8 gap-y-12 sm:grid-cols-2 md:grid-cols-3">
          {FEATURES.map((f, i) => (
            <motion.div key={f.title} {...fadeUp(stagger(i % 3))}>
              <h3 className="mb-2 text-base font-semibold">{f.title}</h3>
              <p className="text-sm leading-relaxed text-muted-foreground">{f.text}</p>
            </motion.div>
          ))}
        </div>
      </div>
    </section>
  );
}

function Session() {
  return (
    <Section id="session" glow="left">
      <div className="grid gap-12 md:grid-cols-[minmax(0,5fr)_minmax(0,7fr)] md:gap-16">
        <div>
          <motion.div {...fadeIn(0)}><Label>Inside a tutoring session</Label></motion.div>
          <motion.h2 {...fadeUp(0)} className="text-4xl font-medium tracking-[-1.5px] md:text-6xl">
            Questions first. Answers <Serif>earned.</Serif>
          </motion.h2>
          <motion.p {...fadeUp(0.08)} className="mt-8 text-lg text-muted-foreground">
            A session is a conversation with your AI, in your vault, for about an hour. It's built on the Socratic
            method: the tutor teaches mostly by asking, so you do the reasoning. You start one by saying{" "}
            <span className="text-foreground">"teach me"</span>.
          </motion.p>
          <motion.div {...fadeUp(0.14)} className="mt-10">
            <p className="mb-4 text-sm text-muted-foreground">Say any of these at any time:</p>
            <div className="flex flex-wrap gap-2">
              {PHRASES.map((p) => (
                <span key={p} className="liquid-glass rounded-full px-4 py-2 text-sm text-hero-subtitle">"{p}"</span>
              ))}
            </div>
          </motion.div>
        </div>
        <ol className="grid gap-x-8 gap-y-10 sm:grid-cols-2">
          {SESSION.map((s, i) => (
            <motion.li key={s.title} {...fadeUp(stagger(i % 2))} className="border-t border-border/30 pt-5">
              <span className="mb-3 block font-serif text-2xl italic text-muted-foreground">{i + 1}</span>
              <h3 className="mb-2 text-base font-semibold">{s.title}</h3>
              <p className="text-sm leading-relaxed text-muted-foreground">{s.text}</p>
            </motion.li>
          ))}
        </ol>
      </div>
      <motion.p {...fadeIn(0)} className="mt-14 max-w-3xl text-xs leading-relaxed text-muted-foreground/80">
        The question loop is adapted from Jane Street's open-source{" "}
        <a className="underline underline-offset-4 hover:text-foreground" href={LINKS.janeStreet}>Socratic tutor skill</a>{" "}
        (MIT license). Lacuna adds board-style questions, teaching from your own notes, and saving every answer. Lacuna
        isn't affiliated with Jane Street.
      </motion.p>
    </Section>
  );
}

function Boundaries() {
  return (
    <Section id="boundaries" glow="right">
      <motion.div {...fadeIn(0)}><Label>Boundaries</Label></motion.div>
      <motion.h2 {...fadeUp(0)} className="mb-16 text-4xl font-medium tracking-[-1.5px] md:text-6xl">
        What it <Serif>isn't.</Serif>
      </motion.h2>
      <div className="grid gap-8 sm:grid-cols-2 md:grid-cols-4">
        {BOUNDARIES.map((b, i) => (
          <motion.div key={b.title} {...fadeUp(stagger(i))} className="liquid-glass rounded-2xl p-6">
            <h3 className="mb-2 text-base font-semibold">{b.title}</h3>
            <p className="text-sm leading-relaxed text-muted-foreground">{b.text}</p>
          </motion.div>
        ))}
      </div>
    </Section>
  );
}

function GetLacuna() {
  return (
    <section id="get" className="relative overflow-hidden border-t border-border/30 px-6 sm:px-8 py-32 md:px-28 md:py-44">
      <LoopVideo {...VIDEOS.graphWide} className="absolute inset-0 z-0 h-full w-full object-cover" />
      <div className="absolute inset-0 z-[1] bg-background/80" />
      <div className="relative z-10 mx-auto flex max-w-2xl flex-col items-center text-center">
        <motion.div {...fadeIn(0)} className="mb-8"><LogoMark size="lg" /></motion.div>
        <motion.h2 {...fadeUp(0)} className="font-serif text-5xl italic md:text-7xl">Get Lacuna</motion.h2>
        <motion.p {...fadeUp(0.08)} className="mt-6 text-lg text-muted-foreground">
          Free to keep forever. Mac and Windows, no terminal. Make a folder for your vault, open it in your AI (Claude
          recommended), and paste this. Your AI downloads Lacuna into the folder and sets it up with you, Obsidian
          included.
        </motion.p>
        <motion.div {...fadeUp(0.14)} className="mt-10 w-full max-w-lg">
          <CopyBox text={SETUP_SENTENCE} />
        </motion.div>
        <motion.div {...fadeUp(0.18)} className="mt-6 flex flex-wrap justify-center gap-3">
          <Button asChild><a href={LINKS.zip}>Download ZIP</a></Button>
          <Button asChild variant="glass"><a href="install.html">Install guide</a></Button>
        </motion.div>
        <motion.p {...fadeUp(0.21)} className="mt-8 max-w-md text-sm text-muted-foreground">
          Always study in the AI chat attached to that folder: it's the only place your answers get saved.
        </motion.p>
      </div>
    </section>
  );
}

export default function Home() {
  /* Arriving from another page as index.html#how: scroll once the page has rendered. */
  useEffect(() => {
    const go = () => {
      const id = location.hash.slice(1);
      if (id) requestAnimationFrame(() => scrollToSection(id));
    };
    const t = setTimeout(go, 60);
    window.addEventListener("hashchange", go);
    return () => {
      clearTimeout(t);
      window.removeEventListener("hashchange", go);
    };
  }, []);
  return (
    <div className="min-h-screen bg-background">
      <Navbar current="home" />
      <main>
        <Hero />
        <Parts />
        <Mission />
        <HowItWorks />
        <Session />
        <Boundaries />
        <GetLacuna />
      </main>
      <Footer />
    </div>
  );
}
