#!/usr/bin/env python3
"""Missing Link: a basic that several of the student's open topics rest on, and the study path that makes.

The tutor suggests a basic, the student is asked it cold, and only a wrong, guessed or hinted answer makes it a gap. A link
changes the order topics are listed in, never a score: a right answer on a basic says nothing about the topics above it.
Links are lines in Sessions/_builds-on.md. The last line about a basic counts. record.py writes them."""
import datetime as dt

FILE = "Sessions/_builds-on.md"     # the "_" keeps older versions from reading it as a log
OPEN = ("Open", "Didn't transfer")
LOOK_AGAIN = 7                      # days before the tutor looks through one system again
LOOK_AT = 3                         # open topics in a system before it's worth looking
SHOWN = 3                           # paths on the Dashboard
IN_ONE = 12                         # topics in one picture


def read(text, name, clean=str.strip):
    """({basic: dict(system, rule, supports, no, codes)}, {system: the last day someone looked}, [lines that can't be read]),
    with today's name for every topic. The last line about a code counts. Two basics that were joined later are one: it keeps
    what rests on either, and a no to one is a no."""
    said, looked, odd = {}, {}, []
    for n, line in enumerate(text.splitlines(), 1):
        kind, *f = [x.strip() for x in clean(line).lstrip("-* ").rstrip("| ").split("|")]
        if kind == "BUILDS-ON" and len(f) == 4 and all(f):
            said[f[0]] = dict(system=f[1], rule=f[2], no=False, supports=[x.strip() for x in f[3].split(",") if x.strip()])
        elif kind == "NO" and f and f[0]:
            said[f[0]] = dict(said.get(f[0]) or dict(system="", rule="", supports=[]), no=True)
        elif kind == "LOOKED" and len(f) >= 2:
            try:
                looked[f[1]] = max(dt.date.fromisoformat(f[0]), looked.get(f[1], dt.date.min))
            except ValueError:
                odd.append(n)
        elif kind in ("BUILDS-ON", "NO", "LOOKED"):
            odd.append(n)
    links = {}
    for raw, v in said.items():
        code = name(raw)
        old = links.get(code) or dict(system="", rule="", supports=[], no=False, codes=[])
        own = v if name(raw) == raw or not old["rule"] else old                              # the name it goes by now says what it is
        links[code] = dict(system=own["system"], rule=own["rule"], no=old["no"] or v["no"], codes=[*old["codes"], raw],
                           supports=[x for x in dict.fromkeys([*old["supports"], *(name(x) for x in v["supports"])]) if x != code])
    return links, looked, odd


def rests_on_itself(basic, supports, links):
    """Whether these links would lead from a basic back to itself."""
    seen, todo = set(), list(supports)
    while todo:
        x = todo.pop()
        if x == basic:
            return True
        if x not in seen:
            seen.add(x)
            link = links.get(x)
            todo += link["supports"] if link and not link["no"] else []
    return False


def shown(links, cs):
    """{basic: [topics on it]} the student can see: only once they've missed the basic, so a cold question stays cold."""
    known = {c["slug"] for c in cs}
    out = {b: [x for x in v["supports"] if x in known] for b, v in links.items() if b in known and not v["no"]}
    return {b: s for b, s in out.items() if s}


def in_order(live, links, cs):
    """Topics to drill, each open basic just above the first topic that rests on it. Nothing else moves."""
    out, by = list(live), {c["slug"]: c for c in live}
    rests = {b: s for b, s in shown(links, cs).items() if b in by and by[b]["status"] in OPEN}
    for _ in rests:                                      # a basic under a basic may need another round
        before = list(out)
        for b, s in rests.items():
            at = min((i for i, c in enumerate(out) if c["slug"] in s), default=len(out))
            if at < out.index(by[b]):
                out.remove(by[b])
                out.insert(at, by[b])
        if out == before:
            break
    return out


def to_check(links, every, live, asked_today):
    """The one new basic to ask cold today, or None. The one under the student's most important gap comes first.
    `asked_today` holds the codes as they were saved, so a basic joined to another topic since still counts."""
    if any(x in asked_today for b, v in links.items() for x in (b, *v["codes"])):
        return None
    known, rank = {c["slug"] for c in every}, {c["slug"]: i for i, c in enumerate(live) if c["status"] in (*OPEN, "Retesting")}
    waiting = [(min(rank[x] for x in v["supports"] if x in rank), b) for b, v in links.items()
               if not v["no"] and b not in known and any(x in rank for x in v["supports"])]
    return min(waiting)[1] if waiting else None


def to_look(links, looked, cs, today):
    """The system most worth looking through for a shared basic, as (system, its open topics), or None.
    One a day: a session that just looked isn't sent to look again."""
    if today in looked.values():
        return None
    linked = {x for b, v in links.items() if not v["no"] for x in (b, *v["supports"])}
    by = {}
    for c in cs:
        if c["status"] in OPEN and c["slug"] not in linked:
            by.setdefault(c["system"], []).append(c)
    ready = [(sum(c["score"] for c in g), s) for s, g in by.items()
             if len(g) >= LOOK_AT and not (s in looked and 0 <= (today - looked[s]).days < LOOK_AGAIN)]
    return (max(ready)[1], by[max(ready)[1]]) if ready else None


def state(c):
    return {"Open": "open", "Didn't transfer": "open again", "Fixed": "fixed"}.get(c["status"]) or f"{c['streak']} cold right"


def paths(links, cs, live):
    """Each study path: a basic, the topics that rest on it, and any basic under those, as one group.
    [dict(topics, on=[(basic, topic)], next, why)], the most important first. A path with nothing left to fix is left out."""
    by, rests, rank = {c["slug"]: c for c in cs}, shown(links, cs), {c["slug"]: i for i, c in enumerate(live)}
    groups = []
    for b, s in rests.items():
        mine = {b, *s}
        for g in [g for g in groups if g & mine]:
            groups.remove(g)
            mine |= g
        groups.append(mine)
    out = []
    for g in groups:
        left = [by[x] for x in g if by[x]["status"] != "Fixed"]
        if not left:
            continue
        under = {x: [b for b in rests if x in rests[b]] for x in g}
        ready = [c for c in left if c["status"] in OPEN and not any(by[b]["status"] in OPEN for b in under[c["slug"]])]
        if not ready:                                    # nothing open, or a loop that joining two topics made
            ready = [c for c in left if c["status"] in OPEN]
        nxt = min(ready, key=lambda c: rank[c["slug"]]) if ready else min(left, key=lambda c: (c["due"], rank[c["slug"]]))
        keep = sorted(g, key=lambda x: (x != nxt["slug"], x not in rests, rank.get(x, len(rank))))[:IN_ONE]
        on = [(by[b], by[x]) for b in sorted(rests, key=lambda b: rank.get(b, len(rank))) for x in sorted(rests[b], key=lambda x: rank.get(x, len(rank))) if b in keep and x in keep]
        out.append(dict(topics=[by[x] for x in keep], on=on, next=nxt, more=len(g) - len(keep), under=[by[b] for b in under[nxt["slug"]]],
                        above=[by[x] for x in rests.get(nxt["slug"], []) if by[x]["status"] in OPEN], open=bool(ready), rank=min(rank[c["slug"]] for c in left)))
    return sorted(out, key=lambda p: p["rank"])


def why(p, nice):
    """Why this topic is next, in one sentence."""
    c, n = p["next"], len(p["above"])
    if not p["open"]:
        return f"Nothing on this path is open. Its next cold retest is {nice(c['due'])}."
    if n:
        return f"{n} open topic{'s rest' if n != 1 else ' rests'} on it."
    held = [b["name"] for b in p["under"] if b["status"] not in OPEN]
    return f"You've got {' and '.join(held)} right cold, so now use it here." if held else "It's the most important one still open here."


def picture(p):
    """The path as a Mermaid drawing, which Obsidian shows as boxes and arrows: basics on the left."""
    def words(s):
        for a, b in (("#", "#35;"), ('"', "#quot;"), ("<", "#lt;"), (">", "#gt;"), ("`", "'"), ("\\", "/")):
            s = s.replace(a, b)
        return s
    ids = {c["slug"]: f"t{i}" for i, c in enumerate(p["topics"])}
    out = ["```mermaid", "flowchart LR"]
    for c in p["topics"]:
        look = "next" if c is p["next"] else "fixed" if c["status"] == "Fixed" else "open" if c["status"] in OPEN else "going"
        out.append(f"{ids[c['slug']]}[\"{words(c['name'])}<br/>{state(c)}{' · do this next' if look == 'next' else ''}\"]:::{look}")
    out += [f"{ids[a['slug']]} --> {ids[b['slug']]}" for a, b in p["on"]]
    return out + ["classDef next fill:#6d4aff,stroke:#6d4aff,color:#ffffff", "classDef open fill:#fde8e8,stroke:#d64545,color:#3b1010",
                  "classDef going fill:#fff4d6,stroke:#c98a00,color:#3d2a00", "classDef fixed fill:#dff5e6,stroke:#2f9e5b,color:#0f3a20", "```"]


def section(links, cs, live, link, nice):
    """The Dashboard's Missing Link part."""
    found = paths(links, cs, live)
    if not found:
        return []
    L = ["## Missing Link", "", "One concept can sit behind several of your misses. Fix the left side first; the topics on the right rest on it.", ""]
    for p in found[:SHOWN]:
        L += picture(p) + ["", f"**Next:** {link(p['next'])}. {why(p, nice)}", ""]
        L += [f"*{p['more']} more topic{'s' if p['more'] != 1 else ''} on this path.*", ""] if p["more"] else []
    return L + ([f"*{len(found) - SHOWN} more on the Weak Spots pages.*", ""] if len(found) > SHOWN else [])


def for_brief(links, looked, every, live, asked_today, today, tests, nice):
    """What the tutor needs: the basic to ask cold, the paths in words, and where to look for a new one."""
    cs, b = [c for c in every if c["status"] != "No miss yet"], []
    code = to_check(links, every, live, asked_today)
    if code:
        v = links[code]
        b += ["", "CHECK THIS BASIC COLD FIRST (one question, no warning, and don't say what rests on it until it's saved)",
              f"- [{code}] {v['rule']} UNDER: {', '.join(x for x in v['supports'] if any(c['slug'] == x for c in cs))}."]
    found = paths(links, cs, live)
    if found:
        b += ["", "STUDY PATHS (tell the student where they are on one, and draw it when they ask what to study)"]
        for p in found[:SHOWN]:
            by = {}
            for low, high in p["on"]:
                by.setdefault(low["slug"], (low, []))[1].append(f"{high['name']} ({state(high)})")
            b.append("- " + "; ".join(f"{low['name']} ({state(low)}) is under: {', '.join(tops)}" for low, tops in by.values())
                     + f". NEXT: [{p['next']['slug']}] {why(p, nice)}")
    look = to_look(links, looked, cs, today)
    if look:
        s, topics = look
        b += ["", f"LOOK FOR A SHARED BASIC in {s} (once this session, after the retests; the tutor skill says how)"]
        b += [f"- [{c['slug']}] {tests(c)}" for c in topics[:25]]
        right = [c["slug"] for c in every if c["system"] == s and c["status"] not in OPEN]
        b += [f"Already right, so not these: {', '.join(right[:40])}"] if right else []
    return b
