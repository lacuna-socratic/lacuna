"""What a hook sees on this machine: which Python names exist, and the real `py` launcher running the hook in both shells."""
import json,os,shutil,subprocess,sys
from pathlib import Path
R=Path(sys.argv[1]).resolve(); print({n:shutil.which(n) for n in ("python3","python","py","pdftotext","git")})
cmd=json.loads((R/"hooks/hooks.json").read_text(encoding="utf8"))["hooks"]["SessionStart"][0]["hooks"][0]["command"].replace("${CLAUDE_PLUGIN_ROOT}",str(R))
if os.name=="nt":
    win=os.environ["SystemRoot"]; path=os.pathsep.join((win,win+r"\System32",win+r"\System32\WindowsPowerShell\v1.0"))
    for sh in (["powershell.exe","-NoProfile","-Command"],[str(Path(shutil.which("git")).resolve().parents[1]/"bin/bash.exe"),"-c"]):
        r=subprocess.run([*sh,cmd],input="{}",capture_output=True,text=True,env={**os.environ,"PATH":path,"CLAUDE_PLUGIN_ROOT":str(R)}); print(sh[0],r.returncode,repr(r.stdout[-200:]),repr(r.stderr[-300:]))
