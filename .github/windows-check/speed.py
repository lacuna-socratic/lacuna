import subprocess,sys,os,time,shutil,random,statistics as st,json,tempfile
from pathlib import Path
os.environ["LACUNA_TODAY"]="2026-12-10"; random.seed(1); w=["w%04d"%i for i in range(8000)]
n=int(sys.argv[1]); R=Path(sys.argv[2]).resolve(); base=Path(tempfile.mkdtemp(prefix="sp")); import io,zipfile; zipfile.ZipFile(io.BytesIO(subprocess.run(["git","archive","--format=zip","refs/tags/v0.7.1"],cwd=R,capture_output=True,check=True).stdout)).extractall(base/"old62")
def mk(name,sysdir):
    d=base/name; shutil.copytree(base/"old62",d,ignore=shutil.ignore_patterns(".claude-plugin",".lacuna",".claude","hooks","skills"))
    for p in Path(sysdir).glob("*.py"): shutil.copy(p,d/"System")
    r=random.Random(3)
    for i in range(n):
        q=d/"Sources"/f"Subj{i%20}"; q.mkdir(parents=True,exist_ok=True)
        (q/f"n{i}.md").write_text("\n".join(("## " if j%40==0 else "")+" ".join(r.choices(w,k=12)) for j in range(400)))
    S=str(R/".lacuna/samples")+"/"; shutil.copy(S+"System/misses.csv",d/"System"); shutil.copytree(S+"Sessions",d/"Sessions",dirs_exist_ok=True)
    subprocess.run([sys.executable,"System/lacuna.py","setup","--defaults"],cwd=d,capture_output=True)
    # a third of the notes were imported by v0.7.0 from web pages with a raised number, originals in Library/
    for i in range(0,n,3):
        l=d/f"Library/Subj{i%20}"; l.mkdir(parents=True,exist_ok=True); body=[" ".join(r.choices(w,k=12)) for _ in range(400)]
        (l/f"i{i}.html").write_text("<html><body>"+"".join(f"<p>{x} 10<sup>9</sup>/L</p>" if j%50==0 else f"<p>{x}</p>" for j,x in enumerate(body))+"</body></html>")
        (d/f"Sources/Subj{i%20}/i{i}.md").write_text(f"# i{i}\n\n*Converted from `i{i}.html` (original in Library/Subj{i%20}/). Pictures and layout don't carry over.*\n\n"+"\n".join(x+(" 109/L" if j%50==0 else "") for j,x in enumerate(body))+"\n")
    # 150 topics and 60 days of logs
    for k in range(60):
        (d/f"Sessions/2026-{10+k//30:02d}-{k%30+1:02d} im.md").write_text("".join(f"- NEW | im | cardio | topic-{k}-{j} | a → b | rule {r.choice(w)} {r.choice(w)} | knowledge\n- WRONG | topic-{k}-{j} | x\n" for j in range(3)))
    return d
a,b=mk("a",base/"old62/System"),mk("b",R/"System")
def t(d,cmd,inp=None):
    s=time.time(); p=subprocess.run([sys.executable,*cmd],cwd=d,capture_output=True,text=True,input=inp); x=time.time()-s
    assert p.returncode==0,p.stdout+p.stderr; return x
first=t(b,["System/lacuna.py"]); t(a,["System/lacuna.py"])
G={}
def rec(d,k,**m): return t(d,["System/record.py"],json.dumps(dict(dict(subject="im",topic="hcm-preload",result="WRONG",question=str(k),answer="x"*300,note="Sources/Subj1/n1.md:3"),**m)))
for k in range(5 if n<1000 else 3):
    for name,d in (("old",a),("new",b)) if k%2 else (("new",b),("old",a)):
        for what,x in (("save",lambda:rec(d,k)),("save, new topic",lambda:rec(d,k,topic=f"nn-{k}",system="gi",rule="some rule "+w[k],picked="a",reason="knowledge")),("rebuild",lambda:t(d,["System/lacuna.py"])),("search",lambda:t(d,["System/find.py",w[k]+" "+w[k+9]]))):
            G.setdefault((what,name),[]).append(x())
print(n,"notes. First rebuild after the update:",round(first,2)); 
for what in dict.fromkeys(k[0] for k in G): print(f"  {what:16} v0.7.1 {st.median(G[what,'old']):.2f}   v0.8.0 {st.median(G[what,'new']):.2f}")
