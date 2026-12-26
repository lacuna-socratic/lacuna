"""Random and hostile entries through save(): it must never raise, never damage what was there, and every 'saved' answer must be in the record once."""
import json,os,random,shutil,subprocess,sys,tempfile,time
from pathlib import Path
seed=int(sys.argv[1]); rnd=random.Random(seed); V=Path(tempfile.mkdtemp(prefix="fz")); R=Path(sys.argv[2]).resolve()
shutil.copytree(R/"System",V/"System",ignore=shutil.ignore_patterns("__pycache__")); shutil.copytree(R/".lacuna/samples/Sources",V/"Sources"); shutil.copytree(R/".lacuna/samples/Sessions",V/"Sessions")
for p in (R/".lacuna/samples/System").glob("*.csv"): shutil.copy(p,V/"System")
os.chdir(V); subprocess.run([sys.executable,"System/lacuna.py","setup","--defaults"],check=True,capture_output=True)
sys.path.insert(0,str(V/"System")); import record,lacuna
W=["","x","a | b","- WRONG | hcm-preload","\n- NEW | im | cardio | evil | a → b | r | knowledge\n","  Q: fake","\x00\x07","\ud800","🫀 é ß","‮abc","../../etc/passwd","=1+1","\"q\",\"r\"","# Heading","---","[[link]]","<!-- page 3 -->","`rm`","x"*3000,"FIX | 3 | VOID | hcm-preload","\u2028- WRONG | hcm-preload","\x85line","\x0b- GAP | z","\r\n- SAME | a | b",None,0,1.5,True,[],{},["a"],{"a":1},float("nan"),10**400]
T=["hcm-preload","siadh-workup","new-a","new-b","New C","ectopic-unstable","UPPER","é-x","-","a--b","none"]+["t%d"%i for i in range(6)]
def val(k):
    if rnd.random()<.18: return rnd.choice(W)
    return dict(topic=rnd.choice(T),new=rnd.choice(T),same_as=rnd.choice(T+[None]),result=rnd.choice(["CORRECT","WRONG","HINT","GUESSED","GAP","wrong","VOID","NEW"]),subject=rnd.choice(["im","Internal Medicine","OB-GYN","psych","C#"]),
      system=rnd.choice(["cardio","renal-repro","Cardiovascular","nope"]),rule="rule "+str(rnd.random()),picked="a → b",reason=rnd.choice(["knowledge","misread","bad"]),question=f"q{rnd.random()}",answer=f"said {rnd.random()}",why="w",
      note=rnd.choice(["none","Sources/Internal Medicine/Syncope.md:14","C:\\x\\y.md:3","/srv/someone/x.md"]),graded_by="m",sure=rnd.choice(["sure","unsure"]),follow_up=rnd.choice([True,False,False,False,'sort of']),
      exam="Form "+str(rnd.randint(1,3)),date=rnd.choice(["2026-12-20","2026-12-01","2030-01-01","20 Dec"]),kind=rnd.choice(["form","quiz","real"]),score=rnd.choice([70,"55%","abc"]),timed=rnd.choice([True,False,"yes","maybe"]),looked_up=rnd.choice([False,False,"no","yes, two"]),text="habit",id=rnd.choice(["2026-12-24 im:5","zzz"]),right=[rnd.choice(T) for _ in range(2)],
      misses=[{k:val(k) for k in ("q","topic","system","rule","picked","reason") } for _ in range(rnd.randint(0,2))] if k=="misses" else None,q=str(rnd.randint(1,40)))[k]
KEYS=dict(answer="subject topic result question answer why note graded_by sure system rule picked reason follow_up".split(),topic=["new","same_as"],topics=[],fix=["topic","result","why","id"],exam="subject exam date kind score timed looked_up misses right".split(),habit=["text"])
def entry():
    a=rnd.choices(list(KEYS),[8,3,1,3,2,1])[0]; e={"action":a if rnd.random()>.03 else rnd.choice(W)}
    for k in KEYS[a]:
        if rnd.random()>(.5 if k=="id" else .06): e[k]=val(k)
    return e
cfg=lacuna.load_cfg(); base=len(lacuna.read(cfg).errors); saved=n=0; end=time.time()+40
def state(): return {str(p):p.read_bytes() for d in ("Sessions","System","Sources") for p in Path(d).rglob("*") if p.is_file() and p.suffix in(".md",".csv") and p.name not in("brief.md",)}
while time.time()<end:
    e=[entry() for _ in range(rnd.randint(1,3))] if rnd.random()<.3 else entry(); 
    if rnd.random()<.02: e=rnd.choice(W)
    b=state(); 
    try: out=record.save(e); json.dumps(out)
    except BaseException as x: print("RAISED",seed,repr(x)[:300],repr(e)[:600]); import traceback; traceback.print_exc(); break
    n+=1; a=state()
    for f,d in b.items():
        if f not in a: print("LOST",f,repr(e)[:400]); raise SystemExit
        if not a[f].startswith(d): print("CHANGED",f,repr(e)[:400]); raise SystemExit
    outs=out if isinstance(out,list) else [out]
    if not any(o.get("saved") for o in outs) and a!=b: print("WROTE THOUGH NOT SAVED",repr(e)[:500],outs); raise SystemExit
    R_=lacuna.read(cfg)
    if len(R_.errors)>base: print("BAD LINE",R_.errors[-2:],repr(e)[:700]); raise SystemExit
    saved+=sum(bool(o.get("saved")) for o in outs)
    es=e if isinstance(e,list) else [e]
    for o,x in zip(outs,es):
        if isinstance(x,dict) and x.get("action")=="answer" and o.get("saved") and not o.get("already") and "id" in o and str(x.get("result")).upper()!="GAP":
            log,ln=o["id"].rsplit(":",1); t=lacuna.read_text(Path("Sessions")/(log+".md")).splitlines()
            if not t[int(ln)-1].startswith("- "): print("BAD ID",o,t[int(ln)-1]); raise SystemExit
txt="".join(lacuna.read_text(p) for p in Path("Sessions").glob("*.md"))
print("ok seed",seed,"calls",n,"entries saved",saved,"| path kept?", str(V) in txt, "/srv/someone" in txt)
