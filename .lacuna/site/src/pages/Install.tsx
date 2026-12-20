import { type ReactNode } from "react";
import { motion } from "framer-motion";
import { CopyBox, CopyLine, Footer, Label, Navbar, PageHeader, Section, Serif, fadeIn, fadeUp, stagger } from "@/components/site";
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from "@/components/ui/accordion";
import { LINKS, PLUGIN, SETUP_SENTENCE, UPDATE_SENTENCE } from "@/lib/utils";

const A = ({ href, children }: { href: string; children: ReactNode }) => (
  <a href={href} className="text-foreground underline decoration-foreground/30 underline-offset-4 hover:decoration-foreground">
    {children}
  </a>
);
const C = ({ children }: { children: ReactNode }) => <code>{children}</code>;

const NEEDS = [
  { name: "An AI", text: <>One that can open a folder: Claude's desktop app (recommended), the ChatGPT desktop app, or Gemini for Mac.</> },
  { name: "Obsidian", text: <>A free app to read your notes and Dashboard. Setup tells you when and how to <A href={LINKS.obsidian}>get it</A>.</> },
  { name: "Python 3.9+", text: <>Runs the Dashboard. Your AI checks for it and tells you what to click if it's missing.</> },
];

type Step = { title?: string; body: ReactNode; cmd?: string; paste?: boolean; note?: ReactNode };


const SETUP: Step[] = [
  {
    title: "Make a folder for your vault.",
    body: <>Put it in Documents, or in iCloud Drive or OneDrive so it's backed up. Not in Downloads or on the Desktop. Name it anything, like <C>Step 2 Vault</C>.</>,
    note: <>Mac: in Finder, open Documents, then File → New Folder. Windows: in File Explorer, open Documents, then New → Folder.</>,
  },
  {
    title: "Open that folder in your AI.",
    body: <>In Claude's desktop app, go to the Code tab and choose the folder. Other apps: see <A href="#connect">Connect your AI</A>.</>,
  },
  {
    title: "Paste this into the chat:",
    body: null,
    paste: true,
    note: <>Rather download it yourself? <A href={LINKS.zip}>Download the ZIP</A>, unzip it, and drag the <C>lacuna</C> folder into your vault folder. Then just say <span className="text-foreground">"set me up"</span>: your AI moves everything into place.</>,
  },
  {
    title: "Answer its questions.",
    body: <>It checks the folder is somewhere safe, checks Python, asks about your exam, its date and the sources you own, then builds your Dashboard.</>,
  },
  {
    title: "Open the folder in Obsidian when it asks.",
    body: <>Choose Open folder as vault and pick the same folder. Lacuna's Obsidian settings are already inside it.</>,
  },
];

const PLUGIN_STEPS: Step[] = [
  {
    title: "Add Lacuna's plugin source.",
    body: <>In Claude's Code tab (or Claude Code), type this in any chat:</>,
    cmd: PLUGIN.add,
  },
  {
    title: "Install it.",
    body: <>Pick the default when it asks where to install.</>,
    cmd: PLUGIN.install,
  },
  {
    title: "Open your vault folder and set it up.",
    body: <>Make a folder as in step 1 above, open it in the Code tab, and type:</>,
    cmd: PLUGIN.setup,
    note: <>The same questions as above. Your folder then holds only your notes, misses, Weak Spots, Dashboard and settings; the tutor, scripts and rules stay in the plugin.</>,
  },
];

const AIS: { name: string; tag?: string; lede: string; steps: ReactNode[] }[] = [
  {
    name: "Claude",
    tag: "Recommended",
    lede: "Claude desktop app, Mac or Windows. Needs a paid Claude plan.",
    steps: [
      <>Open the Code tab and choose your vault folder. Lacuna's instructions and skills load by themselves.</>,
      <>Paste the sentence above, or say "set me up" if Lacuna is already in the folder.</>,
      <>Every day, open the Code tab, pick the same folder from the recent list, and say "teach me".</>,
      <>Prefer the Cowork tab? Start a new project from your vault folder and do everything inside that project. The app has to stay open while Claude works.</>,
    ],
  },
  {
    name: "ChatGPT",
    lede: "ChatGPT desktop app. Folders can't be connected on the website or the phone app.",
    steps: [
      <>Download Lacuna yourself with the <A href={LINKS.zip}>ZIP</A>, into your vault folder.</>,
      <>Create a project, open its menu, choose Edit project, then Add folder, and pick your vault folder.</>,
      <>Start a chat in the project and say "set me up". It will ask you to paste Lacuna's instructions into the project.</>,
      <>Every day, start a new chat inside that project.</>,
    ],
  },
  {
    name: "Gemini",
    lede: "Only the Gemini app for Mac can connect a folder, and it currently needs Google's top paid plan.",
    steps: [
      <>Download Lacuna yourself with the <A href={LINKS.zip}>ZIP</A>, into your vault folder.</>,
      <>Add the folder under Connected folders, then say "set me up" in a chat that has it attached.</>,
      <>Gemini on the web or Windows can't reach your folder. Paste <C>Tutor/Skills/tutor.md</C> and upload <C>System/brief.md</C> each session, then paste the result lines it gives you into a file in <C>Sessions/</C>.</>,
    ],
  },
];

const DAILY = [
  { when: "Every day", what: <>Open your Lacuna chat (the one attached to your vault folder) and say "teach me". The Dashboard in Obsidian shows what's next.</> },
  { when: "New notes", what: <>Attach them in that chat, or drop them in <C>Inbox/</C> and say "sync".</> },
  { when: "After a practice exam", what: <>Take it timed, alone, nothing looked up. Attach the results with one line on how you took it, then say "sync".</> },
  { when: "Once a week", what: <>Say "weekly review".</> },
  { when: "When you guess", what: <>Say so. A guess earns no credit, and that keeps the Dashboard honest.</> },
  { when: "New version out", what: <>Say "update Lacuna" (with the plugin, <C>/lacuna update</C>). Your notes, misses, scores and settings stay exactly as they are. See <A href="#update">Update Lacuna</A>.</> },
  { when: "Try the demo", what: <>Once Lacuna is in your folder, say "show me a demo". Your AI makes a separate Lacuna Demo vault next to yours, filled with made-up practice data, so your real vault stays clean.</> },
];

const HELP = [
  { q: "My AI says Python isn't installed", a: <>It will tell you what to click. On a Mac that's usually a box asking to install "command line developer tools": click Install and wait. On Windows, install Python from <A href={LINKS.python}>python.org</A> and tick Add python.exe to PATH, then reopen your AI app.</> },
  { q: "Lacuna ended up in a folder inside my folder", a: <>Say "set me up" anyway. Setup notices and moves everything up into your vault folder.</> },
  { q: "My AI can't see the folder", a: <>Folders only connect in the desktop apps, not on the website or phone. Check the folder is attached to the chat or project you're in, then say "set me up" again.</> },
  { q: "Can I move or rename my vault later?", a: <>Yes. Nothing in Lacuna stores where the folder lives. Close Obsidian and your AI, move the folder, then open it from the new place in both.</> },
  { q: "Want to change your exam date or settings later?", a: <>Tell your AI, in your Lacuna chat: "change my exam date to …".</> },
  { q: "Not sure which version you have?", a: <>Say "update Lacuna" anyway (or paste the sentence under <A href="#update">Update Lacuna</A>). It works out your version itself and says "up to date" if there's nothing new.</> },
  { q: "Does the plugin work outside Claude?", a: <>No, plugins are a Claude Code feature. For ChatGPT, Gemini or any other AI, use the ZIP above. Both come from the same release.</> },
  { q: "I use the plugin. Where are Lacuna's files?", a: <>Inside Claude's plugin folder, kept apart from your notes. Updates replace them there and never touch your vault folder.</> },
  { q: "Still stuck?", a: <><A href={LINKS.issues}>Open a setup-help issue.</A> Never paste your notes or anything about a patient.</> },
];

function Steps({ steps }: { steps: Step[] }) {
  return (
    <ol className="grid gap-8">
      {steps.map((s, i) => (
        <li key={i} className="grid grid-cols-[3rem_minmax(0,1fr)] gap-4 border-t border-border/30 pt-6">
          <span className="font-serif text-3xl italic text-muted-foreground">{i + 1}</span>
          <div>
            <p className="text-base leading-relaxed text-hero-subtitle">
              {s.title && <span className="font-semibold text-foreground">{s.title} </span>}
              {s.body}
            </p>
            {s.cmd && <CopyLine text={s.cmd} prompt="" className="mt-4" />}
            {s.paste && <CopyBox text={SETUP_SENTENCE} label="Copy" className="mt-4" />}
            {s.note && <p className="mt-3 text-sm text-muted-foreground">{s.note}</p>}
          </div>
        </li>
      ))}
    </ol>
  );
}

function AlwaysHere() {
  return (
    <div className="liquid-glass mt-10 rounded-2xl p-6 md:p-8">
      <p className="mb-2 text-xs uppercase tracking-[3px] text-muted-foreground">Important</p>
      <h3 className="mb-2 text-xl font-semibold">
        Always study in the chat <Serif>attached to this folder.</Serif>
      </h3>
      <p className="text-sm leading-relaxed text-muted-foreground">
        In Claude, that's the Code tab with your vault folder open, or your Lacuna project. A chat anywhere else can't
        see your notes or save your answers, so your Dashboard never learns from it. Setup reminds you, and so does
        Start Here.
      </p>
    </div>
  );
}

export default function Install() {
  return (
    <div className="min-h-screen bg-background">
      <Navbar current="install" />
      <main>
        <PageHeader label="Setup guide · Mac & Windows · No terminal" title={<>Install <Serif>Lacuna</Serif></>}>
          About ten minutes, once, and no terminal. You make a folder, open it in your AI, and paste one sentence. Your AI
          puts Lacuna in the folder, asks about your exam, and walks you through opening it in Obsidian. That folder is
          your vault: it holds everything.
        </PageHeader>

        <section className="px-6 sm:px-8 pb-24 md:px-28 md:pb-32">
          <div className="mx-auto grid max-w-6xl gap-12 md:grid-cols-3 md:gap-8">
            {NEEDS.map((n, i) => (
              <motion.div key={n.name} {...fadeUp(stagger(i))} className="text-center">
                <div className="liquid-glass mx-auto mb-8 grid h-[160px] w-[160px] place-items-center rounded-full">
                  <span className="font-serif text-3xl italic">{n.name}</span>
                </div>
                <h2 className="mb-2 text-base font-semibold">{n.name}</h2>
                <p className="mx-auto max-w-xs text-sm text-muted-foreground">{n.text}</p>
              </motion.div>
            ))}
          </div>
        </section>

        <Section id="setup">
          <div className="grid gap-12 md:grid-cols-[minmax(0,4fr)_minmax(0,8fr)] md:gap-16">
            <div>
              <motion.div {...fadeIn(0)}><Label>Set it up</Label></motion.div>
              <motion.h2 {...fadeUp(0)} className="text-4xl font-medium tracking-[-1.5px] md:text-6xl">
                Make a folder. <Serif>Paste one sentence.</Serif>
              </motion.h2>
              <motion.p {...fadeUp(0.08)} className="mt-6 text-sm text-muted-foreground">
                No terminal. Mac and Windows work the same way.
              </motion.p>
            </div>
            <motion.div {...fadeUp(0.08)}>
              <Steps steps={SETUP} />
              <AlwaysHere />
            </motion.div>
          </div>
        </Section>

        <Section id="plugin" glow="left">
          <div className="grid gap-12 md:grid-cols-[minmax(0,4fr)_minmax(0,8fr)] md:gap-16">
            <div>
              <motion.div {...fadeIn(0)}><Label>Claude Code plugin</Label></motion.div>
              <motion.h2 {...fadeUp(0)} className="text-4xl font-medium tracking-[-1.5px] md:text-6xl">
                Use Claude? <Serif>Install the plugin.</Serif>
              </motion.h2>
              <motion.p {...fadeUp(0.08)} className="mt-6 text-sm text-muted-foreground">
                The same Lacuna, installed once in Claude instead of copied into your folder. Updates come through Claude,
                and you get commands: <C>/quiz</C>, <C>/log-misses</C>, <C>/import</C> and <C>/lacuna status</C>.
                Plain words still work.
              </motion.p>
            </div>
            <motion.div {...fadeUp(0.08)}>
              <Steps steps={PLUGIN_STEPS} />
              <div id="migrate" className="liquid-glass mt-10 rounded-2xl p-6 md:p-8">
                <p className="mb-2 text-xs uppercase tracking-[3px] text-muted-foreground">Already have a vault?</p>
                <h3 className="mb-2 text-xl font-semibold">
                  Move it onto the plugin <Serif>in one step.</Serif>
                </h3>
                <p className="text-sm leading-relaxed text-muted-foreground">
                  Install the plugin (steps 1 and 2), open your vault in the Code tab and type <C>{PLUGIN.migrate}</C>. It
                  shows you which of Lacuna's copied files it will remove and asks first. Your notes, sessions, misses,
                  scores, settings, Weak Spots and anything you changed stay exactly where they are. Not ready? Your vault
                  keeps working as it is, and "update Lacuna" still updates it.
                </p>
                <CopyLine text={PLUGIN.migrate} prompt="" className="mt-4" />
              </div>
            </motion.div>
          </div>
        </Section>

        <Section id="connect" glow="right">
          <motion.div {...fadeIn(0)}><Label>Connect your AI</Label></motion.div>
          <motion.h2 {...fadeUp(0)} className="max-w-4xl text-4xl font-medium tracking-[-1.5px] md:text-6xl">
            One place. <Serif>Your vault</Serif> attached.
          </motion.h2>
          <motion.p {...fadeUp(0.08)} className="mb-24 mt-8 max-w-3xl text-lg text-muted-foreground">
            Use one place for Lacuna, attached to your vault folder, and do every session there. That's where you add files
            and where tutoring happens. Because the AI works in the folder itself, every answer it logs lands in your vault
            and your Dashboard stays up to date.
          </motion.p>

          <div className="mb-16 grid gap-12 md:grid-cols-3 md:gap-8">
            {AIS.map((ai, i) => (
              <motion.div key={ai.name} {...fadeUp(stagger(i))}>
                <div className="liquid-glass mx-auto mb-8 grid h-[200px] w-[200px] place-items-center rounded-full">
                  <div className="text-center">
                    <span className="block font-serif text-4xl italic">{ai.name}</span>
                    {ai.tag && <span className="mt-2 block text-xs uppercase tracking-[3px] text-muted-foreground">{ai.tag}</span>}
                  </div>
                </div>
                <h3 className="mb-2 text-center text-base font-semibold">{ai.name}</h3>
                <p className="mb-6 text-center text-sm text-muted-foreground">{ai.lede}</p>
                <ol className="grid gap-3 text-sm leading-relaxed text-hero-subtitle/90">
                  {ai.steps.map((s, j) => (
                    <li key={j} className="grid grid-cols-[1.5rem_minmax(0,1fr)] gap-2">
                      <span className="font-serif italic text-muted-foreground">{j + 1}</span>
                      <span>{s}</span>
                    </li>
                  ))}
                </ol>
              </motion.div>
            ))}
          </div>
          <motion.p {...fadeUp(0)} className="text-center text-sm text-muted-foreground">
            Setup needs an AI that can run small commands in your folder. Claude's Code tab and Cowork can; if another app
            can't, it will say so, and Claude is the fallback. These apps change often, so a menu may have a slightly
            different name in your version.
          </motion.p>
        </Section>

        <Section id="daily" glow="left">
          <div className="grid gap-12 md:grid-cols-2 md:gap-16">
            <div>
              <motion.div {...fadeIn(0)}><Label>Use it every day</Label></motion.div>
              <motion.h2 {...fadeUp(0)} className="text-4xl font-medium tracking-[-1.5px] md:text-6xl">
                Study the <Serif>top line.</Serif>
              </motion.h2>
            </div>
            <dl className="grid content-start">
              {DAILY.map((d, i) => (
                <motion.div key={d.when} {...fadeUp(stagger(i))} className="grid gap-1 border-t border-border/30 py-6 sm:grid-cols-[10rem_minmax(0,1fr)] sm:gap-6">
                  <dt className="text-sm font-semibold">{d.when}</dt>
                  <dd className="text-sm leading-relaxed text-muted-foreground">{d.what}</dd>
                </motion.div>
              ))}
            </dl>
          </div>
        </Section>

        <Section id="update" glow="right">
          <div className="grid gap-12 md:grid-cols-[minmax(0,4fr)_minmax(0,8fr)] md:gap-16">
            <div>
              <motion.div {...fadeIn(0)}><Label>Update Lacuna</Label></motion.div>
              <motion.h2 {...fadeUp(0)} className="text-4xl font-medium tracking-[-1.5px] md:text-6xl">
                New version? <Serif>Say so.</Serif>
              </motion.h2>
              <motion.p {...fadeUp(0.08)} className="mt-6 text-sm text-muted-foreground">
                Your notes, misses, scores, sessions and settings are never touched.
              </motion.p>
            </div>
            <motion.div {...fadeUp(0.08)}>
              <ol className="grid gap-8">
                <li className="grid grid-cols-[3rem_minmax(0,1fr)] gap-4 border-t border-border/30 pt-6">
                  <span className="font-serif text-3xl italic text-muted-foreground">1</span>
                  <div>
                    <p className="text-base leading-relaxed text-hero-subtitle">
                      <span className="font-semibold text-foreground">In your Lacuna chat, say "update Lacuna".</span>{" "}
                      Your AI downloads the latest version, replaces only Lacuna's own files, and tells you what's new.
                    </p>
                    <p className="mt-3 text-sm text-muted-foreground">
                      If you changed one of Lacuna's files, a copy is saved in <C>Archive/</C> first. Files that are yours to
                      edit, like <C>Tutor/Rules.md</C> and your study plan, stay as you left them.
                    </p>
                  </div>
                </li>
                <li className="grid grid-cols-[3rem_minmax(0,1fr)] gap-4 border-t border-border/30 pt-6">
                  <span className="font-serif text-3xl italic text-muted-foreground">2</span>
                  <div>
                    <p className="text-base leading-relaxed text-hero-subtitle">
                      <span className="font-semibold text-foreground">Your AI doesn't know how?</span>{" "}
                      Vaults from before version 0.3.1 have no <C>System/update.py</C> yet. The first time, paste this into
                      your Lacuna chat instead. After that, "update Lacuna" is all you need.
                    </p>
                    <CopyBox text={UPDATE_SENTENCE} label="Copy" className="mt-4" />
                  </div>
                </li>
              </ol>
            </motion.div>
          </div>
        </Section>

        <Section id="help">
          <div className="grid gap-12 md:grid-cols-2 md:gap-16">
            <div>
              <motion.div {...fadeIn(0)}><Label>If something goes wrong</Label></motion.div>
              <motion.h2 {...fadeUp(0)} className="text-4xl font-medium tracking-[-1.5px] md:text-6xl">
                Quick <Serif>fixes.</Serif>
              </motion.h2>
            </div>
            <motion.div {...fadeUp(0.08)}>
              <Accordion type="single" collapsible className="border-t border-border/30">
                {HELP.map((h, i) => (
                  <AccordionItem key={i} value={`h${i}`}>
                    <AccordionTrigger>{h.q}</AccordionTrigger>
                    <AccordionContent>{h.a}</AccordionContent>
                  </AccordionItem>
                ))}
              </Accordion>
            </motion.div>
          </div>
        </Section>
      </main>
      <Footer />
    </div>
  );
}
