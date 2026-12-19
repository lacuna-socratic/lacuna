#!/usr/bin/env python3
"""Writes System/release-history.json: every file each past release shipped, with a fingerprint of its contents.

  python3 .lacuna/scripts/release_history.py           rebuild it from the git tags
  python3 .lacuna/scripts/release_history.py --check   exit 1 if it is missing a tag or out of date

System/update.py uses it to tell which files in a student's vault are still exactly as some
release shipped them (safe to replace) and which the student changed (kept or backed up),
and to name the version the vault came from. Past releases never change, so the file only
needs rebuilding after a new tag. Run it in the PR for each release; a test fails if a tag
is missing. Uses only the Python standard library.
"""
import hashlib, io, json, re, subprocess, sys, tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
OUT = ROOT / "System/release-history.json"


def fingerprint(data):
    """sha256 of the contents, with Windows line endings read as Unix ones, so a CRLF checkout still matches."""
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def tags():
    out = subprocess.run(["git", "tag", "--list", "v*"], cwd=ROOT, capture_output=True, text=True).stdout.split()
    ok = [t for t in out if re.fullmatch(r"v\d+\.\d+\.\d+", t)]
    return sorted(ok, key=lambda t: tuple(int(x) for x in t[1:].split(".")))


def files_at(tag):
    """What the release ZIP for this tag holds: git archive honours export-ignore, like release-zip.yml."""
    raw = subprocess.run(["git", "archive", "--format=tar", f"refs/tags/{tag}"], cwd=ROOT, capture_output=True, check=True).stdout
    out = {}
    with tarfile.open(fileobj=io.BytesIO(raw)) as tar:
        for m in tar.getmembers():
            if m.isfile() and m.name != "System/release-history.json":
                out[m.name] = fingerprint(tar.extractfile(m).read())
    return dict(sorted(out.items()))


def build():
    return {"about": "Files each Lacuna release shipped, for System/update.py. Rebuilt by .lacuna/scripts/release_history.py.",
            "releases": {t: files_at(t) for t in tags()}}


def main(argv):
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
