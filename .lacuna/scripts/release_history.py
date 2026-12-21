#!/usr/bin/env python3
"""Writes System/release-history.json: every file each past release shipped, with a fingerprint of its contents.

  python3 .lacuna/scripts/release_history.py           rebuild it from the git tags
  python3 .lacuna/scripts/release_history.py --check   exit 1 if it is missing a tag or out of date
  python3 .lacuna/scripts/release_history.py --zip vX.Y.Z lacuna.zip   build that release's ZIP

System/update.py uses it to tell which files in a student's vault are still exactly as some
release shipped them (safe to replace) and which the student changed (kept or backed up),
and to name the version the vault came from. Past releases never change, so the file only
needs rebuilding after a new tag. Run it in the PR for each release; a test fails if a tag
is missing. Uses only the Python standard library.
"""
import hashlib, io, json, re, subprocess, sys, tarfile, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
OUT = ROOT / "System/release-history.json"


# What the release ZIP leaves out of the repo: the website (in older tags; it now has its own repo), and the Claude Code plugin's own parts
# (a vault from the ZIP runs its own scripts, so it must not look like the plugin). Keep this list here:
# Anthropic's plugin directory refuses a repo whose .gitattributes leaves files out of archives.
ZIP_LEAVES_OUT = (".lacuna/site/", ".claude-plugin/", "hooks/", "skills/")


def ships(name):
    return not name.startswith(ZIP_LEAVES_OUT)


def archive(tag):
    """Every file at the tag that the release ZIP holds, as (name, mode, bytes)."""
    raw = subprocess.run(["git", "archive", "--format=tar", f"refs/tags/{tag}"], cwd=ROOT, capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(raw)) as tar:
        for m in tar.getmembers():
            if m.isfile() and ships(m.name):
                yield m.name, m.mode, tar.extractfile(m).read()


def build_zip(tag, out):
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name, mode, data in archive(tag):
            info = zipfile.ZipInfo("lacuna/" + name, date_time=(1980, 1, 1, 0, 0, 0))
            info.external_attr = (0o100000 | mode) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, data)


def fingerprint(data):
    """sha256 of the contents, with Windows line endings read as Unix ones, so a CRLF checkout still matches."""
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def tags():
    out = subprocess.run(["git", "tag", "--list", "v*"], cwd=ROOT, capture_output=True, text=True).stdout.split()
    ok = [t for t in out if re.fullmatch(r"v\d+\.\d+\.\d+", t)]
    return sorted(ok, key=lambda t: tuple(int(x) for x in t[1:].split(".")))


def files_at(tag):
    """What the release ZIP for this tag holds, as release-zip.yml builds it."""
    return dict(sorted((name, fingerprint(data)) for name, _, data in archive(tag) if name != "System/release-history.json"))


def build():
    """Every release before the one in System/update.py. The version being built is left out, so this file, and the
    test that checks it, stay right after that version is tagged."""
    now = re.search(r'^VERSION = "(.+)"', (ROOT / "System/update.py").read_text(encoding="utf8"), re.M).group(1)
    return {"about": "Files each Lacuna release shipped, for System/update.py. Rebuilt by .lacuna/scripts/release_history.py.",
            "releases": {t: files_at(t) for t in tags() if t != f"v{now}"}}


def main(argv):
    if "--zip" in argv:
        i = argv.index("--zip")
        build_zip(argv[i + 1], argv[i + 2])
        print(f"Wrote {argv[i + 2]} for {argv[i + 1]}.")
        return 0
    data = build()
    text = json.dumps(data, indent=1) + "\n"
    if "--check" in argv:
        if not data["releases"]:
            print("No release tags in this checkout (fetch with tags to check).")
            return 0
        if not OUT.exists() or OUT.read_text(encoding="utf8") != text:
            print("System/release-history.json is out of date. Run: python3 .lacuna/scripts/release_history.py")
            return 1
        print(f"Release history covers {', '.join(data['releases'])}.")
        return 0
    OUT.write_text(text, encoding="utf8")
    print(f"Wrote System/release-history.json for {', '.join(data['releases'])}.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
