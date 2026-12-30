#!/usr/bin/env python3
"""Update this vault to the latest Lacuna release, without touching anything the student made.

  python3 System/update.py            download the latest release and update this vault
  python3 System/update.py --check    show what would change, and change nothing
  python3 System/update.py --zip FILE use a lacuna.zip you already downloaded

How it decides, file by file (the release's own files are the only ones it ever writes):
- Your notes, misses, scores, settings, sessions, Weak Spots, Library, Archive and
  synonyms are never read or written. Neither is any file no release ever shipped,
  such as a skill or note you added yourself.
- A Lacuna file still exactly as some release shipped it is replaced with the new one.
- A Lacuna file you changed is copied to Archive/ first, then replaced. The files meant
  for you to edit (Tutor/Rules.md, Plan.md, Playbook.md, Coach Log.md, Obsidian and
  Claude settings) are kept as you left them instead, and the
  new version goes to Archive/ for you to compare.
- A file an older release shipped and the new one dropped (CLAUDE.md before v0.1.2,
  Tutor/Prompts/ before v0.2.0) is removed, or moved to Archive/ if you changed it.

It always runs the newest updater: this copy downloads the release and hands over to the
updater inside it (`update.py --vault <this folder>`), which is also how a vault from before
v0.3.1, which has no updater, gets updated. Uses only the Python standard library.
"""
import contextlib
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):              # Windows otherwise stops at a symbol like "≤". Alone here: this file also runs without the others
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

VERSION = "0.8.0"
URL = "https://github.com/lacuna-socratic/lacuna/releases/latest/download/lacuna.zip"
LATEST = "https://github.com/lacuna-socratic/lacuna/releases/latest"      # sends you on to an address that ends in the version
ROOT = Path(__file__).resolve().parent.parent

# The student's own folders. Only the placeholder files Lacuna ships at their top (a name starting
# with "_" or ".") are ever written, and nothing in them is ever removed.
STUDENT_FOLDERS = ("Sources/", "Inbox/", "Sessions/", "Weak Spots/", "Archive/", "Library/")
# The student's own files in System/. No release ships them; listed so no release ever can overwrite one.
STUDENT_FILES = {"System/config.json", "System/synonyms.txt", "System/misses.csv", "System/exams.csv", "System/brief.md",
                 "System/tidy-report.md", "System/review-queue.md", "System/tidy-keep.txt", "System/.answers.json",
                 "System/organize-log.csv", "System/organize-plan.csv", "System/.search-index", "System/.answer.json", "System/.newer.json",
                 "System/.reread.json", "System/.settled.json"}
# Shipped as a starting point for the student to change: kept as they are once changed.
YOURS_TO_EDIT = {"Tutor/Rules.md", "Tutor/Plan.md", "Tutor/Playbook.md", "Tutor/Coach Log.md",
                 ".obsidian/app.json", ".obsidian/appearance.json", ".obsidian/graph.json", ".claude/settings.json"}
# Rebuilt by System/lacuna.py once the vault is set up: only the placeholder is ever replaced.
GENERATED = {"Dashboard.md"}
# Lists the releases before it, so it can't hold its own fingerprint. Nobody edits it: always replaced, never "changed".
HISTORY = "System/release-history.json"
SKIP_NAMES = {"__pycache__", ".DS_Store", "Thumbs.db", ".git"}


def fingerprint(path):
    """Same as .lacuna/scripts/release_history.py: sha256 with CRLF read as LF."""
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def protected(rel):
    if rel in STUDENT_FILES:
        return True
    if rel.startswith(STUDENT_FOLDERS):
        rest = rel.split("/", 1)[1]
        return "/" in rest or not rest.startswith(("_", "."))
    return False


def vkey(v):
    return tuple(int(x) for x in re.findall(r"\d+", v)[:3])


def on_disk(root, rel):
    return root.joinpath(*rel.split("/"))


def release_files(src):
    out = {}
    for p in src.rglob("*"):
        rel = p.relative_to(src).as_posix()
        if p.is_file() and not SKIP_NAMES.intersection(rel.split("/")):
            out[rel] = p
    return out


# ---------------------------------------------------------------- planning

def plan(src, vault):
    history = json.loads((src / "System/release-history.json").read_text(encoding="utf8"))["releases"]
    new = release_files(src)
    new_fp = {rel: fingerprint(p) for rel, p in new.items()}
    known = {}
    for files in list(history.values()) + [new_fp]:
        for rel, fp in files.items():
            known.setdefault(rel, set()).add(fp)

    local = {rel: fingerprint(on_disk(vault, rel)) for rel in known if on_disk(vault, rel).is_file()}
    # The version the vault came from: the release whose files it matches most closely (newest wins a tie).
    releases = dict(history, **{"v" + VERSION: new_fp})
    score = {t: sum(local.get(rel) == fp for rel, fp in files.items()) for t, files in releases.items()}
    came_from = max(sorted(score, key=vkey), key=lambda t: score[t]) if any(score.values()) else "unknown"

    p = dict(came_from=came_from, add=[], update=[], backup_replace=[], keep_yours=[], remove=[], backup_remove=[])
    for rel in sorted(new):
        if protected(rel):
            continue
        if rel not in local:
            p["add"].append(rel)
        elif local[rel] == new_fp[rel]:
            continue
        elif local[rel] in known[rel] or rel == HISTORY:
            p["update"].append(rel)
        elif rel in GENERATED:
            continue
        elif rel in YOURS_TO_EDIT:
            p["keep_yours"].append(rel)
        else:
            p["backup_replace"].append(rel)
    for rel in sorted(set(known) - set(new)):
        if protected(rel) or rel not in local:
            continue
        p["remove" if local[rel] in known[rel] else "backup_remove"].append(rel)
    return p, new


# ---------------------------------------------------------------- applying

def backup_dir(vault, came_from):
    base = vault / "Archive" / f"Lacuna update {datetime.date.today().isoformat()} ({came_from} to v{VERSION})"
    d, n = base, 2
    while d.exists():
        d, n = Path(f"{base} {n}"), n + 1
    return d


def copy_into(src_file, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".lacuna-new")
    shutil.copyfile(src_file, tmp)
    os.replace(tmp, dest)


def apply(p, new, vault):
    backups = None

    def backup(rel, sub, source):
        nonlocal backups
        backups = backups or backup_dir(vault, p["came_from"])
        copy_into(source, on_disk(backups / sub, rel))

    # Every copy is saved before anything is replaced or removed.
    for rel in p["backup_replace"] + p["backup_remove"]:
        backup(rel, "Your changed copies", on_disk(vault, rel))
    for rel in p["keep_yours"]:
        backup(rel, f"New in v{VERSION}", new[rel])
    for rel in p["add"] + p["update"] + p["backup_replace"]:
        copy_into(new[rel], on_disk(vault, rel))
    for rel in p["remove"] + p["backup_remove"]:
        f = on_disk(vault, rel)
        f.unlink()
        d = f.parent
        while d != vault and d.is_dir() and not any(d.iterdir()):
            d.rmdir()
            d = d.parent
    return backups


# ---------------------------------------------------------------- reporting

def whats_new(src, came_from):
    log = src / ".lacuna/CHANGELOG.md"
    if not log.exists():
        return []
    out, keep = [], False
    for line in log.read_text(encoding="utf8").splitlines():
        m = re.match(r"## \[(\d+\.\d+\.\d+)\]", line)
        if m:
            keep = came_from == "unknown" or vkey(m.group(1)) > vkey(came_from)
        if keep:
            out.append(line)
    return out


def listing(title, rels, limit=12):
    if not rels:
        return []
    shown = [f"  - {r}" for r in rels[:limit]]
    if len(rels) > limit:
        shown.append(f"  - and {len(rels) - limit} more")
    return [f"{title} ({len(rels)}):"] + shown


def changes(p):
    return sum(len(p[k]) for k in ("add", "update", "backup_replace", "remove", "backup_remove"))


def report(p, check, backups, vault):
    if not changes(p):
        L = [f"Lacuna is up to date (v{VERSION}). Nothing changed."]
        return L + listing("Kept as you edited them", p["keep_yours"]) if p["keep_yours"] and check else L
    head = "Lacuna update, checking only (nothing changed yet)" if check else "Lacuna updated"
    L = [f"{head}: {p['came_from']} to v{VERSION}.", ""]
    L += listing("New files", p["add"])
    L += listing("Updated", p["update"])
    L += listing("Updated, and your changed copy saved first", p["backup_replace"])
    L += listing("Kept as you edited them (the new version is saved for you to compare)", p["keep_yours"])
    L += listing("Removed (an older version shipped them; this one doesn't)", p["remove"])
    L += listing("Removed, and your changed copy saved first", p["backup_remove"])
    if backups:
        L.append(f"Saved copies are in: {backups.relative_to(vault).as_posix()}/")
    L += ["", "Not touched: your notes (Sources, Inbox, Library), sessions, misses, scores, settings, synonyms, "
              "Weak Spots, Archive, and any file you added yourself."]
    return L


# ---------------------------------------------------------------- entry points

def run_update(src, vault, check):
    if (vault / ".lacuna/dev-mode").exists():
        print("This is a developer copy of Lacuna. Update it with git instead (git pull).")
        return 1
    if not (vault / "System/lacuna.py").exists() or not (vault / "Sources").is_dir():
        print("PROBLEM: that folder doesn't look like a Lacuna vault (no System/lacuna.py or Sources/).")
        return 1
    if vault.resolve() == src.resolve():
        print("PROBLEM: give the vault to update with --vault, not the downloaded release.")
        return 1
    p, new = plan(src, vault)
    # Re-running on an up-to-date vault must not keep saving the same "new version" copies.
    backups = None if check or not changes(p) else apply(p, new, vault)
    print("\n".join(report(p, check, backups, vault)))
    news = whats_new(src, p["came_from"]) if changes(p) else []
    if news:
        print("\nWhat's new:\n" + "\n".join(news))
    if not check and changes(p) and (vault / "System/config.json").exists():
        r = subprocess.run([sys.executable, "System/lacuna.py"], cwd=vault, capture_output=True, text=True, encoding="utf8", errors="replace")
        print("\nRebuilt the Dashboard: " + (r.stdout.strip() or r.stderr.strip()))
    return 0


def download(dest):
    try:
        import urllib.request
        with urllib.request.urlopen(URL, timeout=120) as r, open(dest, "wb") as f:
            shutil.copyfileobj(r, f)
        return True
    except Exception as e:  # Python from python.org on a Mac often lacks certificates; curl has them.
        first = e
    if shutil.which("curl") and subprocess.run(["curl", "-fsSL", "-o", str(dest), URL]).returncode == 0:
        return True
    print(f"PROBLEM: couldn't download the latest Lacuna ({first}). Check the internet connection, or download "
          f"lacuna.zip from {URL} yourself and run: python3 System/update.py --zip <path to lacuna.zip>")
    return False


def latest_version():
    """The newest release's number ("0.7.1"), or "" if it can't be found out. Only asks GitHub for a web address: nothing
    about the student, the vault or this version is sent, and nothing is downloaded."""
    where = ""
    try:
        import urllib.request
        ask = urllib.request.Request(LATEST, method="HEAD", headers={"User-Agent": "Lacuna"})
        with urllib.request.urlopen(ask, timeout=8) as r:
            where = r.geturl()
    except Exception:                                    # offline, blocked, or a Mac's Python without certificates
        if shutil.which("curl"):
            with contextlib.suppress(OSError, subprocess.SubprocessError):
                where = subprocess.run(["curl", "-sIL", "-m", "8", "-A", "Lacuna", "-o", os.devnull, "-w", "%{url_effective}", LATEST],
                                       capture_output=True, text=True, timeout=12).stdout
    m = re.fullmatch(r"https://github\.com/lacuna-socratic/lacuna/releases/tag/v(\d{1,4}\.\d{1,4}\.\d{1,4})", where.strip())
    return m.group(1) if m else ""


def unpack(zip_path, into):
    """Extract a release ZIP safely and return the folder that holds System/update.py."""
    with zipfile.ZipFile(zip_path) as z:
        for name in z.namelist():
            parts = Path(name).parts
            if name.startswith(("/", "\\")) or ".." in parts or (parts and ":" in parts[0]):
                raise ValueError(f"unsafe path in the ZIP: {name}")
        z.extractall(into)
    found = sorted(into.rglob("System/update.py"), key=lambda p: len(p.parts))
    if not found or not (found[0].parent / "release-history.json").exists():
        raise ValueError("that ZIP isn't a Lacuna release with the updater (v0.3.1 or later)")
    return found[0].parent.parent


PLUGIN_UPDATE = ("Lacuna is the plugin here, so it updates with the plugin, not this script.\n"
                 "Installed in the Claude app: open Customize, then Plugins, Add, Manage marketplaces, and choose\n"
                 "Check for updates for Lacuna's. Installed from a terminal: run `claude plugin list` to see its\n"
                 "marketplace, then:\n"
                 "  claude plugin marketplace update <marketplace>\n"
                 "  claude plugin update lacuna@<marketplace>\n"
                 "Then start a new session. Your folder is never touched by a plugin update.")


def main(argv):
    if argv[:1] == ["--latest"]:                         # what newer.py runs on its own, out of the student's way
        print(latest_version())
        return 0
    check = "--check" in argv
    if "--vault" not in argv and (ROOT / ".claude-plugin/plugin.json").exists() and not (ROOT / ".lacuna/dev-mode").exists():
        print(PLUGIN_UPDATE)
        return 0
    if "--vault" in argv:
        # This copy is the new release itself (downloaded): update the given vault from it.
        return run_update(ROOT, Path(argv[argv.index("--vault") + 1]).expanduser().resolve(), check)
    with tempfile.TemporaryDirectory(prefix="lacuna-update-") as tmp:
        tmp = Path(tmp)
        if "--zip" in argv:
            zip_path = Path(argv[argv.index("--zip") + 1]).expanduser()
        else:
            print("Downloading the latest Lacuna...")
            zip_path = tmp / "lacuna.zip"
            if not download(zip_path):
                return 1
        try:
            src = unpack(zip_path, tmp / "release")
        except (ValueError, zipfile.BadZipFile, OSError) as e:
            print(f"PROBLEM: {e}")
            return 1
        # Hand over to the new release's own updater, so its rules for its own files apply.
        cmd = [sys.executable, "-I", str(src / "System/update.py"), "--vault", str(ROOT)] + (["--check"] if check else [])
        return subprocess.run(cmd).returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
