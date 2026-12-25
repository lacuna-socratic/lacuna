import subprocess,sys,os,time,shutil,random,statistics as st,json,tempfile
from pathlib import Path
os.environ["LACUNA_TODAY"]="2026-12-10"; random.seed(1); w=["w%04d"%i for i in range(8000)]
n=int(sys.argv[1]); R=Path(sys.argv[2]).resolve(); base=Path(tempfile.mkdtemp(prefix="sp")); import io,zipfile; zipfile.ZipFile(io.BytesIO(subprocess.run(["git","archive","--format=zip","refs/tags/v0.6.2"],cwd=R,capture_output=True,check=True).stdout)).extractall(base/"old62")
def mk(name,sysdir):
    d=base/name; shutil.copytree(base/"old62",d,ignore=shutil.ignore_patterns(".claude-plugin",".lacuna",".claude","hooks","skills"))
    for p in Path(sysdir).glob("*.py"): shutil.copy(p,d/"System")
    r=random.Random(3)
    for i in range(n):
        q=d/"Sources"/f"Subj{i%20}"; q.mkdir(parents=True,exist_ok=True)
        (q/f"n{i}.md").write_text("\n".join(("## " if j%40==0 else "")+" ".join(r.choices(w,k=12)) for j in range(400)))
    S=str(R/".lacuna/samples")+"/"; shutil.copy(S+"System/misses.csv",d/"System"); shutil.copytree(S+"Sessions",d/"Sessions",dirs_exist_ok=True)
    subprocess.run([sys.executable,"System/lacuna.py","setup","--defaults"],cwd=d,capture_output=True)
    # 150 topics and 60 days of logs
    for k in range(60):
        (d/f"Sessions/2026-{10+k//30:02d}-{k%30+1:02d} im.md").write_text("".join(f"- NEW | im | cardio | topic-{k}-{j} | a → b | rule {r.choice(w)} {r.choice(w)} | knowledge\n- WRONG | topic-{k}-{j} | x\n" for j in range(3)))
    return d
a,b=mk("a",base/"old62/System"),mk("b",R/"System")
def t(d,cmd,inp=None):
    s=time.time(); p=subprocess.run([sys.executable,*cmd],cwd=d,capture_output=True,text=True,input=inp); x=time.time()-s
    assert p.returncode==0,p.stdout+p.stderr; return x
R={"old log":[], "new log":[], "new record":[], "new record, new topic":[],"old rebuild":[],"new rebuild":[]}
for k in range(5 if n<1000 else 3):
    R["old log"].append(t(a,["System/log.py","im",f"WRONG | hcm-preload | {k}"])); R["new log"].append(t(b,["System/log.py","im",f"WRONG | hcm-preload | {k}"]))
    R["new record"].append(t(b,["System/record.py"],json.dumps(dict(subject="im",topic="hcm-preload",result="WRONG",question=str(k),answer="x"*300,note="Sources/Subj1/n1.md:3"))))
    R["new record, new topic"].append(t(b,["System/record.py"],json.dumps(dict(subject="im",topic=f"nn-{k}",system="gi",rule="some rule "+w[k],picked="a",reason="knowledge",result="WRONG",question=str(k),answer="x"))))
    R["old rebuild"].append(t(a,["System/lacuna.py"]));R["new rebuild"].append(t(b,["System/lacuna.py"]))
print(n,{k:round(st.median(v),2) for k,v in R.items()},"peak n/a")
