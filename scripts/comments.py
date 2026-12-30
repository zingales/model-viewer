"""Comments from the user, and pins from Claude, in the viewer.
    python comments.py library.json list [--all]           open ones, with where they are and a picture
    python comments.py library.json wait                   wait until the user saves something, print it once they have been quiet for 30 seconds, exit
    python comments.py library.json reply ID "text" [--done]          answer a comment; the viewer shows it
    python comments.py library.json resolve ID ["Decided: 1.6 mm"]    or: reopen ID

    python comments.py library.json pin "Model" "Version|Version" --at X,Y,Z --text "Is this edge meant to be sharp?"
           [--choices "Sharp|Round"] [--show 8] [--circle 1] [--from front] [--cut 40] [--beside "Version"]
        Makes a pin that only Claude can see, and its picture. LOOK AT THE PICTURE, then:
    python comments.py library.json publish ID [--more]    show it to the user, print its link
    python comments.py library.json pin --id ID --from 30,20          change a pin; it is hidden until published again

--at is in the coordinates of the first version's own file. Versions go by name or label (2A). --show is the width to show, --circle the circle's radius,
both in the library's unit. --from is front, back, side, tilted, top, bottom or TURN,TILT in degrees; without it the view faces the surface.
--cut takes away that percentage from the top. --beside shows one more version next to it, without the pin. --more allows more than five open pins."""
import argparse, hashlib, json, os, shutil, subprocess, sys, tempfile, time
from datetime import datetime
from pathlib import Path
import read_model
from history import history
QUIET, MOST = 30, 5
VIEWS = dict(front=(0, 0), back=(180, 0), side=(90, 0), tilted=(35, 20), top=(0, 89.9), bottom=(0, -89.9))
now = lambda: datetime.now().isoformat(timespec="seconds")

def _file(lib): return Path(lib).resolve().parent / "comments.json"

def load(lib):
    f = _file(lib)
    for _ in range(50):
        try: d = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"next": 1, "comments": []}; break
        except (PermissionError, json.JSONDecodeError): time.sleep(.1)      # Dropbox or another writer has it for a moment
    else: raise SystemExit(f"cannot read {f}")
    for c in d["comments"]: c["status"] = {"draft": "sent", "done": "resolved"}.get(c["status"], c["status"])       # names from before pins
    return d

def change(lib, fn):
    """run fn on the comments and save, one writer at a time"""
    f = _file(lib); lock = f.with_suffix(".lock")
    for i in range(100):
        try: os.close(os.open(lock, os.O_CREAT | os.O_EXCL)); break
        except (FileExistsError, PermissionError):
            try:
                if time.time() - lock.stat().st_mtime > 20: lock.unlink()
            except OSError: pass
            time.sleep(.1)
    else: raise RuntimeError("comments are locked")
    try:
        d = load(lib); r = fn(d); t = f.with_suffix(".tmp"); t.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
        for i in range(50):
            try: t.replace(f); break
            except PermissionError:
                if i == 49: raise
                time.sleep(.1)
        return r
    finally: lock.unlink(missing_ok=True)

def find(d, i):
    c = next((c for c in d["comments"] if c["id"] == i), None)
    if not c: raise KeyError(f"no comment or pin with number {i}")
    return c

def public(cs):
    """what a page may see: no hidden pins, no working notes"""
    return [{k: v for k, v in c.items() if k not in ("args", "print", "was", "saved", "tell", "unread")} for c in cs if c["status"] != "hidden"]

def resolve(c, outcome, who, user=False):
    if c["status"] == "hidden": raise KeyError("that pin is not published")
    if user and (outcome or c["status"] in ("sent", "answered")): c.update(tell=True, saved=time.time())       # the chat has not seen this yet
    if c["status"] in ("sent", "answered"): c["unread"] = True
    c.update(status="resolved", resolved=now(), resolved_by=who); c.pop("outcome", None)
    if outcome: c["outcome"] = outcome

def reopen(c):
    if c["status"] != "resolved": return
    pin = c.get("kind") == "pin"; c["status"] = "open" if pin and not c.get("answer") else ("answered" if pin else "sent") if c.get("unread") else "read"
    for k in ("resolved", "resolved_by", "outcome", "unread", "tell"): c.pop(k, None)

fresh = lambda c: c["status"] in ("sent", "answered") or c.get("tell")

def library(lib): return json.loads(Path(lib).read_text(encoding="utf-8-sig"))

def frame(L, m, v):
    """the file's right, up and front in its own axes, and its scale"""
    get = lambda k, d: v.get(k, m.get(k, L.get(k, d))); (u, un), (f, fn) = read_model.axis(get("up", "+Z")), read_model.axis(get("front", "-Y"))
    U = [0, 0, 0]; F = [0, 0, 0]; U[u] = -1 if un else 1; F[f] = -1 if fn else 1
    return [U[1] * F[2] - U[2] * F[1], U[2] * F[0] - U[0] * F[2], U[0] * F[1] - U[1] * F[0]], U, F, get("scale", 1)

def to_viewer(L, m, v, p):
    R, U, F, s = frame(L, m, v); return [sum(a * b for a, b in zip(q, p)) * s for q in (R, U, F)]

def in_file(lib, c):
    """the comment's point in the source file's own coordinates, and that file"""
    L = library(lib); name = c["versions"][0] if c.get("kind") == "pin" else c["version"]; m = next((m for m in L["models"] if m["name"] == c["model"]), None)
    v = next((v for v in m["versions"] if v["name"] == name), None) if m else None
    if not v: return None, None
    R, U, F, s = frame(L, m, v); x, y, z = c["point"]
    return [round((R[i] * x + U[i] * y + F[i] * z) / s, 4) for i in range(3)], str((Path(lib).resolve().parent / v["file"]).resolve())

def picture(lib, i): return _file(lib).parent / "comments" / f"{i}.jpg"

def show(lib, c):
    p, f = in_file(lib, c); img = picture(lib, c["id"]); pin = c.get("kind") == "pin"
    print(f"#{c['id']} [{c['status']}] {'PIN on ' if pin else ''}{c['model']}, {', '.join(c['versions']) if pin else c['version']}: {c['text']}")
    if c.get("choices"): print(f"   choices: {' | '.join(c['choices'])}")
    if c.get("answer"): print(f"   THE USER'S ANSWER: {c['answer']}")
    if c.get("outcome"): print(f"   outcome: {c['outcome']}")
    print(f"   point {p} in {f}, circle radius {c['radius']:.3g}" if p else "   that version is no longer in the library")
    if img.exists(): print(f"   picture {img}")
    if c.get("reply"): print(f"   your answer: {c['reply']}")

def wait(lib, quiet=QUIET):
    import serve
    mark = serve.site(lib) / "listening"
    try:
        while True:
            mark.touch(); n = [c for c in load(lib)["comments"] if fresh(c)]
            if n and time.time() - max(c.get("saved", 0) for c in n) >= quiet: break
            time.sleep(min(2, quiet or 2))
        def take(d):
            n = [dict(c) for c in d["comments"] if fresh(c)]
            for c in d["comments"]:
                if c["status"] in ("sent", "answered"): c["status"] = "read"
                c.pop("tell", None); c.pop("unread", None)
            return n
        n = change(lib, take)
    finally: mark.unlink(missing_ok=True)
    print(f"{len(n)} new from the viewer:")
    for c in n: show(lib, c)

# ---- pins

def running(lib):
    import serve
    j = serve.running(serve.site(lib))
    if not j: raise SystemExit("the live page is not running. Start it first: python serve.py library.json start")
    return j

def seal(c):
    """changes when anything the user would see changes"""
    return hashlib.sha256(json.dumps([c.get(k) for k in ("model", "versions", "text", "choices", "point", "normal", "radius", "view")], sort_keys=True).encode()).hexdigest()[:16]

def aim(L, a):
    """check the wishes for a pin against the library; returns the pin and what the picture script needs"""
    m = next((m for m in L["models"] if m["name"] == a["model"]), None)
    if not m: raise SystemExit(f"no model called {a['model']}. There are: {', '.join(m['name'] for m in L['models'])}")
    H = history(m["versions"]); names = [v["name"] for v in m["versions"]]; label = {h["label"]: n for h, n in zip(H, names)}
    def ver(x):
        x = x.strip(); n = x if x in names else label.get(x)
        if n is None: raise SystemExit(f"{m['name']} has no version called {x}. There are: {'; '.join(f'{l} = {n}' for l, n in label.items())}")
        return n
    vs = sorted(dict.fromkeys(map(ver, a["versions"].split("|"))), key=names.index); first = ver(a["versions"].split("|")[0]); sel = vs[:5 if a.get("beside") else 6]
    if a.get("beside"): sel = sorted({*sel, ver(a["beside"])}, key=names.index)
    if not a.get("text", "").strip(): raise SystemExit("a pin needs --text")
    try: at = [float(x) for x in a["at"].split(",")]; assert len(at) == 3
    except (KeyError, ValueError, AssertionError): raise SystemExit("a pin needs --at X,Y,Z")
    d = a.get("from")
    if d:
        try: d = VIEWS.get(d.lower()) or tuple(float(x) for x in d.split(",")); assert len(d) == 2
        except (ValueError, AssertionError): raise SystemExit("--from is front, back, side, tilted, top, bottom or TURN,TILT")
    pin = dict(kind="pin", model=m["name"], versions=vs, text=a["text"].strip()[:1000])
    if a.get("choices"): pin["choices"] = [x.strip()[:80] for x in a["choices"].split("|") if x.strip()]
    return pin, dict(first=first, sel=[[m["name"], v] for v in sel], at=to_viewer(L, m, m["versions"][names.index(first)], at), show=a.get("show"), circle=a.get("circle"), dir=d, cut=round(10 * (a.get("cut") or 0)))

def make_pin(lib, argv):
    p = argparse.ArgumentParser(prog="comments.py library.json pin"); p.add_argument("model", nargs="?"); p.add_argument("versions", nargs="?"); p.add_argument("--id", type=int)
    for k in ("at", "text", "choices", "from", "beside"): p.add_argument("--" + k)
    for k in ("show", "circle", "cut"): p.add_argument("--" + k, type=float)
    for i, x in enumerate(argv):                                    # argparse takes -3,2,1 for an option
        if x in ("--at", "--from") and i + 1 < len(argv): argv[i:i + 2] = [f"{x}={argv[i + 1]}", ""]
    a = vars(p.parse_args([x for x in argv if x != ""])); i = a.pop("id"); a = {k: v for k, v in a.items() if v is not None}
    if i:
        try: old = find(load(lib), i)
        except KeyError as e: raise SystemExit(e.args[0])
        if old.get("kind") != "pin": raise SystemExit(f"#{i} is a comment from the user, not a pin")
        a = {**old["args"], **a}
    elif "versions" not in a: raise SystemExit("a pin needs a model and its versions")
    pin, view = aim(library(lib), a); j = running(lib); node = shutil.which("node") or shutil.which("node.exe") or next((x for x in ("/mnt/c/Program Files/nodejs/node.exe",) if Path(x).exists()), None)
    if not node: raise SystemExit("Node was not found; it is needed to make the picture")
    def add(d):
        if i:
            c = find(d, i); was = c.get("was") if c["status"] == "hidden" else c["status"]
            for k in ("choices", "print"): c.pop(k, None)
            c.update(pin, args=a, status="hidden", was=was or "open"); return i
        d["next"] += 1; d["comments"].append(dict(pin, args=a, id=d["next"] - 1, by="Claude", made=now(), status="hidden", point=view["at"], normal=[0, 0, 1], radius=1, view={})); return d["next"] - 1
    n = change(lib, add); img = picture(lib, n); img.parent.mkdir(exist_ok=True)
    win = (lambda f: subprocess.run(["wslpath", "-w", str(f)], capture_output=True, text=True).stdout.strip()) if node.startswith("/mnt/") else str
    with tempfile.TemporaryDirectory() as t:
        w, o, g = Path(t) / "want.json", Path(t) / "got.json", Path(t) / "pin.jpg"; w.write_text(json.dumps(dict(view, pin=pin, id=n)), encoding="utf-8")
        r = subprocess.run([node, win(Path(__file__).with_name("pin_view.mjs")), f"http://127.0.0.1:{j['port']}/", *map(win, (w, o, g))], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
        if r.returncode or not g.exists():
            if not i: change(lib, lambda d: d["comments"].remove(find(d, n)))
            raise SystemExit("no picture could be made, so there is no pin" + (" to publish yet" if i else "") + ": " + (r.stderr or r.stdout)[-600:])
        got = json.loads(o.read_text(encoding="utf-8")); shutil.copyfile(g, img)
    def done(d):
        c = find(d, n); c.update({k: got[k] for k in ("point", "normal", "radius", "view")}); c["print"] = seal(c)
    change(lib, done)
    print(f"pin #{n} is ready, and still hidden from the user\npicture {img}")
    if got["moved"] > got["radius"] * .25: print(f"NOTE: the surface is {got['moved']:.3g} away from the point you gave; the pin was put on the surface")
    for v in got["covered"]: print(f"COVERED: on {v} the point can't be seen from here. Try another --from, or --cut")
    print(f"Look at the picture. If it shows what you mean: comments.py library.json publish {n}")

def publish(lib, i, more):
    j = running(lib)
    def go(d):
        c = find(d, i)
        if c["status"] != "hidden": raise SystemExit(f"#{i} is already published")
        if c.get("print") != seal(c) or not picture(lib, i).exists(): raise SystemExit(f"#{i} has no picture of how it is now. Make one with: pin --id {i}")
        o = [x for x in d["comments"] if x.get("kind") == "pin" and x["status"] not in ("hidden", "resolved")]
        if len(o) >= MOST and not more: raise SystemExit(f"{len(o)} pins are open already. Resolve one first, or use --more if the user asked for more:\n" + "\n".join(f"  #{x['id']} {x['model']}: {x['text'][:80]}" for x in o))
        c.update(status=c.pop("was", "open"), published=now()); return c
    c = change(lib, go); print(f"#{i} is published: {j['url']}#{i}\npicture for the chat {picture(lib, i)}")

def main():
    if len(sys.argv) < 3: raise SystemExit(__doc__)
    sys.stdout.reconfigure(encoding="utf-8"); lib, do, a = sys.argv[1], sys.argv[2], sys.argv[3:]
    if not Path(lib).exists(): raise SystemExit(f"{lib} not found")
    def one(fn):
        def go(d):
            try: return fn(find(d, int(a[0])))
            except KeyError as e: raise SystemExit(e.args[0])
        change(lib, go); print("saved")
    if do == "list":
        c = [c for c in load(lib)["comments"] if "--all" in a or c["status"] != "resolved"]
        for x in c: show(lib, x)
        if not c: print("nothing open")
    elif do == "wait": wait(lib, float(a[a.index("--quiet") + 1]) if "--quiet" in a else QUIET)
    elif do == "reply" and len(a) > 1:
        def answer(c):
            if c.get("kind") == "pin": raise SystemExit("that is a pin of yours. Carry on in the chat, and resolve it when it is settled")
            c.update(reply=a[1], answered=now(), status="read")
            if "--done" in a: resolve(c, "", "Claude")
        one(answer)
    elif do == "resolve" and a: one(lambda c: resolve(c, a[1] if len(a) > 1 else "", "Claude"))
    elif do == "reopen" and a: one(reopen)
    elif do == "pin": make_pin(lib, a)
    elif do == "publish" and a: publish(lib, int(a[0]), "--more" in a)
    else: raise SystemExit(__doc__)
if __name__ == "__main__": main()
