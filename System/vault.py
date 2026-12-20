"""Where the student's vault is, for every Lacuna script.

Lacuna's scripts run from one of two places:
- Inside the vault (the ZIP download): the vault is the folder that holds this System/ folder.
- From the Lacuna plugin for Claude Code: the scripts live in the plugin, and the vault is the
  folder you're working in (the nearest one with System/config.json, or the current folder).

The plugin is the folder that carries .claude-plugin/plugin.json. The release ZIP leaves that
folder out (see .gitattributes), so a vault made from the ZIP always uses its own folder.
LACUNA_VAULT, if set, names the vault outright. Nothing here stores the vault's path.
"""
import os
from pathlib import Path

CODE = Path(__file__).resolve().parent          # the System/ folder these scripts are in
HOME = CODE.parent                              # the vault (ZIP) or the plugin
IS_PLUGIN = (HOME / ".claude-plugin" / "plugin.json").is_file()

# What a vault starts with besides the engine: shipped once, then the student's.
# `lacuna setup` copies the missing ones into a new plugin vault; `lacuna migrate` never removes them.
STARTER = ("Start Here.md", "Dashboard.md",
           "Tutor/Rules.md", "Tutor/Plan.md", "Tutor/Playbook.md", "Tutor/Coach Log.md", "Tutor/Error Types.md",
           ".obsidian/app.json", ".obsidian/appearance.json", ".obsidian/graph.json", ".obsidian/snippets/lacuna.css",
           "Sessions/_template.md", "Inbox/_What to drop here.md", "Library/_About Library.md",
           "Sources/.gitkeep", "Weak Spots/.gitkeep", "Archive/.gitkeep")


def find_root():
    env = os.environ.get("LACUNA_VAULT")
    if env:
        return Path(env).expanduser().resolve()
    if not IS_PLUGIN:
        return HOME
    here = Path.cwd().resolve()
    for d in (here, *here.parents):
        if (d / "System" / "config.json").is_file():
            return d
    return here


ROOT = find_root()


def command(tool="lacuna"):
    """How to run one of Lacuna's scripts on this vault: from its own System/ folder, or through the plugin."""
    if HOME == ROOT:
        return f"python3 System/{tool}.py"
    return "lacuna" if tool == "lacuna" else f"lacuna {tool}"


def lacuna_file(rel):
    """A file Lacuna ships (a template, a guide, a skill): the vault's own copy if it has one, else the plugin's."""
    mine = ROOT.joinpath(*rel.split("/"))
    return mine if mine.exists() else HOME.joinpath(*rel.split("/"))
