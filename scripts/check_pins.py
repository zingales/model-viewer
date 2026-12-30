"""python check_pins.py library.json PICTURE_FOLDER
Tests comments and pins from command to page, on a small temporary copy of the library. The library and its comments are not touched. Needs Node and Chrome or Edge."""
import json, os, re, shutil, subprocess, sys, tempfile, threading, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
import comments, read_model, serve
HERE = Path(__file__).resolve().parent; bad = 0
def ok(name, c, more=""):
    global bad
    bad += not c; print("ok  " if c else "FAIL", name, more if not c or len(str(more)) < 90 else "", flush=True)
def run(*a, **k): return subprocess.run([sys.executable, "-B", *map(str, a)], capture_output=True, text=True, encoding="utf-8", errors="replace", **k)
def main():
    t0 = time.time()
    src, pics = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(); L = json.loads(src.read_text(encoding="utf-8-sig"))
    for m in L["models"]:
        for v in m["versions"]:
            for k in ("file", "render"):
                if k in v: v[k] = str((src.parent / v[k]).resolve())
    weigh = lambda m: sum(Path(v["file"]).stat().st_size for v in m["versions"]); many = sorted((m for m in L["models"] if len(m["versions"]) > 2), key=weigh) or sorted((m for m in L["models"] if len(m["versions"]) > 1), key=weigh)
    if not many: raise SystemExit("needs a model with two versions")
    m = many[0]; m["versions"] = m["versions"][:4]; other = min((x for x in L["models"] if x is not m), key=weigh, default=None); L["models"] = [m, *([other] if other else [])]
    with tempfile.TemporaryDirectory() as t:
        lib = Path(t) / "library.json"; lib.write_text(json.dumps(L), encoding="utf-8"); C = lambda *a, **k: run(HERE / "comments.py", lib, *a, **k); V = [v["name"] for v in m["versions"]]
        # a file from before pins
        c = lambda i, s, **k: dict(model=m["name"], version=V[0], text=f"zqold {s}", point=[0, 0, 0], normal=[0, 0, 1], radius=1, view=dict(sel=[[m["name"], V[0]]], yaw=0, pitch=0, roll=0, span=50, t=[0, 0, 0], mode="side", cut=0), id=i, status=s, **k)
        (Path(t) / "comments.json").write_text(json.dumps(dict(next=5, comments=[c(1, "draft"), c(2, "sent"), c(3, "read"), c(4, "done", reply="Fixed.")])))
        r = C("wait", "--quiet", 0).stdout; ok("old comments: unsent and sent ones arrive, read ones don't", "zqold draft" in r and "zqold sent" in r and "zqold read" not in r and r.startswith("2 new"), r)
        r = C("list", "--all").stdout; ok("old done comments are resolved, with their reply", "#4 [resolved]" in r and "Fixed." in r, r)
        r = run(HERE / "serve.py", lib, "start", "--local", "--port", 8490); j = serve.running(serve.site(lib)); ok("test page runs", bool(j), r.stdout[-300:] + r.stderr[-600:])
        if not j: return
        try:
            def call(path, body=None):
                q = urllib.request.Request(j["url"] + "api/" + path, body and json.dumps(body).encode(), {"X-Viewer": "1", "Content-Type": "application/json"} if body else {})
                try: x = urllib.request.urlopen(q, timeout=20); return x.status, x.read().decode()
                except urllib.error.HTTPError as e: return e.code, e.read().decode()
            # the biggest flat spot that faces the front, in the file's own coordinates
            v = m["versions"][0]; get = lambda k, d: v.get(k, m.get(k, L.get(k, d))); a = read_model.read(Path(v["file"]), up=get("up", "+Z"), front=get("front", "-Y"), scale=get("scale", 1), objects=v.get("objects")).view(np.float32).reshape(-1, 3, 3).astype(float)
            n = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]); s = np.linalg.norm(n, axis=1); p = a[np.argmax(np.where(n[:, 2] > .9 * s, s, 0) * (a[:, :, 2].mean(1) > np.median(a[:, :, 2])))].mean(0)
            R, U, F, k = comments.frame(L, m, v); at = ",".join(f"{sum(q[i] * w for q, w in zip((R, U, F), p)) / k:.5f}" for i in range(3)); size = np.ptp(a.reshape(-1, 3), 0).max(); some = lambda text, *x: C("pin", m["name"], V[0], "--at", at, "--text", text, "--show", size * .1, *x)
            r = C("pin", m["name"], "no such version", "--at", at, "--text", "x"); ok("an unknown version is refused", r.returncode and "has no version called" in r.stderr, r.stderr)
            r = some("Sharp or round?", "--choices", "Sharp|Round", "--beside", V[1]); print(r.stdout); ok("a pin gets a picture", "ready" in r.stdout and "COVERED" not in r.stdout, r.stdout + r.stderr); one = int(re.search(r"#(\d+)", r.stdout)[1])
            q, f = comments.in_file(lib, comments.find(comments.load(lib), one)); ok("the pin is where it was asked", max(abs(x - float(y)) for x, y in zip(q, at.split(","))) < size * 1e-3, (q, at))
            ok("a hidden pin is never sent to a page", "Sharp or round" not in call("comments")[1]); ok("a hidden pin can't be answered", call("answer", dict(id=one, text="x"))[0] == 409)
            r = some("Seen from behind", "--from", "back"); ok("a covered point is reported", "COVERED" in r.stdout, r.stdout + r.stderr); two = int(re.search(r"#(\d+)", r.stdout)[1])
            comments.change(lib, lambda d: comments.find(d, two).update(radius=3.3)); r = C("publish", two); ok("a pin changed after its picture can't be published", r.returncode and "no picture of how it is now" in r.stderr, r.stderr)
            r = C("pin", "--id", two, "--from", "front", "--text", "A small <b>flaw</b>"); ok("a new picture from another side clears it", "ready" in r.stdout and "COVERED" not in r.stdout, r.stdout + r.stderr)
            r = C("publish", one); ok("publishing gives a link", f"{j['url']}#{one}" in r.stdout, r.stdout + r.stderr); pics.mkdir(parents=True, exist_ok=True); [shutil.copy(comments.picture(lib, i), pics / f"pin_{k}.jpg") for k, i in (("beside", one), ("front", two))]
            pool = ThreadPoolExecutor(3); extra = [pool.submit(some, f"zqextra {k}") for k in range(5)]
            # several in a row arrive together
            box = {}; w = threading.Thread(target=lambda: box.update(r=C("wait", "--quiet", 4))); w.start(); time.sleep(2.5); ok("the page knows that a chat is listening", json.loads(call("comments")[1])["listening"])
            for i in range(3): call("add", dict({k: v for k, v in c(0, "x").items() if k not in ("id", "status")}, text=f"zqquick {i}")); time.sleep(2)
            w.join(40); ok("three quick comments arrive together", box["r"].stdout.startswith("3 new"), box["r"].stdout + box["r"].stderr); ok("and then nobody is listening", not json.loads(call("comments")[1])["listening"])
            i = next(c["id"] for c in json.loads(call("comments")[1])["comments"] if c["text"] == "zqquick 2"); ok("a comment that was read can't be changed", call("edit", dict(id=i, text="new"))[0] == 409); call("delete", dict(id=i)); ok("pins can't be deleted from the page", call("delete", dict(id=one))[0] == 409)
            ids = sorted(int(re.search(r"#(\d+)", x.result().stdout)[1]) for x in extra)
            for i in ids[:3]: C("publish", i)
            C("resolve", ids[0], "Decided: leave"); r = C("list", "--all").stdout; print(f"   {time.time() - t0:.0f} s"); ok("Claude can resolve, with an outcome", "Decided: leave" in r and f"#{ids[0]} [resolved]" in r, r); call("answer", dict(id=ids[1], text="a private answer"))
            for name, x in (("plain", []), ("pins", ["--pins"])): run(HERE / "build_viewer.py", lib, Path(t) / f"{name}.html", *x)
            gone = comments.find(comments.load(lib), ids[0])["text"]; h = {n: (Path(t) / f"{n}.html").read_text(encoding="utf-8") for n in ("plain", "pins")}
            ok("a file to send holds no pins or comments", not any(x in h["plain"] for x in ("Sharp or round", "zqextra", "zqquick", "zqold sent"))); ok("unless asked for, and then only open pins, without answers", "Sharp or round" in h["pins"] and gone not in h["pins"] and not any(x in h["pins"] for x in ("zqquick", "zqold sent", "private answer")))
            # the page itself, live with one pin published while it is open, and as a sent file: both at once
            env = dict(os.environ, TEST_COMMENTS="1", PUBLISH=subprocess.list2cmdline([sys.executable, "-B", str(HERE / "comments.py"), str(lib), "publish", str(two)])); view = lambda x, e: subprocess.run(["node", str(HERE / "check_viewer.mjs"), str(x), str(pics / ("sent" if e is None else "served"))], capture_output=True, text=True, encoding="utf-8", errors="replace", env=e)
            with ThreadPoolExecutor(2) as ex: served, sent = ex.submit(view, j["url"], env), ex.submit(view, Path(t) / "pins.html", None)
            for name, r in (("served page", served.result()), ("sent file with pins", sent.result())): print(f"--- {name}\n{r.stdout}{r.stderr[-1500:]}---"); ok("viewer check on a " + name, not r.returncode)
            r = C("wait", "--quiet", 0).stdout; ok("answers reach the chat", "THE USER'S ANSWER: Round" in r and "THE USER'S ANSWER: Leave it as it is" in r, r); call("resolve", dict(id=two, outcome="zq outcome")); ok("an outcome from the user reaches the chat", "zq outcome" in C("wait", "--quiet", 0).stdout); call("reopen", dict(id=two)); ok("an answer that was read can't be changed", call("answer", dict(id=two, text="x"))[0] == 409)
            n = ids[3:]
            C("publish", n[0]); r = C("publish", n[1]); ok("a sixth open pin is refused", r.returncode and "5 pins are open" in r.stderr, r.stdout + r.stderr); ok("unless the user asked for more", "is published" in C("publish", n[1], "--more").stdout)
        finally: run(HERE / "serve.py", lib, "stop"); time.sleep(1); shutil.rmtree(serve.site(lib), ignore_errors=True)
    print(f"{bad} FAILED" if bad else "all passed", f"in {time.time() - t0:.0f} s"); sys.exit(bool(bad))
if __name__ == "__main__": sys.stdout.reconfigure(encoding="utf-8"); main()
