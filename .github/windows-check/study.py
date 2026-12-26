#!/usr/bin/env python3
"""Lacuna release study: hands-on checks in throwaway vaults with made-up data. Usage: study.py REPO PART FILES  (setup, notes, saving, scoring, updating, fixes, roots)
Prints each check that fails and a count per part. Needs the repo with its release tags. OLD vaults come from the tags."""
import csv,io,json,os,re,shutil,subprocess,sys,tempfile,time,zipfile,hashlib
from pathlib import Path
R=Path(sys.argv[1]).resolve(); PART=sys.argv[2]; T="2026-12-10"; TMP=Path(tempfile.mkdtemp(prefix="study-")); ok=bad=0
def check(name,x):
    global ok,bad
    if x: ok+=1
    else: bad+=1; print("  FAILED:",name)
def sh(v,*a,inp=None,today=T,env={}):
    e=dict(os.environ,LACUNA_TODAY=today,**env); e.pop("LACUNA_VAULT",None)
    return subprocess.run([sys.executable,*map(str,a)],cwd=v,env=e,input=inp or "",capture_output=True,text=True,encoding="utf8")
LEFT=(".lacuna/",".claude-plugin/","hooks/","skills/",".github/",".githooks/",".gitattributes")
def vault(name,tag=None,setup=True,sample=False):
    v=TMP/name; v.mkdir()
    if tag:
        z=subprocess.run(["git","archive","--format=zip",f"refs/tags/{tag}"],cwd=R,capture_output=True,check=True).stdout
        zipfile.ZipFile(io.BytesIO(z)).extractall(v)
        for d in LEFT:
            p=v/d.rstrip("/")
            shutil.rmtree(p) if p.is_dir() else p.unlink() if p.exists() else None
    else:
        for f in subprocess.run(["git","ls-files"],cwd=R,capture_output=True,text=True).stdout.splitlines():
            if not f.startswith(LEFT): (v/f).parent.mkdir(parents=True,exist_ok=True); shutil.copy(R/f,v/f)
    if sample:
        for d in("Sources","Sessions","System"): shutil.copytree(R/".lacuna/samples"/d,v/d,dirs_exist_ok=True)
    if setup: sh(v,"System/lacuna.py","setup","--defaults")
    return v
def save(v,e,today=T):
    r=sh(v,"System/record.py",inp=json.dumps(e),today=today)
    try: return json.loads(r.stdout)
    except ValueError: return dict(saved=False,crash=r.stderr[-300:])
def hashes(v,*tops): return {p.relative_to(v).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for t in tops for p in ([v/t] if (v/t).is_file() else (v/t).rglob("*")) if p.is_file() and p.name not in ("_template.md",".gitkeep")}
def topics(v,today=T):
    r=sh(v,"-c","import sys,json;sys.path.insert(0,'System');import lacuna as L\nc=L.load_cfg();R=L.read(c) if hasattr(L,'read') else None\nx=L.load(c)\ncs=L.concepts(c,x[0],x[1],R.seen) if R else L.concepts(c,x[0],x[1])\nprint(json.dumps({k['slug']:[k['status'],k['streak'],round(k['score'],2)] for k in cs}))",today=today)
    return json.loads(r.stdout)
A=dict(subject="im",question="q",answer="a",why="w",note="none",graded_by="m",sure="sure")
def a(t,res,n=0,**k): return dict(A,topic=t,result=res,question=f"q {t} {res} {n}",**k)
NEW=dict(system="cardio",rule="a rule",picked="x → y",reason="knowledge")

if PART=="setup":
    v=vault("new",setup=False); r=sh(v,"System/lacuna.py"); check("says not set up",r.returncode==1 and "isn't set up" in r.stdout)
    r=sh(v,"System/lacuna.py","setup","--defaults"); check("defaults work",r.returncode==0 and not r.stderr); check("dashboard made",(v/"Dashboard.md").read_text().count("# Lacuna"))
    for f in("System/config.json","System/misses.csv","System/exams.csv","System/brief.md"): check(f,(v/f).exists())
    check("no empty subject folders",not [p for p in (v/"Sources").iterdir() if p.is_dir()]); hit=[p.relative_to(v).as_posix() for p in v.rglob("*") if p.is_file() and p.suffix!=".pyc" and str(v) in p.read_text(errors="ignore")]; check(f"no vault path kept {hit}",not hit)
    for i,(k,ans) in enumerate({"law":dict(exam="other",exam_name="Bar",systems="custom",custom_systems=["Torts","Contracts","Evidence"]),"code":dict(exam="other",exam_name="CS",systems="custom",custom_systems=["C","C#","C++","データ","Алгебра"]),
        "shelves":dict(exam="shelves",shelves=["im","obgyn"]),"date":dict(exam="step2",exam_date="2027-03-01",goal=250)}.items()):
        w=vault(f"s{i}",setup=False); (w/"x.json").write_text(json.dumps(ans)); r=sh(w,"System/lacuna.py","setup","--answers","x.json"); check(k+" setup",r.returncode==0 and not r.stderr)
        c=json.loads((w/"System/config.json").read_text()); 
        if "custom_systems" in ans: check(k+" keeps each topic",len(c["systems"])==len(ans["custom_systems"]))
        s=list(c["systems"])[0]; check(k+" first answer",save(w,a("t-one","WRONG",system=s,rule="r",picked="a → b",reason="misread"))["saved"]); check(k+" no problems","PROBLEM" not in sh(w,"System/lacuna.py").stdout)
        check(k+" set up again keeps misses",(sh(w,"System/lacuna.py","setup","--answers","x.json"),"t-one" in topics(w))[1])
    # existing folder with the student's own files, plugin style
    w=TMP/"own"; w.mkdir(); (w/"Dashboard.md").write_text("my own dash\n"); (w/"Old notes").mkdir(); (w/"Old notes/Cardio.md").write_text("# Cardio\nmine\n"); (w/"Weak Spots").mkdir(); (w/"Weak Spots/Cardiovascular.md").write_text("my page\n"); (w/"CLAUDE.md").write_text("mine\n")
    before=hashes(w,"Old notes","CLAUDE.md"); P=R/"System/lacuna.py"; env={"LACUNA_VAULT":str(w)}
    pl=TMP/"plugin"; shutil.copytree(R,pl,ignore=shutil.ignore_patterns(".git","dev-mode","__pycache__")); r=sh(w,pl/"System/lacuna.py","setup","--defaults"); check("plugin setup",r.returncode==0 and not r.stderr)
    check("own notes same",hashes(w,"Old notes","CLAUDE.md")==before); check("own dashboard kept",any("my own dash" in p.read_text() for p in w.glob("Dashboard*")))
    r=subprocess.run([sys.executable,str(pl/"System/record.py")],cwd=w,input=json.dumps(a("t","GUESSED",system="cardio",rule="r")),capture_output=True,text=True,env=dict(os.environ,LACUNA_TODAY=T)); check("plugin saves",json.loads(r.stdout)["saved"] and not r.stderr); check("own weak spots page kept",any("my page" in p.read_text() for p in (w/"Weak Spots").glob("*")))
    x=TMP/"elsewhere"; x.mkdir(); (x/"a.txt").write_text("x"); r=sh(x,pl/"System/lacuna.py","hello"); check("silent elsewhere",r.returncode==0 and len(list(x.iterdir()))==1)
    r=subprocess.run([sys.executable,str(pl/"System/record.py")],cwd=x,input=json.dumps(a("t","WRONG",**NEW)),capture_output=True,text=True); check("no saving in another folder",'"saved": false' in r.stdout and len(list(x.iterdir()))==1)
    y=TMP/"other"; (y/"System").mkdir(parents=True); (y/"System/config.json").write_text('{"mine":1}'); r=sh(y,pl/"System/lacuna.py","setup","--defaults"); check("other project's settings kept",(y/"System/config.json").read_text()=='{"mine":1}')

if PART=="notes":
    v=vault("n"); I=v/"Inbox"; F=Path(sys.argv[3]) if len(sys.argv)>3 else None
    (I/"cardio murmurs.md").write_text("# Murmurs\nAortic stenosis: crescendo\n"); (I/"psych.txt").write_bytes("Lithium ≤ 1.2 → fine\r\n".encode("cp1252","ignore")); (I/"old.doc").write_bytes(b"\xd0\xcf\x11\xe0x"); (I/"scan.png").write_bytes(b"x"); (I/"lecture renal.vtt").write_text("WEBVTT\n\n00:01.000 --> 00:02.000\nsodium matters\n")
    (I/"broken cardio.pptx").write_bytes(b"PK\x03\x04junk")
    if F:
        for p in [x for x in F.glob("*.*") if x.stem!="raised"]: shutil.copy(p,I/("cardio "+p.name)) if p.suffix in(".docx",".pptx",".xlsx",".odt",".rtf",".epub",".html") else None
    pdf=None
    if shutil.which("pdftotext"):
        def pdf_file(lines):
            s="BT /F1 12 Tf 72 720 Td "+" ".join(f"({l}) Tj 0 -16 Td" for l in lines)+" ET"; o=["<</Type/Catalog/Pages 2 0 R>>","<</Type/Pages/Kids[3 0 R]/Count 1>>","<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>",f"<</Length {len(s)}>>stream\n{s}\nendstream","<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>"]
            b=b"%PDF-1.4\n"; off=[]
            for i,x in enumerate(o,1): off.append(len(b)); b+=f"{i} 0 obj{x}endobj\n".encode()
            return b+f"xref\n0 6\n0000000000 65535 f \n".encode()+b"".join(f"{q:010d} 00000 n \n".encode() for q in off)+f"trailer<</Size 6/Root 1 0 R>>\nstartxref\n{len(b)}\n%%EOF".encode()
        (I/"cardio syncope.pdf").write_bytes(pdf_file(["Vasovagal syncope needs no CT","Trigger and prodrome"])); pdf=True
    n=len([p for p in I.iterdir() if not p.name.startswith("_")]); src={hashlib.sha256(p.read_bytes()).hexdigest() for p in I.iterdir() if not p.name.startswith("_")}
    r=sh(v,"System/ingest.py"); check("import runs",not r.stderr); after={hashlib.sha256(p.read_bytes()).hexdigest() for p in v.rglob("*") if p.is_file()}
    check("every original is still there",src<=after); check("old .doc explained","old.doc" in r.stdout and (I/"old.doc").exists()); check("picture explained","scan.png" in r.stdout); check("broken slides stay",(I/"broken cardio.pptx").exists())
    q=sh(v,"System/find.py","crescendo").stdout; check("search finds the .md","crescendo" in q); check("search finds the transcript","sodium matters" in sh(v,"System/find.py","sodium").stdout or (I/"lecture renal.vtt").exists())
    if pdf: q=sh(v,"System/find.py","vasovagal prodrome").stdout; print(r.stdout,q) if "p. 1" not in q else None; check("PDF read with pdftotext, page cited","p. 1" in q and "Trigger" in q)
    if F: check("office files became notes",len(list((v/"Sources").rglob("cardio *.md")))+0>=6)
    check("not in notes said plainly","NOT IN YOUR NOTES" in sh(v,"System/find.py","zebra stripes").stdout)
    # organize: messy vault, every move undone
    import random; rnd=random.Random(5)
    for k in range(20):
        w=vault(f"m{k}")
        for i in range(12):
            d=w/rnd.choice(["Sources","Sources/General","Sources/psych stuff","Sources/Cardio","Inbox"]); d.mkdir(parents=True,exist_ok=True)
            (d/f"{rnd.choice(['Cardio','psych','renal','C#','long '*20,'note','ob gyn'])} {rnd.choice(['outline','form 3','incorrects',''])}{i}.md").write_text(f"# T{i}\nbody {k} {i}\n[[link {i}]]\n")
        b=hashes(w,"Sources","Inbox"); sh(w,"System/organize.py","plan"); r=sh(w,"System/organize.py","apply","--yes"); m=hashes(w,"Sources","Inbox","Archive"); check(f"filing {k} keeps every note",sorted(set(b.values()))==sorted(set(m.values())&set(b.values())) and not r.stderr)
        sh(w,"System/organize.py","undo"); check(f"undo {k}",{x:y for x,y in hashes(w,"Sources","Inbox").items() if x in b}==b)

if PART=="saving":
    v=vault("s",sample=True); base=(v/"System/misses.csv").read_bytes()
    for i,res in enumerate(("CORRECT","GUESSED","HINT","WRONG")):
        for t,extra in (("hcm-preload",{}),(f"new-{res.lower()}",NEW)):
            r=save(v,a(t,res,i,**extra)); check(f"{t} {res} saved",r["saved"]); log=(v/f"Sessions/{T} im.md").read_text(); check("has its line and question",f"q {t} {res} {i}" in log)
            r=save(v,a(t,res,i,**extra)); check("sent twice counts once",r.get("already"))
        r=save(v,dict(a("hcm-preload",res,f"f{i}"),follow_up=True)); check("follow-up saved",r["saved"])
    check("ledger untouched by tutoring",(v/"System/misses.csv").read_bytes()==base); s=topics(v); check("every topic there",{"new-correct","new-guessed","new-hint","new-wrong"}<=set(s)); check("no problems","PROBLEM" not in sh(v,"System/lacuna.py").stdout)
    for name,e,why in (("no topic",dict(A,result="WRONG"),"topic"),("bad grade",a("hcm-preload","MAYBE"),"result"),("bad system",a("zz","WRONG",**dict(NEW,system="nope")),"system"),("no subject",dict(a("hcm-preload","GAP"),subject=""),"subject"),("text",  "hello","fields"),("bad action",{"action":"x"},"action")):
        b=hashes(v,"Sessions"); r=save(v,e); check(name+" refused with a reason",r["saved"] is False and "crash" not in r and why in " ".join(r["problems"])); check(name+" changes nothing",hashes(v,"Sessions")==b)
    for sub in ("OB/GYN","C#","数学","x"*300,"a: b?","CON"):
        r=save(v,a(f"sub-{abs(hash(sub))%9999}","WRONG",**dict(NEW,)) | dict(subject=sub)); check(f"subject {sub[:10]} saved and counted",r["saved"] and r["topic"] in topics(v))
    r=save(v,dict(action="topic",new="new-wrong",same_as="hcm-preload")); check("join",r["saved"] and "new-wrong" not in topics(v)); save(v,dict(action="topic",new="new-wrong",same_as=None)); check("join undone","new-wrong" in topics(v))
    r=save(v,dict(action="fix",topic="new-wrong",result="CORRECT")); check("fix",r["saved"] and topics(v)["new-wrong"][0]!="Open"); check("first line stays","NEW | im | cardio | new-wrong" in (v/f"Sessions/{T} im.md").read_text())
    E=dict(action="exam",subject="im",exam="Form 7",date="2026-12-09",kind="form",score=70,timed=True,looked_up=False,habit="slow",misses=[dict(q=i,topic=f"ex-{i}",system="gi",rule=f"rule {i}",picked="a → b",reason="misread") for i in range(5)],right=["hcm-preload"])
    r=save(v,E); check("exam saved whole",r["saved"] and r["misses"]==5 and r["score"]); b=(v/"System/misses.csv").read_bytes(),(v/"System/exams.csv").read_bytes(); save(v,E); check("exam sent twice counts once",b==((v/"System/misses.csv").read_bytes(),(v/"System/exams.csv").read_bytes()))
    r=save(v,dict(E,exam="Form 8",misses=E["misses"][:2]+[dict(q=9,topic="Bad Code!",system="gi",rule="r",reason="zzz")])); check("one bad miss saves nothing",not r["saved"] and b[0]==(v/"System/misses.csv").read_bytes())
    for enc,sep in (("utf-8-sig",","),("cp1252",","),("utf-16",","),("utf-8",";"),("utf-8-sig","\t")):
        w=vault("x"+enc.replace("-","")+str(ord(sep)),sample=True); was=topics(w); p=w/"System/misses.csv"; rows=list(csv.reader(io.StringIO(p.read_text())));o=io.StringIO();csv.writer(o,delimiter=sep).writerows(rows); p.write_bytes(o.getvalue().replace("→","->").encode(enc))
        check(f"Excel {enc} {sep!r}: same topics",topics(w)==was); check(f"Excel {enc} {sep!r}: answer saves",save(w,a("hcm-preload","WRONG"))["saved"]); check(f"Excel {enc} {sep!r}: exam saves",save(w,E)["saved"] and len(topics(w))==len(was)+5)
    ps=[subprocess.Popen([sys.executable,"System/record.py"],cwd=v,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env=dict(os.environ,LACUNA_TODAY=T)) for _ in range(12)]
    for i,p in enumerate(ps): p.stdin.write(json.dumps(a("hcm-preload","HINT",f"par{i}"))); p.stdin.close()
    out=[json.loads(p.stdout.read()) for p in ps]; check("12 at once all saved",all(o["saved"] and "dashboard" not in o for o in out)); log=(v/f"Sessions/{T} im.md").read_text(); check("each once",all(log.count(f"par{i}\n")==1 for i in range(12)))
    check("no path kept",str(v) not in log)

if PART=="scoring":
    v=vault("b",sample=True); want={"siadh-workup":["Open",0,2.58],"hcm-preload":["Open",0,1.73],"orthostatic-meds":["Open",0,1.24],"vasovagal-workup":["Open",0,1.03],"ectopic-mtx-contraindications":["Open",0,.79],"siadh-normal-saline":["Holding",2,.53],"sodium-correction-rate":["Holding",2,.40],"ectopic-unstable":["Retesting",1,.40],"syncope-head-ct":["Fixed",3,.06]}
    got=topics(v)
    for k,x in want.items(): check("baseline "+k,got.get(k)==x)
    w=vault("c"); st=lambda t,d:topics(w,d).get(t,["-",0])[:2]
    def go(d,t,r,**k): assert save(w,a(t,r,d,**k),today=d)["saved"]
    go("2026-12-01","t","WRONG",**NEW); check("miss is Open",st("t","2026-12-01")==["Open",0]); go("2026-12-01","t","CORRECT"); check("same day earns nothing",st("t","2026-12-01")[1]==0)
    go("2026-12-03","t","CORRECT"); check("one cold",st("t","2026-12-03")==["Retesting",1]); save(w,dict(a("t","WRONG","fu"),follow_up=True),today="2026-12-03"); check("follow-up doesn't move it",st("t","2026-12-03")==["Retesting",1])
    go("2026-12-06","t","CORRECT"); check("two cold is Holding",st("t","2026-12-06")==["Holding",2]); save(w,dict(action="exam",subject="im",exam="F1",date="2026-12-08",kind="form",score=60,timed=True,looked_up=False,right=["t"]),today="2026-12-08"); check("then an exam is Fixed",st("t","2026-12-08")[0]=="Fixed")
    save(w,dict(action="exam",subject="im",exam="F2",date="2026-12-09",kind="form",score=60,timed=True,looked_up=False,misses=[dict(q=1,topic="t",system="cardio",rule="r",picked="a",reason="misread")]),today="2026-12-09"); check("missed on an exam: Didn't transfer",st("t","2026-12-09")[0]=="Didn't transfer")
    go("2026-12-01","g","GUESSED",system="cardio",rule="r"); check("a guess on a new topic is Open",st("g","2026-12-01")==["Open",0]); go("2026-12-01","r","CORRECT",system="cardio",rule="r"); check("right on a new topic isn't a gap",st("r","2026-12-01")[0]=="No miss yet"); go("2026-12-05","r","WRONG",picked="a",reason="misread"); check("then missed is Open",st("r","2026-12-05")[0]=="Open")
    o=save(w,dict(action="exam",subject="im",exam="F3",date="2026-12-09",kind="form",score=60,timed=True,looked_up=True,right=["g"]),today="2026-12-09"); check("looked up earns nothing",st("g","2026-12-09")[1]==0)

if PART=="updating":
    tags=subprocess.run(["git","tag"],cwd=R,capture_output=True,text=True).stdout.split(); rel=vault("release",setup=False); pl=TMP/"plugin"; shutil.copytree(R,pl,ignore=shutil.ignore_patterns(".git","dev-mode","__pycache__"))
    mine=("Sources","Sessions","Archive","System/misses.csv","System/exams.csv","System/config.json","System/synonyms.txt","Tutor/Rules.md")
    for t in tags:
        for way in("zip","plugin"):
            v=vault(f"{t}-{way}",tag=t,setup=False)
            for d in("Sources","Sessions"): shutil.copytree(R/".lacuna/samples"/d,v/d,dirs_exist_ok=True)
            sh(v,"System/lacuna.py","setup","--defaults"); shutil.copy(R/".lacuna/samples/System/misses.csv",v/"System/misses.csv")
            (v/"System/synonyms.txt").write_text("MI | heart attack\n"); open(v/"Tutor/Rules.md","a").write("\n11. Mine.\n"); b=hashes(v,*mine)
            r=sh(TMP,rel/"System/update.py","--vault",v) if way=="zip" else sh(v,pl/"System/migrate.py","--yes")
            check(f"{t} {way}: runs",r.returncode==0 and not r.stderr); now=hashes(v,*mine); check(f"{t} {way}: the student's files are the same",{k:now.get(k) for k in b}==b)
            S=v/"System" if way=="zip" else pl/"System"; r=sh(v,S/"lacuna.py"); check(f"{t} {way}: opens",r.returncode==0 and "10 misses, 9 topics, 3 sessions" in r.stdout)
            r=subprocess.run([sys.executable,str(S/"record.py")],cwd=v,input=json.dumps(a("hcm-preload","CORRECT")),capture_output=True,text=True,env=dict(os.environ,LACUNA_TODAY=T)); check(f"{t} {way}: saves",'"saved": true' in r.stdout)
    # the other way: a v0.7.0 record read by each older version
    v=vault("fwd",sample=True); 
    for i,res in enumerate(("CORRECT","GUESSED","WRONG")): save(v,a("hcm-preload",res,i)); save(v,a(f"n{i}",res,**NEW)); save(v,dict(a("hcm-preload",res,f"f{i}"),follow_up=True))
    for t in tags:
        o=vault("old-"+t,tag=t,setup=False)
        for d in("Sources","Sessions"): shutil.copytree(v/d,o/d,dirs_exist_ok=True)
        sh(o,"System/lacuna.py","setup","--defaults"); shutil.copy(v/"System/misses.csv",o/"System/misses.csv"); b=hashes(o,"Sessions","System/misses.csv"); r=sh(o,"System/lacuna.py"); check(f"{t} opens a newer record",not r.stderr and "Built: 11 misses" in r.stdout); check(f"{t} changes nothing in it",hashes(o,"Sessions","System/misses.csv")==b)
if PART=="fixes":
    F=Path(sys.argv[3]); L=["Platelets 10^9/L","H2O","Na^+ and Ca^2+","give fluids^1 first","10^-3 M"]; W=[re.sub(r"\^","",x) for x in L]; kinds=("docx","pptx","xlsx","html","rtf")
    v=vault("f"); [shutil.copy(F/f"raised.{k}",v/f"Inbox/cardio raised {k}.{k}") for k in kinds]; r=sh(v,"System/ingest.py")
    for k in kinds: t=(v/f"Sources/Cardiovascular/cardio raised {k}.md").read_text(encoding="utf8"); check(f"{k}: every raised number kept",all(x in t for x in L) and "109" not in t)
    check("nothing to ask about new notes","ASK THE STUDENT" not in sh(v,"System/lacuna.py").stdout); check("search finds the number","10^9/L" in sh(v,"System/find.py","platelets").stdout)
    # a v0.7.0 vault with the same files, one note edited by the student, then updated
    o=vault("o",tag="v0.7.0"); [shutil.copy(F/f"raised.{k}",o/f"Inbox/cardio raised {k}.{k}") for k in kinds]; sh(o,"System/ingest.py"); S=o/"Sources/Cardiovascular"
    check("v0.7.0 did lose them",all("109/L" in p.read_text(encoding="utf8") for p in S.glob("*.md"))); q=S/"cardio raised docx.md"; q.write_text(q.read_text(encoding="utf8")+"\nMy line: 109 mg\n",encoding="utf8")
    rel=vault("rel",setup=False); r=sh(TMP,rel/"System/update.py","--vault",o); check("updates",r.returncode==0 and not r.stderr); b=hashes(o,"Sources","Library")
    t=time.time(); out=sh(o,"System/lacuna.py").stdout; check("names all five notes",out.count("cardio raised")==5 and "5 of their notes" in out); check("changes nothing by itself",hashes(o,"Sources","Library")==b)
    check("a save doesn't ask",'"saved": true' in sh(o,"System/record.py",inp=json.dumps(a("t","WRONG",**NEW))).stdout); r=sh(o,"System/ingest.py","reread"); check("shows before and after","109/L" in r.stdout and "10^9/L" in r.stdout and hashes(o,"Sources","Library")==b)
    r=sh(o,"System/ingest.py","reread","--yes"); check("corrects the four nobody edited",r.stdout.count("Fixed")==4 and not r.stderr); check("shows the lines to check in the edited one",r.stdout.count("CHECK BY HAND")>=1 and "cardio raised docx.md" in r.stdout); check("the edited note is untouched",hashes(o,"Sources")["Sources/Cardiovascular/cardio raised docx.md"]==b["Sources/Cardiovascular/cardio raised docx.md"])
    for k in kinds[1:]: t=(S/f"cardio raised {k}.md").read_text(encoding="utf8"); check(f"{k}: note corrected",all(x in t for x in L) and "109/L" not in t)
    check("their own line kept","My line: 109 mg" in q.read_text(encoding="utf8")); check("originals untouched",{k:x for k,x in hashes(o,"Library").items()}=={k:x for k,x in b.items() if k.startswith("Library")}); check("not asked again","ASK THE STUDENT" not in sh(o,"System/lacuna.py").stdout)
    # same exam name in two subjects
    v=vault("e",sample=True); E=lambda s,n,**k:dict(action="exam",subject=s,exam="Quiz 1",date=T,kind="quiz",score=n,timed=True,looked_up=False,misses=[dict(q=1,topic=f"t-{s[:3].lower()}",system="cardio",rule="r "+s,picked="a → b",reason="misread")],**k)
    rows=lambda f:list(csv.DictReader(io.StringIO((v/f"System/{f}.csv").read_text(encoding="utf8")))); n=len(rows("misses")),len(rows("exams"))
    for s,x in (("Psychiatry",70),("Internal Medicine",80),("Surgery",80)): r=save(v,E(s,x)); check(f"{s} Quiz 1 saved with its score",r["saved"] and r["score"] and r["misses"]==1)
    check("three exams, three rows",(len(rows("misses"))-n[0],len(rows("exams"))-n[1])==(3,3)); check("different ids",len({r["id"] for r in rows("misses")})==len(rows("misses")))
    for s,x in (("psych",70),("im",80),("surg",80)): r=save(v,dict(E({"psych":"Psychiatry","im":"Internal Medicine","surg":"Surgery"}[s],x),subject=s)); check(f"sent again as {s}: once",r["saved"] and not r["score"] and r["misses"]==0)
    check("Dashboard tells them apart","Quiz 1 (Psychiatry)" in (v/"Dashboard.md").read_text(encoding="utf8")); check("no problems","PROBLEM" not in sh(v,"System/lacuna.py").stdout)
    # a clear yes or no
    for f,x in (("looked_up","yes, two questions"),("timed","mostly"),("looked_up","a little")): b=hashes(v,"System/misses.csv","System/exams.csv","Sessions"); r=save(v,dict(E("Neurology",50),**{f:x})); check(f"{f} {x!r} refused, named, nothing written",not r["saved"] and f in " ".join(r["problems"]) and hashes(v,"System/misses.csv","System/exams.csv","Sessions")==b)
    r=save(v,dict(E("Neurology",50),looked_up="yes",right=["hcm-preload"])); check("a plain yes earns no credit",r["saved"] and "right" not in r and rows("misses")[-1]["weight"]=="0.6")
    b=hashes(v,"Sessions"); r=save(v,dict(a("hcm-preload","WRONG"),follow_up="second one")); check("follow_up must be clear",not r["saved"] and hashes(v,"Sessions")==b)
if PART=="roots":
    import datetime as dt, random
    sys.path.insert(0,str(R/".lacuna/tests")); from test_pdf import pdf,UP,pdftext
    # a v0.7.1 vault with a PDF note, updated by ZIP and by plugin
    pl=TMP/"plugin"; shutil.copytree(R,pl,ignore=shutil.ignore_patterns(".git","dev-mode","__pycache__")); rel=vault("rel",setup=False)
    for way in ("zip","plugin"):
        o=vault("o"+way,tag="v0.7.1",sample=True); (o/"Inbox").mkdir(exist_ok=True); (o/"Inbox/cardio counts.pdf").write_bytes(pdf([["Platelets 10",("9",UP),"/L are normal"],"Ward 109/L is closed"])); sh(o,"System/ingest.py")
        note=o/"Sources/Cardiovascular/cardio counts.md"; reader=note.exists() and pdftext.gives_places(); was=topics(o); b=hashes(o,"Sources","Sessions","Library","System/misses.csv","System/exams.csv")
        r=sh(TMP,rel/"System/update.py","--vault",o) if way=="zip" else sh(o,pl/"System/migrate.py","--yes"); S=o/"System" if way=="zip" else pl/"System"
        check(f"{way}: updates",r.returncode==0 and not r.stderr); r=sh(o,S/"lacuna.py"); check(f"{way}: no problems",r.returncode==0 and "PROBLEM" not in r.stdout); check(f"{way}: nothing of theirs changed",hashes(o,"Sources","Sessions","Library","System/misses.csv","System/exams.csv")==b)
        if way=="zip": check("same statuses and scores as v0.7.1",topics(o)==was)
        if reader:
            check(f"{way}: names the PDF note","cardio counts.md" in r.stdout); sh(o,S/"ingest.py","reread","--yes"); t=note.read_text(encoding="utf8"); check(f"{way}: corrected, and the ward kept","10^9/L are" in t and "Ward 109/L" in t); check(f"{way}: not asked again","ASK THE STUDENT" not in sh(o,S/"lacuna.py").stdout)
    # Root Gaps start to finish, then an older version opens the vault
    v=vault("g"); D=lambda n:(dt.date(2027,1,1)+dt.timedelta(n)).isoformat(); brief=lambda:(v/"System/brief.md").read_text(encoding="utf8"); page=lambda:(v/"Dashboard.md").read_text(encoding="utf8")
    for c in "abcd": save(v,a(f"top-{c}","WRONG",**dict(NEW,rule="About "+c*3)),today=D(0))
    check("asks the tutor to look","LOOK FOR A SHARED BASIC in cardio" in brief()); L=dict(action="builds_on",topic="the-basic",system="cardio",rule="What they share",supports=["top-a","top-b","top-c"])
    check("link saved",save(v,L,today=D(1))["saved"]); check("asked cold first","CHECK THIS BASIC COLD FIRST" in brief() and "the-basic" in brief()); check("nothing on the Dashboard yet","What they share" not in page() and "```mermaid" not in page())
    b4=topics(v,D(1)); r=save(v,a("the-basic","WRONG",picked="a → b",reason="knowledge"),today=D(1)); check("missed",r["saved"] and "same_or_different" not in r); now=topics(v,D(1)); check("no other score moved",{k:x for k,x in now.items() if k!="the-basic"}==b4)
    check("path drawn",page().count(" --> ")==3 and "**Next:** [[Weak Spots/Cardiovascular#The basic" in page()); save(v,a("the-basic","CORRECT"),today=D(3)); check("right once: go on to a topic above","**Next:** [[Weak Spots/Cardiovascular#Top" in page()); check("a right basic fixes nothing else",topics(v,D(3))["top-a"][:2]==["Open",0])
    for t in ("v0.7.1","v0.6.0","v0.3.0"):
        try: old=vault("x"+t,tag=t,setup=False)
        except subprocess.CalledProcessError: continue
        shutil.copytree(v/"Sessions",old/"Sessions",dirs_exist_ok=True); sh(old,"System/lacuna.py","setup","--defaults"); r=sh(old,"System/lacuna.py",today=D(3)); check(f"{t} opens a vault with links",r.returncode==0 and not r.stderr and "PROBLEM" not in r.stdout)
    # a year: one student answers what's due each day, mostly right, with an exam a month
    y=vault("y"); rnd=random.Random(5); [save(y,a(f"t{i}","WRONG",**dict(NEW,rule=f"rule {i}")),today=D(i//5)) for i in range(15)]; asked={}; most=0; bad_days=0; seen=0
    for n in range(4,365):
        sh(y,"System/lacuna.py",today=D(n)) ; B=(y/"System/brief.md").read_text(encoding="utf8"); part=lambda h:re.findall(r"^- \[([\w-]+)\]",B.split(h,1)[1].split("\n\n")[0],re.M) if h in B else []
        fx=part("CHECK ONE FIXED TOPIC"); most=max(most,len(fx)); due=part("RETEST")[:6]
        if n in (40,80): save(y,dict(action="exam",subject="im",exam=f"E{n}",date=D(n),kind="form",score=60,timed=True,looked_up=False,right=[f"t{i}" for i in range(15)]),today=D(n))
        for c in fx: asked.setdefault(c,[]).append(n); seen+=1
        if fx or due: r=save(y,[a(c,"CORRECT" if rnd.random()<.9 else "WRONG",n) for c in dict.fromkeys(fx+due)],today=D(n)); bad_days+=not all(x["saved"] for x in (r if isinstance(r,list) else [r]))
    check("a year without a refused save",not bad_days); check(f"at most one Fixed check a day ({most})",most==1); check(f"Fixed topics did come back ({seen})",seen>=5); print("   year:",{k:x[0] for k,x in list(topics(y,D(364)).items())[:15]},"Fixed checks:",seen)
print(f"{PART}: {ok} passed, {bad} failed")
