"""Tells the student when a newer Lacuna is out. About once a week it asks GitHub for the latest version's number.

The question goes out by itself in the background, so nothing waits for it. It holds nothing about the student or the
vault. Offline or blocked, it stays silent and tries again another day. The answer is kept in System/.newer.json.
To turn it off, set "check_for_updates" to false in System/config.json.
"""
import contextlib, datetime as dt, json, os, re, subprocess, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vault import CODE, ROOT  # noqa: E402

KEPT = ROOT / "System" / ".newer.json"
EVERY, AGAIN = 7, 1                  # days between checks, and before trying again after one that failed


def kept():
    try:
        got = json.loads(KEPT.read_text(encoding="utf8"))
        return got if isinstance(got, dict) else {}
    except (OSError, ValueError):
        return {}


def keep(**more):
    new = KEPT.with_name(f"{KEPT.name}.{os.getpid()}")   # swapped in whole, since a session may be reading it
    try:
        new.write_text(json.dumps(dict(kept(), **more)) + "\n", encoding="utf8")
        os.replace(new, KEPT)
    except OSError:
        with contextlib.suppress(OSError):
            new.unlink()


def since(day):
    """Days since a date this file kept. A missing or odd one is long ago."""
    try:
        return abs((dt.date.today() - dt.date.fromisoformat(day)).days)
    except (TypeError, ValueError):
        return 999


def newer():
    """The newer version's number, or "". Only ever a number, whatever the file says."""
    from update import VERSION, vkey
    v = str(kept().get("latest", ""))
    return v if re.fullmatch(r"\d{1,4}(\.\d{1,4}){2}", v) and vkey(v) > vkey(VERSION) else ""


def allowed(cfg):
    return (isinstance(cfg, dict) and str(cfg.get("check_for_updates", True)).strip().lower() not in ("false", "no", "off", "0", "none", "")
            and not os.environ.get("LACUNA_TODAY") and not (ROOT / ".lacuna/dev-mode").exists())


def check_soon(cfg):
    """Start a check in the background if one is due. Returns at once."""
    if not allowed(cfg):
        return
    k = kept()
    if since(k.get("tried")) < (EVERY if k.get("ok") else AGAIN):
        return
    keep(tried=dt.date.today().isoformat(), ok=False)    # noted first, so an offline week isn't a check every minute
    how = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=str(ROOT), env=dict(os.environ, LACUNA_VAULT=str(ROOT)))
    if os.name == "nt":
        how["creationflags"] = 0x00000008 | 0x08000000   # on its own, with no window
    else:
        how["start_new_session"] = True
    try:
        subprocess.Popen([sys.executable, str(CODE / "newer.py")], **how)
    except OSError:
        pass


def tell(cfg):
    """One line for the AI when a session starts, at most once a week."""
    v = newer()
    if not v or not allowed(cfg) or since(kept().get("told")) < EVERY:
        return ""
    keep(told=dt.date.today().isoformat())
    return f"Lacuna v{v} is out. Tell the student once, never mid-quiz, and offer to update: they only have to say \"update Lacuna\""


def main():
    from update import latest_version
    v = latest_version()
    if v and KEPT.parent.is_dir():
        keep(latest=v, ok=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
