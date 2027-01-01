"""Record versions, picks and meant changes in a library. If the live page is running, it is built again.
    python versions.py library.json add "King" FILE --name "Thicker arms" --note "Arms are now 1.2 mm thick." --from "Original"
           [--choice "Arm thickness"] [--date 2026-12-28] [--up +Z] [--front -Y] [--scale 1] [--objects "A|B"] [--wait]
    python versions.py library.json pick "King" "Thicker arms" [--why "Thin arms would break"] [--wait]       only when the user picked it
    python versions.py library.json accept "King" "Thicker arms" [--wait]       its file was changed on purpose: keep the new content

--from is the name or label (2A) of the version it was truly made from, or: scratch. Versions made from the same one with the same --choice are options.
--wait saves without building, for several changes in a row; leave it off the last one.
A wrong entry is refused and library.json stays as it was. A copy from before each change is kept in library_backups, beside the library."""
import argparse, json, os, re, subprocess, sys, time
from pathlib import Path
import read_model, safe, serve
from history import history, text
HERE = Path(__file__).resolve().parent; MOST = 32

def load(lib): return json.loads(lib.read_text(encoding="utf-8-sig"))

def edit(lib, fn):
    """read the library again, change it, save it in the style it had, and keep a copy from before"""
    raw = lib.read_bytes(); crlf = b"\r\n" in raw; bom = raw.startswith(b"\xef\xbb\xbf")
    def save(L):
        safe.keep_copy(lib); s = json.dumps(L, indent=2, ensure_ascii=False) + ("\n" if raw.endswith(b"\n") else "")
        return (b"\xef\xbb\xbf" if bom else b"") + (s.replace("\n", "\r\n") if crlf else s).encode()
    return safe.change(lib, lambda: load(lib), fn, save)

def model(L, name):
    m = next((m for m in L["models"] if m["name"] == name), None)
    if not m: raise SystemExit(f'There is no model called "{name}". There are: ' + ", ".join(m["name"] for m in L["models"]))
    return m

def listing(V): return "\n".join(f"  {h['label']:6} {v['name']}" for v, h in zip(V, history(V)))

def find(m, name):
    V = m["versions"]; i = next((i for i, v in enumerate(V) if v["name"] == name), None)
    if i is None: i = next((i for i, h in enumerate(history(V)) if h["label"] == name and not V[i].get("reference")), None)
    if i is None: raise SystemExit(f'{m["name"]} has no version called "{name}". It has:\n{listing(V)}')
    return i

def path(lib, v): return (lib.parent / v["file"]).resolve()

def add(lib, a):
    f = Path(a.file).resolve(); L = load(lib); m = model(L, a.model)
    def entry(L):
        m = model(L, a.model); V = m["versions"]
        if not a.name.strip(): raise SystemExit("The version needs a name.")
        if not a.note.strip(): raise SystemExit("The version needs a note: what changed and why, in plain words.")
        if any(v["name"] == a.name for v in V): raise SystemExit(f'{a.model} already has a version called "{a.name}".')
        if len(V) >= MOST: raise SystemExit(f"{a.model} already has {MOST} versions, which is the most one model can have.")
        if a.made_from is None and V: raise SystemExit(f'Say what it was made from: --from with a name or label, or --from scratch. {a.model} has:\n{listing(V)}')
        try: file = Path(os.path.relpath(f, lib.parent)).as_posix()
        except ValueError: file = f.as_posix()     # on another drive
        v = dict(name=a.name, date=a.date, note=a.note.strip(), file=file)
        for k in ("up", "front", "scale"):
            if getattr(a, k) is not None: v[k] = getattr(a, k)
        if a.objects: v["objects"] = [x.strip() for x in a.objects.split("|")]
        i = None if a.made_from in (None, "scratch") and not any(x["name"] == a.made_from for x in V) else find(m, a.made_from)
        if i is not None and V[i].get("reference"): raise SystemExit(f'"{V[i]["name"]}" is only there to compare with, so nothing can be made from it.')
        v["from"] = None if i is None else V[i]["name"]
        if a.choice: v["choice"] = a.choice
        V.append(v); H = history(V)                # the same rules as the build
        return m, v, H
    if not f.is_file(): raise SystemExit(f"File not found: {f}")
    m, v, _ = entry(L)                             # refuse before reading a big file
    get = lambda k, d: v.get(k, m.get(k, L.get(k, d)))
    try: n = len(read_model.read(f, up=get("up", "+Z"), front=get("front", "-Y"), scale=get("scale", 1), objects=v.get("objects")))
    except (Exception, SystemExit) as e: raise SystemExit(f"{f.name} can't be read as a model: {e}")
    if not n: raise SystemExit(f"{f.name} has no triangles.")
    prints = safe.fingerprints(p for x in m["versions"] if (p := path(lib, x)).exists())
    def put(L):
        m, v, H = entry(L); v["fingerprint"] = prints[f]
        for x in m["versions"]:                    # older versions: as they are today
            if "fingerprint" not in x and path(lib, x) in prints: x["fingerprint"] = prints[path(lib, x)]
        return m["versions"], H
    V, H = edit(lib, put); p = H[-1]["p"]; print(f'Added {H[-1]["label"]} "{a.name}" to {a.model}, {n:,} triangles. Its history now:\n{text(V, H)}')
    if p >= 0 and V[p].get("choice") and not any(x.get("picked") for x in V if x.get("from") == V[p].get("from") and x.get("choice") == V[p]["choice"]):
        print(f'NOTE: nobody has recorded a pick for "{V[p]["choice"]}", which "{V[p]["name"]}" is an option of. If the user picked it, use: pick')
    if any(x.get("current") for x in V): print('NOTE: an earlier version is marked "current", so the main line still ends there.')

def pick(lib, a):
    def put(L):
        m = model(L, a.model); V = m["versions"]; i = find(m, a.version); H = history(V); same = [k for k in range(len(V)) if not V[k].get("reference") and H[k]["p"] == H[i]["p"] and V[k].get("choice", "") == V[i].get("choice", "")]
        if V[i].get("reference") or not (V[i].get("choice") or len(same) > 1): raise SystemExit(f'"{V[i]["name"]}" is not one of several options, so there is nothing to pick.')
        after = {k: [V[x]["name"] for x in range(len(V)) if H[x]["p"] == k and not V[x].get("reference")] for k in same if k != i}
        no = lambda k: SystemExit(f'Work already went on from "{V[k]["name"]}", so the pick can\'t move. Made from it: {", ".join(after[k])}')
        for k in after:
            if V[k].get("picked"):
                if after[k]: raise no(k)
                for x in ("picked", "picked_on", "why"): V[k].pop(x, None)
        if not V[i].get("picked"): V[i].update(picked=True, picked_on=time.strftime("%Y-%m-%d"))
        if a.why: V[i]["why"] = a.why.strip()
        try: return V, history(V), i
        except SystemExit:
            k = next((k for k in after if after[k] and H[k]["main"]), None)
            if k is None: raise
            raise no(k)
    V, H, i = edit(lib, put); print(f'Recorded: the user picked {H[i]["label"]} "{V[i]["name"]}".\n{text(V, H)}')

def accept(lib, a):
    m = model(L := load(lib), a.model); v = m["versions"][find(m, a.version)]; f = path(lib, v)
    if not f.exists(): raise SystemExit(f"File not found: {f}")
    new = safe.fingerprints([f])[f]
    def put(L): m = model(L, a.model); m["versions"][find(m, v["name"])]["fingerprint"] = new
    edit(lib, put); print(f'Accepted the content that {f.name} has now for "{v["name"]}".')

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("library"); sub = ap.add_subparsers(dest="do", required=True)
    p = sub.add_parser("add"); p.add_argument("model"); p.add_argument("file"); p.add_argument("--name", required=True); p.add_argument("--note", default=""); p.add_argument("--from", dest="made_from"); p.add_argument("--choice"); p.add_argument("--date", default=time.strftime("%Y-%m-%d")); p.add_argument("--up"); p.add_argument("--front"); p.add_argument("--scale", type=float); p.add_argument("--objects")
    q = sub.add_parser("pick"); q.add_argument("model"); q.add_argument("version"); q.add_argument("--why"); r = sub.add_parser("accept"); r.add_argument("model"); r.add_argument("version")
    for x in (p, q, r): x.add_argument("--wait", action="store_true")
    # "-Y" looks like an option to argparse, so join it to its name
    a = sys.argv[1:]; a = [re.sub("^", a[i - 1] + "=", x) if i and a[i - 1] in ("--up", "--front") else x for i, x in enumerate(a) if not (x in ("--up", "--front") and i + 1 < len(a))]
    a = ap.parse_args(a); lib = Path(a.library).resolve()
    if not lib.exists(): raise SystemExit(f"{lib} not found. Make it first with new_library.py")
    dict(add=add, pick=pick, accept=accept)[a.do](lib, a)
    if a.wait: return print("Saved, not built yet.")
    if not serve.running(serve.site(lib)): return print("Saved. No live page is running, so nothing was built.")
    sys.stdout.flush(); r = subprocess.run([sys.executable, "-B", str(HERE / "serve.py"), str(lib), "start"])
    if r.returncode: raise SystemExit("The library was saved, but the live page could not be updated. See above.")
if __name__ == "__main__": sys.stdout.reconfigure(encoding="utf-8"); main()
