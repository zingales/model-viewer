"""Work out a model's history from its versions: what each was made from, which options were picked, and step labels.
Version keys: "from" (name of the version it was made from; left out = the one before it; null = from scratch), "choice" (what the options are about),
"reference": true (something to compare with, such as a finished render; not a step in the work), "picked": true (this option won), "current": true (the main line ends here; otherwise the last version).
Labels: 1, 2, 3 along the main line; options made from step 2 are 2A, 2B, 2C, and options made from 2B are 2B1, 2B2; work that carried on from an unused option is 2A-1, 2A-2."""

def history(V):
    names = [v["name"] for v in V]; P = []
    if len(set(names)) != len(names): raise SystemExit("two versions have the same name: " + ", ".join(sorted({n for n in names if names.count(n) > 1})))
    ref = [bool(v.get("reference")) for v in V]
    for i, v in enumerate(V):
        if ref[i]: P.append(-1)
        elif "from" not in v: P.append(max((k for k in range(i) if not ref[k]), default=-1))
        elif v["from"] is None: P.append(-1)
        elif v["from"] in names[:i] and not ref[names.index(v["from"])]: P.append(names.index(v["from"]))
        else: raise SystemExit(f'{v["name"]}: "from" says {v["from"]!r}, which must be a version listed above it, and not a reference')
    def groups(p):
        g = {}
        for i, q in enumerate(P):
            if q == p and not ref[i]: g.setdefault(V[i].get("choice", ""), []).append(i)
        return g
    group = lambda i: groups(P[i])[V[i].get("choice", "")]
    named = lambda i: bool(V[i].get("choice")) or len(group(i)) > 1
    for i in range(len(V)):
        if not ref[i] and sum(bool(V[k].get("picked")) for k in group(i)) > 1: raise SystemExit(f"more than one picked option beside {names[i]}")
    tip = next((i for i, v in enumerate(V) if v.get("current")), max((i for i in range(len(V)) if not ref[i]), default=-1))
    if tip >= 0 and not V[tip].get("current") and named(tip): tip = next((k for k in group(tip) if V[k].get("picked")), tip if len(group(tip)) == 1 else P[tip])
    main = set()
    while tip >= 0: main.add(tip); tip = P[tip]
    out = [None] * len(V)
    def walk(p, n, pre, own=""):
        G = groups(p); kids = [k for g in G.values() for k in g]
        go = next((k for k in kids if k in main), None)
        if go is None and p not in main: go = next((k for k in kids if V[k].get("picked")), kids[0] if len(kids) == 1 else None)
        letter = 0
        for ks in sorted(G.values(), key=lambda ks: go in ks):          # the set the main line goes on from comes last, as on the page
            won = next((k for k in ks if k in main), next((k for k in ks if V[k].get("picked")), None))
            if any(V[k].get("picked") and k != won for k in ks): raise SystemExit(f"{names[won]} was continued, but another option beside it is marked picked")
            for k in ks:
                option = named(k) or (len(kids) > 1 and k != go)
                if option:
                    a = letter; lab = ""; letter += 1
                    if own[-1:].isalpha(): lab = str(letter)        # options of option 2B are 2B1, 2B2, and theirs 2B1A, 2B1B
                    while not lab or (a >= 0 and not lab.isdigit()): lab = chr(65 + a % 26) + lab; a = a // 26 - 1
                    lab = own + lab
                    state = "picked" if k == won else "open" if won is None and named(k) else "unused"
                else: lab = f"{pre}{n + 1}"; state = "main"
                out[k] = dict(p=p, label=lab, state=state, option=option, go=k == go, choice=V[k].get("choice", ""), main=k in main)
                if k == go: walk(k, n if option else n + 1, pre, lab)
                else: walk(k, 0, lab + "-", lab)
    walk(-1, 0, "")
    for i in range(len(V)):
        if ref[i]: out[i] = dict(p=-1, label="Ref", state="reference", option=False, go=False, choice="", main=False)
    return out

def text(V, H):
    say = dict(picked="picked", open="not decided", unused="not used", main="")
    return "\n".join(f"  {h['label']:6} {v['name']}" + (f"  (from {H[h['p']]['label']})" if h["p"] >= 0 else "") + (f"  [{(h['choice'] + ': ') if h['choice'] else ''}{say[h['state']]}]" if h["option"] else "") for v, h in zip(V, H))
