#!/usr/bin/env python3
"""Move a vault made from the ZIP onto the Lacuna plugin for Claude Code.

  /lacuna migrate, which runs the plugin's copy of this script in the vault:
  python3 "<plugin>/System/migrate.py"            remove the vault's copies of Lacuna's own files
  python3 "<plugin>/System/migrate.py" --check    show what it would remove, and change nothing

Run it from the plugin, in the vault. Once the plugin is installed it brings the scripts,
skills and rules, so the copies in the vault are no longer needed. File by file:
- Removed: a Lacuna file (scripts, skills, AGENTS.md, Tutor/Skills/, the README and licenses)
  that is still exactly as some release or this plugin shipped it.
- Left in place, and listed: a Lacuna file you changed. Nothing you edited is ever removed.
- Never read or written: your notes, Inbox, Library, sessions, misses, scores, settings,
  synonyms, Weak Spots, Archive, any file you added, and the files a vault starts with and
  you keep using (Start Here, Dashboard, Tutor/Rules.md, Plan.md, Playbook.md, Coach Log.md,
  Error Types, the Obsidian settings and the placeholders in your folders).
A vault that is never migrated keeps working as it is, and "update Lacuna" still updates it.
"""
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vault  # noqa: E402

ROOT, PLUGIN = vault.ROOT, vault.HOME
STUDENT_FOLDERS = ("Sources/", "Inbox/", "Sessions/", "Weak Spots/", "Archive/", "Library/")
STUDENT_FILES = {"System/config.json", "System/synonyms.txt", "System/misses.csv", "System/exams.csv", "System/brief.md",
                 "System/tidy-report.md", "System/review-queue.md", "System/tidy-keep.txt", "System/.answers.json",
                 "System/organize-log.csv", "System/organize-plan.csv", "System/.search-index",
                 "System/.settled.json"}
KEEP = set(vault.STARTER) | set(vault.PLACEHOLDERS) | {".gitignore"}
SKIP = {".git", "node_modules", "__pycache__", ".DS_Store", "Thumbs.db"}
# The plugin's own parts, and the website: no vault ever had them.
NOT_IN_VAULTS = (".claude-plugin/", "bin/", "hooks/", "skills/")
# Written only by Lacuna's release tooling, and never listed in itself: always Lacuna's.
LACUNA_ONLY = {"System/release-history.json"}


def fingerprint(path):
    """Same as System/update.py: sha256 with CRLF read as LF."""
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def kept(rel):
    return rel in KEEP or rel in STUDENT_FILES or rel.startswith(STUDENT_FOLDERS)


def known_files():
    """Every Lacuna file, with each version of it any release or this plugin shipped."""
    known = {}
    history = PLUGIN / "System/release-history.json"
    if history.exists():
        for files in json.loads(history.read_text(encoding="utf8"))["releases"].values():
            for rel, fp in files.items():
                known.setdefault(rel, set()).add(fp)
    for p in PLUGIN.rglob("*"):
        rel = p.relative_to(PLUGIN).as_posix()
        if p.is_file() and not SKIP.intersection(rel.split("/")) and not rel.startswith(NOT_IN_VAULTS):
            known.setdefault(rel, set()).add(fingerprint(p))
    return known


def plan():
    remove, changed = [], []
    for rel, fps in sorted(known_files().items()):
        f = ROOT.joinpath(*rel.split("/"))
        if kept(rel) or not f.is_file():
            continue
        (remove if rel in LACUNA_ONLY or fingerprint(f) in fps else changed).append(rel)
    return remove, changed


def apply(remove):
    for rel in remove:
        f = ROOT.joinpath(*rel.split("/"))
        f.unlink()
        d = f.parent
        while d != ROOT and d.is_dir() and not any(d.iterdir()):
            d.rmdir()
            d = d.parent
    cache = ROOT / "System/__pycache__"   # Python's compiled copies of the removed scripts
    if cache.is_dir() and not (ROOT / "System/lacuna.py").exists():
        shutil.rmtree(cache, ignore_errors=True)


def listing(title, rels, grouped=False):
    """One line per file, or with grouped=True one line per folder, so a long list stays readable."""
    if not rels:
        return []
    if not grouped:
        return [f"{title} ({len(rels)}):"] + [f"  - {r}" for r in rels]
    groups = {}
    for r in rels:
        top = r.split("/", 2)
        key = r if len(top) == 1 else ("/".join(top[:2]) + "/" if top[0] in (".claude", ".lacuna", "Tutor") and len(top) > 2 else top[0] + "/")
        groups[key] = groups.get(key, 0) + 1
    return [f"{title} ({len(rels)}):"] + [f"  - {k}" + (f" ({n} file{'s' if n > 1 else ''})" if k.endswith("/") else "") for k, n in sorted(groups.items())]


def main(argv):
    check = "--check" in argv
    if not vault.IS_PLUGIN or ROOT == PLUGIN:
        print("PROBLEM: run this from the Lacuna plugin, in the vault: install the plugin, open the vault in Claude Code "
              "and say /lacuna migrate.")
        return 1
    if (ROOT / ".lacuna/dev-mode").exists():
        print("This is a developer copy of Lacuna. It stays as it is.")
        return 1
    if not (ROOT / "System/lacuna.py").exists():
        if (ROOT / "System/config.json").exists():
            print("Nothing to do: this vault already uses the plugin.")
            return 0
        print("PROBLEM: this folder isn't a Lacuna vault from the ZIP (no System/lacuna.py). To start a new vault here, say /lacuna setup.")
        return 1
    remove, changed = plan()
    head = "Lacuna migrate, checking only (nothing changed yet)" if check else "Moved this vault onto the Lacuna plugin"
    L = [f"{head}.", ""]
    L += listing("Lacuna's own files, removed now that the plugin has them" if not check else "Would remove (Lacuna's own files, unchanged)", remove, grouped=True)
    L += [""] if remove and changed else []
    L += listing("Left in place because you changed them (delete any you no longer need)", changed)
    if ".claude/settings.json" in changed:
        L.append("Your .claude/settings.json still runs the old System/lacuna.py at session start. Remove that hook; the plugin has its own.")
    L += ["", "Not touched: your notes (Sources, Inbox, Library), sessions, misses, scores, settings, synonyms, Weak Spots, "
              "Archive, Start Here, Dashboard, your Tutor files, Obsidian settings, and any file you added yourself."]
    if not check:
        apply(remove)
        if (ROOT / "System/config.json").exists():
            r = subprocess.run([sys.executable, str(vault.CODE / "lacuna.py")], cwd=ROOT, capture_output=True, text=True, encoding="utf8", errors="replace")
            L += ["", "Rebuilt the Dashboard: " + (r.stdout.strip() or r.stderr.strip())]
        L += ["", "From now on Lacuna updates through the plugin. Start a new session (or type /reload-plugins) to pick it up."]
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
