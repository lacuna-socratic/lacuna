"""What a hook sees on this machine: which Python names exist, and the real `py` launcher running the hook in both shells."""
import json,os,shutil,subprocess,sys
from pathlib import Path
R=Path(sys.argv[1]).resolve(); print({n:shutil.which(n) for n in ("python3","python","py","pdftotext","git")})
cmd=json.loads((R/"hooks/hooks.json").read_text(encoding="utf8"))["hooks"]["SessionStart"][0]["hooks"][0]["command"].replace("${CLAUDE_PLUGIN_ROOT}",str(R))
if os.name=="nt":
    import tempfile
    win=os.environ["SystemRoot"]; path=os.pathsep.join((win,win+r"\System32",win+r"\System32\WindowsPowerShell\v1.0"))
    v=Path(tempfile.mkdtemp(prefix="vault é ")); subprocess.run([sys.executable,str(R/"System/lacuna.py"),"setup","--defaults"],cwd=v,check=True,capture_output=True)
    bash=[str(u/"bin/bash.exe") for u in Path(shutil.which("git")).resolve().parents if (u/"bin/bash.exe").exists()]
    print("bash",bash); shells=[["powershell.exe","-NoProfile","-Command"],["pwsh","-NoProfile","-Command"]]+[[b,"-c"] for b in bash[:1]]; bad=0
    for sh in shells:
        exe=shutil.which(sh[0]) or sh[0]
        r=subprocess.run([exe,*sh[1:],cmd],cwd=v,input="{}",capture_output=True,text=True,encoding="utf8",env={**os.environ,"PATH":path,"CLAUDE_PLUGIN_ROOT":str(R)}); ok=r.stdout.count("LACUNA PLUGIN FOLDER: ")==1; bad+=not ok
        print(sh[0],"OK" if ok else "FAILED",r.returncode,"≤" in r.stdout or "→" in r.stdout,repr(r.stderr[-200:]))
    sys.exit(bad)
