"""Comments left in the viewer.
    python comments.py library.json list [--all]           open comments, with where they are and a picture
    python comments.py library.json wait                   wait until the user presses "Send to chat", print the new ones, exit
    python comments.py library.json reply ID "text" [--done]   answer; the viewer shows it"""
import json, os, sys, time
from datetime import datetime
from pathlib import Path
import read_model

def _file(lib): return Path(lib).resolve().parent / "comments.json"

def load(lib):
    f = _file(lib)
    for _ in range(50):
        try: return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"next": 1, "comments": []}
        except (PermissionError, json.JSONDecodeError): time.sleep(.1)      # Dropbox or another writer has it for a moment
    raise SystemExit(f"cannot read {f}")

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

def in_file(lib, c):
    """the comment's point in the source file's own coordinates, and that file"""
    L = json.loads(Path(lib).read_text(encoding="utf-8-sig")); m = next((m for m in L["models"] if m["name"] == c["model"]), None)
    v = next((v for v in m["versions"] if v["name"] == c["version"]), None) if m else None
    if not v: return None, None
    get = lambda k, d: v.get(k, m.get(k, L.get(k, d))); (u, un), (f, fn) = read_model.axis(get("up", "+Z")), read_model.axis(get("front", "-Y"))
    U = [0, 0, 0]; F = [0, 0, 0]; U[u] = -1 if un else 1; F[f] = -1 if fn else 1
    R = [U[1] * F[2] - U[2] * F[1], U[2] * F[0] - U[0] * F[2], U[0] * F[1] - U[1] * F[0]]; x, y, z = c["point"]
    return [round((R[i] * x + U[i] * y + F[i] * z) / get("scale", 1), 4) for i in range(3)], str((Path(lib).resolve().parent / v["file"]).resolve())

def show(lib, c):
    p, f = in_file(lib, c); img = _file(lib).parent / "comments" / f"{c['id']}.jpg"
    print(f"#{c['id']} [{c['status']}] {c['model']}, {c['version']}: {c['text']}")
    print(f"   point {p} in {f}, circle radius {c['radius']:.3g}" if p else "   that version is no longer in the library")
    if img.exists(): print(f"   picture {img}")
    if c.get("reply"): print(f"   your answer: {c['reply']}")

def main():
    if len(sys.argv) < 3: raise SystemExit(__doc__)
    sys.stdout.reconfigure(encoding="utf-8"); lib, do = sys.argv[1], sys.argv[2]
    if not Path(lib).exists(): raise SystemExit(f"{lib} not found")
    if do == "list":
        c = [c for c in load(lib)["comments"] if "--all" in sys.argv or c["status"] != "done"]
        for x in c: show(lib, x)
        if not c: print("no open comments")
    elif do == "wait":
        def take(d):
            n = [c for c in d["comments"] if c["status"] == "sent"]
            for c in n: c["status"] = "read"
            return [dict(c) for c in n]
        while not any(c["status"] == "sent" for c in load(lib)["comments"]): time.sleep(2)
        n = change(lib, take); print(f"{len(n)} new comment(s) from the viewer:")
        for c in n: show(lib, c)
    elif do == "reply" and len(sys.argv) > 4:
        def answer(d):
            c = next((c for c in d["comments"] if c["id"] == int(sys.argv[3])), None)
            if not c: raise SystemExit("no comment with that number")
            c["reply"] = sys.argv[4]; c["answered"] = datetime.now().isoformat(timespec="seconds")
            c["status"] = "done" if "--done" in sys.argv else "read"
        change(lib, answer); print("saved")
    else: raise SystemExit(__doc__)
if __name__ == "__main__": main()
