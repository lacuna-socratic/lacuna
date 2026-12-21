"""Where the student's vault is, for every Lacuna script.

Lacuna's scripts run from one of two places:
- Inside the vault (the ZIP download): the vault is the folder that holds this System/ folder.
- From the Lacuna plugin for Claude Code: the scripts live in the plugin, and the vault is the
  folder you're working in (the nearest one Lacuna set up, or the current folder). Plenty of projects
  have a System/config.json of their own, so is_vault() looks inside it for settings only Lacuna writes.

The plugin is the folder that carries .claude-plugin/plugin.json. The release ZIP leaves that
folder out (see .gitattributes), so a vault made from the ZIP always uses its own folder.
LACUNA_VAULT, if set, names the vault outright. Nothing here stores the vault's path.
"""
import os
from pathlib import Path

CODE = Path(__file__).resolve().parent          # the System/ folder these scripts are in
HOME = CODE.parent                              # the vault (ZIP) or the plugin
IS_PLUGIN = (HOME / ".claude-plugin" / "plugin.json").is_file()

# What a new plugin vault starts with. Setup copies the missing ones in. Everything else (Sources, Library,
# Sessions, Weak Spots, Archive) is made when its first file arrives, so a new vault has no empty folders.
STARTER = ("Start Here.md", "Dashboard.md",
           "Tutor/Rules.md", "Tutor/Plan.md", "Tutor/Playbook.md", "Tutor/Coach Log.md", "Tutor/Error Types.md",
           ".obsidian/app.json", ".obsidian/appearance.json", ".obsidian/graph.json", ".obsidian/snippets/lacuna.css",
           "Inbox/_What to drop here.md")
# Placeholders a vault made from the ZIP, or by an older plugin, may also have. /lacuna migrate leaves them alone.
PLACEHOLDERS = ("Sessions/_template.md", "Library/_About Library.md", "Sources/.gitkeep", "Weak Spots/.gitkeep", "Archive/.gitkeep")
# Every setup since v0.1.0 wrote "systems" and these into config.json.
MARKS = ("systems_note", "sources_owned", "ask_confidence", "ai_tool")


def is_vault(folder):
    """True for a folder Lacuna set up. Reads the text rather than the JSON, so a typo in a real vault's
    settings gets reported as a problem instead of making the vault invisible."""
    try:
        text = (folder / "System" / "config.json").read_text(encoding="utf8", errors="ignore")
    except OSError:
        return False
    return '"systems"' in text and sum(f'"{m}"' in text for m in MARKS) >= 2


def find_root():
    env = os.environ.get("LACUNA_VAULT")
    if env:
        return Path(env).expanduser().resolve()
    if not IS_PLUGIN:
        return HOME
    here = Path.cwd().resolve()
    for d in (here, *here.parents):
        if is_vault(d):
            return d
    return here


ROOT = find_root()


def command(tool="lacuna"):
    """How to run one of Lacuna's scripts on this vault: from its own System/ folder, or through the plugin."""
    if HOME == ROOT:
        return f"python3 System/{tool}.py"
    return f'python3 "{CODE / (tool + ".py")}"'


def lacuna_file(rel):
    """A file Lacuna ships (a template, a guide, a skill): the vault's own copy if it has one, else the plugin's."""
    mine = ROOT.joinpath(*rel.split("/"))
    return mine if mine.exists() else HOME.joinpath(*rel.split("/"))


def not_a_vault():
    """The plugin's scripts can be run in any folder. This says why they won't touch one Lacuna didn't set up."""
    if not IS_PLUGIN or is_vault(ROOT):
        return ""
    return ("PROBLEM: this folder isn't a Lacuna vault, so nothing was changed. Open the vault's folder, "
            "or say \"set up Lacuna here\" to make this one a vault.")
