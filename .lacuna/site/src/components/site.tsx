import type React from "react";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { motion } from "framer-motion";
import { BookOpen, Check, Copy, Download, Menu, X } from "lucide-react";
import { cn, EASE_OUT, fadeIn, fadeUp, LINKS, REPO, stagger } from "@/lib/utils";

export function GithubIcon({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true" className={className}>
      <path d="M12 .5a11.5 11.5 0 0 0-3.64 22.41c.58.11.79-.25.79-.56v-2c-3.2.7-3.88-1.37-3.88-1.37-.53-1.34-1.3-1.7-1.3-1.7-1.05-.71.08-.7.08-.7 1.16.08 1.77 1.19 1.77 1.19 1.03 1.77 2.7 1.26 3.36.96.1-.75.4-1.26.73-1.55-2.55-.29-5.24-1.28-5.24-5.68 0-1.26.45-2.28 1.19-3.09-.12-.29-.52-1.46.11-3.05 0 0 .97-.31 3.17 1.18a11 11 0 0 1 5.77 0c2.2-1.49 3.17-1.18 3.17-1.18.63 1.59.23 2.76.11 3.05.74.81 1.19 1.83 1.19 3.09 0 4.41-2.69 5.38-5.26 5.67.41.36.78 1.06.78 2.14v3.17c0 .31.21.68.8.56A11.5 11.5 0 0 0 12 .5Z" />
    </svg>
  );
}

export function LogoMark({ size = "sm" }: { size?: "sm" | "lg" }) {
  const big = size === "lg";
  return (
    <span
      aria-hidden="true"
      className={cn(
        "grid place-items-center rounded-full border-foreground/60",
        big ? "h-10 w-10 border-2" : "h-7 w-7 border-2"
      )}
    >
      <span className={cn("rounded-full border border-foreground/60", big ? "h-5 w-5" : "h-3 w-3")} />
    </span>
  );
}

const NAV = [
  { label: "How It Works", href: "index.html#how", id: "how" },
  { label: "Install", href: "install.html", id: "install" },
  { label: "Technicals", href: "technicals.html", id: "technicals" },
];

const SOCIAL = [
  { label: "Lacuna on GitHub", href: REPO, icon: <GithubIcon className="h-4 w-4" /> },
  { label: "Download ZIP", href: LINKS.zip, icon: <Download className="h-4 w-4" /> },
  { label: "Read the method", href: LINKS.method, icon: <BookOpen className="h-4 w-4" /> },
];

/** Scroll to a section on this page; the fixed nav is offset by scroll-padding-top in index.css. */
export function scrollToSection(id: string) {
  const el = document.getElementById(id);
  if (!el) return false;
  el.scrollIntoView({ behavior: prefersReducedMotion() ? "auto" : "smooth", block: "start" });
  history.replaceState(null, "", `#${id}`);
  return true;
}

export function Navbar({ current }: { current: string }) {
  const [open, setOpen] = useState(false);
  /* Once the page scrolls, the bar gets a dark frosted backing so text never runs under the logo. */
  const [scrolled, setScrolled] = useState(false);
  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 8);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);
  /* On Home, "How It Works" scrolls in place every time, even when #how is already in the address. */
  const onNav = (e: React.MouseEvent, id: string) => {
    setOpen(false);
    if (id === "how" && current === "home" && scrollToSection("how")) e.preventDefault();
  };
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);
  return (
    <nav
      className={cn(
        "fixed inset-x-0 top-0 z-50 border-b px-6 py-3 transition-[background-color,border-color] duration-200 sm:px-8 md:px-28 md:py-4",
        scrolled || open ? "border-white/5 bg-black/75 backdrop-blur-md" : "border-transparent"
      )}
      aria-label="Primary"
    >
      <div className="flex items-center justify-between gap-6">
        <div className="flex items-center gap-10">
          <a href="index.html" className="-my-2 flex min-h-11 items-center gap-2.5" aria-label="Lacuna home">
            <LogoMark />
            <span className="text-lg font-bold tracking-tight">Lacuna</span>
          </a>
          <ul className="hidden items-center gap-3 text-sm lg:flex">
            {NAV.map((n, i) => (
              <li key={n.id} className="flex items-center gap-3">
                {i > 0 && <span className="text-muted-foreground/60" aria-hidden="true">•</span>}
                <a
                  href={n.href}
                  onClick={(e) => onNav(e, n.id)}
                  aria-current={current === n.id ? "page" : undefined}
                  className={cn(
                    "transition-colors hover:text-foreground",
                    current === n.id ? "text-foreground" : "text-muted-foreground"
                  )}
                >
                  {n.label}
                </a>
              </li>
            ))}
          </ul>
        </div>
        <div className="flex items-center gap-2.5">
          {SOCIAL.map((s) => (
            <a
              key={s.label}
              href={s.href}
              aria-label={s.label}
              title={s.label}
              className="liquid-glass hidden h-10 w-10 place-items-center rounded-full text-foreground/90 transition-[transform,color] duration-150 ease-[cubic-bezier(0.23,1,0.32,1)] hover:text-foreground active:scale-[0.97] sm:grid"
            >
              {s.icon}
            </a>
          ))}
          <button
            type="button"
            onClick={() => setOpen((o) => !o)}
            aria-expanded={open}
            aria-controls="mobile-nav"
            aria-label={open ? "Close menu" : "Open menu"}
            className="liquid-glass grid h-10 w-10 place-items-center rounded-full transition-transform duration-150 ease-[cubic-bezier(0.23,1,0.32,1)] active:scale-[0.97] lg:hidden"
          >
            {open ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
          </button>
        </div>
      </div>
      {open && (
        <motion.div
          id="mobile-nav"
          initial={{ opacity: 0, scale: 0.97, y: -4 }}
          animate={{ opacity: 1, scale: 1, y: 0 }}
          transition={{ duration: 0.2, ease: EASE_OUT }}
          style={{ transformOrigin: "top right" }}
          className="liquid-glass mt-3 rounded-2xl bg-black/70 p-3 lg:hidden"
        >
          {NAV.map((n) => (
            <a
              key={n.id}
              href={n.href}
              onClick={(e) => onNav(e, n.id)}
              className={cn(
                "block rounded-xl px-4 py-3 text-base transition-colors hover:bg-white/5",
                current === n.id ? "text-foreground" : "text-muted-foreground"
              )}
            >
              {n.label}
            </a>
          ))}
          <div className="mt-2 flex gap-2.5 border-t border-border/30 px-2 pt-3 sm:hidden">
            {SOCIAL.map((s) => (
              <a key={s.label} href={s.href} aria-label={s.label} className="liquid-glass grid h-10 w-10 place-items-center rounded-full">
                {s.icon}
              </a>
            ))}
          </div>
        </motion.div>
      )}
    </nav>
  );
}

export function Footer() {
  return (
    <footer className="border-t border-border/30 px-6 sm:px-8 py-12 md:px-28">
      <p className="mb-8 max-w-3xl text-xs leading-relaxed text-muted-foreground/80">
        Lacuna is independent and not affiliated with or endorsed by the NBME, the NBOME, the FSMB, the USMLE, any question
        bank or review book, Anthropic, OpenAI, Google, Jane Street or Obsidian. All trademarks belong to their owners.
        Study aid, not medical advice; AI tutors make mistakes. Provided as is, without warranty. Never put patient
        information in your vault.
      </p>
      <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
        <p className="text-sm text-muted-foreground">© 2026 Lacuna contributors. Free and open source.</p>
        <ul className="flex flex-wrap gap-x-6 gap-y-1 text-sm text-muted-foreground [&_a]:inline-block [&_a]:py-2.5 md:[&_a]:py-0">
          <li><a className="transition-colors hover:text-foreground" href={LINKS.license}>Code & skills: MIT</a></li>
          <li><a className="transition-colors hover:text-foreground" href={LINKS.licenseContent}>Templates & docs: CC BY 4.0</a></li>
          <li><a className="transition-colors hover:text-foreground" href={LINKS.method}>The method</a></li>
          <li><a className="transition-colors hover:text-foreground" href="technicals.html#legal">Privacy & legal</a></li>
          <li><a className="transition-colors hover:text-foreground" href={REPO}>GitHub</a></li>
        </ul>
      </div>
    </footer>
  );
}

const prefersReducedMotion = () =>
  typeof window !== "undefined" && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

/** Looping muted clip, served from this site. Reduced motion shows the first frame only. */
export function LoopVideo({ src, phoneSrc, className }: { src: string; phoneSrc?: string; className?: string }) {
  const still = prefersReducedMotion();
  /* A phone gets the zoomed-in cut of a clip when there is one, so its text stays readable. */
  const [small] = useState(() => Boolean(phoneSrc) && window.matchMedia("(max-width: 767px)").matches);
  const file = small && phoneSrc ? phoneSrc : src;
  return (
    <video key={file} className={className} autoPlay={!still} muted loop={!still} playsInline preload={still ? "metadata" : "auto"} aria-hidden="true">
      <source src={file} type="video/mp4" />
    </video>
  );
}

/** Plays once when it scrolls into view and holds on its last frame. Served from this site. */
export function OnceVideo({ src, className }: { src: string; className?: string }) {
  const ref = useRef<HTMLVideoElement>(null);
  useEffect(() => {
    const video = ref.current;
    if (!video) return;
    const seen = new IntersectionObserver(
      ([entry]) => {
        if (!entry.isIntersecting) return;
        seen.disconnect();
        if (!prefersReducedMotion()) video.play().catch(() => {});
      },
      { threshold: 0.35 }
    );
    seen.observe(video);
    return () => seen.disconnect();
  }, [src]);
  return <video ref={ref} src={src} className={className} muted playsInline preload="auto" aria-hidden="true" />;
}

/** A long piece of text to paste (the setup sentence), with a copy button under it. */
export function CopyBox({ text, label = "Copy", className = "" }: { text: string; label?: string; className?: string }) {
  const [done, setDone] = useState(false);
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(text);
      setDone(true);
      setTimeout(() => setDone(false), 1600);
    } catch {
      /* clipboard refused: the text stays selectable */
    }
  };
  return (
    <div className={`liquid-glass rounded-2xl p-6 text-left md:p-8 ${className}`}>
      <p className="font-mono text-sm leading-relaxed text-foreground/90 [overflow-wrap:anywhere]">{text}</p>
      <button
        type="button"
        onClick={copy}
        className="mt-6 inline-flex items-center gap-2 rounded-lg bg-foreground px-5 py-2.5 text-sm font-medium text-background transition-transform duration-150 ease-[cubic-bezier(0.23,1,0.32,1)] hover:scale-[1.03] active:scale-[0.97]"
      >
        {done ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />}
        {done ? "Copied" : label}
      </button>
    </div>
  );
}

export function Label({ children }: { children: ReactNode }) {
  return <p className="mb-6 text-xs uppercase tracking-[2px] text-muted-foreground sm:tracking-[3px]">{children}</p>;
}

export function Serif({ children }: { children: ReactNode }) {
  return <em className="font-serif font-normal italic">{children}</em>;
}

export function Section({
  id,
  className,
  glow,
  children,
}: {
  id?: string;
  className?: string;
  /** Faint monochrome light behind the heading, so a text-only section isn't flat black. */
  glow?: "left" | "right";
  children: ReactNode;
}) {
  return (
    <section
      id={id}
      className={cn("relative overflow-hidden border-t border-border/30 px-6 sm:px-8 py-20 md:px-28 md:py-24", className)}
    >
      {glow && (
        <div
          aria-hidden="true"
          className={cn(
            "pointer-events-none absolute -top-40 h-[560px] w-[760px] rounded-full opacity-70 blur-3xl",
            glow === "left" ? "-left-40" : "-right-40"
          )}
          style={{ background: "radial-gradient(closest-side, rgba(255,255,255,0.07), transparent)" }}
        />
      )}
      <div className="relative mx-auto max-w-6xl">{children}</div>
    </section>
  );
}

export function CopyLine({ text, prompt = "$", className }: { text: string; prompt?: string; className?: string }) {
  const [done, setDone] = useState(false);
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(text);
      setDone(true);
      setTimeout(() => setDone(false), 1600);
    } catch {
      /* clipboard refused: the text stays selectable */
    }
  };
  return (
    <div className={cn("liquid-glass flex items-center gap-3 rounded-xl py-2 pl-5 pr-2", className)}>
      {prompt && <span className="select-none font-mono text-sm text-muted-foreground">{prompt}</span>}
      <code className="min-w-0 flex-1 overflow-x-auto whitespace-nowrap py-2 font-mono text-sm text-foreground">{text}</code>
      <button
        type="button"
        onClick={copy}
        className="flex shrink-0 items-center gap-1.5 rounded-lg px-3 py-2 text-xs text-muted-foreground transition-[transform,background-color,color] duration-150 ease-[cubic-bezier(0.23,1,0.32,1)] hover:bg-white/5 hover:text-foreground active:scale-[0.97]"
        aria-label={done ? "Copied" : "Copy"}
      >
        {done ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
        {done ? "Copied" : "Copy"}
      </button>
    </div>
  );
}

export function PageHeader({ label, title, children }: { label: string; title: ReactNode; children?: ReactNode }) {
  return (
    <header className="px-6 sm:px-8 pb-16 pt-40 md:px-28 md:pb-20 md:pt-44">
      <div className="mx-auto max-w-6xl text-center">
        <motion.div {...fadeIn(0)}><Label>{label}</Label></motion.div>
        <motion.h1 {...fadeUp(0)} className="text-5xl font-medium tracking-[-2px] md:text-7xl lg:text-8xl">
          {title}
        </motion.h1>
        {children && (
          <motion.p {...fadeUp(0.08)} className="mx-auto mt-8 max-w-2xl text-lg text-hero-subtitle">
            {children}
          </motion.p>
        )}
      </div>
    </header>
  );
}

export { fadeIn, fadeUp, stagger };
