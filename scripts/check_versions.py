"""python check_versions.py PICTURE_FOLDER
Tests versions.py, the copies of the library, and noticing changed files, on small made-up models in a temporary folder. Then checks the live page with them. Needs Node and Chrome or Edge."""
import json, os, re, shutil, subprocess, sys, tempfile, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
import safe, serve
HERE = Path(__file__).resolve().parent; bad = 0
def ok(name, c, more=""):
    global bad
    bad += not c; print("ok  " if c else "FAIL", name, more if not c else "", flush=True)
def run(*a): return subprocess.run([sys.executable, "-B", *map(str, a)], capture_output=True, text=True, encoding="utf-8", errors="replace")
def ball(f, bump=0., r=10., n=24):
    """a ball with a bump of its own, as STL"""
    a, b = np.meshgrid(np.linspace(0, np.pi, n + 1), np.linspace(0, 2 * np.pi, 2 * n + 1), indexing="ij"); q = r + bump * np.exp(-((a - 1.3) ** 2 + (b - 4.5) ** 2) * 8); P = np.stack([q * np.sin(a) * np.cos(b), q * np.sin(a) * np.sin(b), q * np.cos(a) * 2], -1)
    t = np.concatenate([np.stack([P[:-1, :-1], P[1:, :-1], P[1:, 1:]], 2), np.stack([P[:-1, :-1], P[1:, 1:], P[:-1, 1:]], 2)]).reshape(-1, 3, 3).astype("<f4"); t = t[np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) > 1e-4]
    d = np.zeros(len(t), [("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]); d["v"] = t; f.write_bytes(b"\0" * 80 + len(t).to_bytes(4, "little") + d.tobytes())
def main():
    t0 = time.time(); pics = Path(sys.argv[1]).resolve()
    with tempfile.TemporaryDirectory() as t:
        t = Path(t); lib = t / "library.json"; own = 10 + time.time_ns() % 10**6 / 1e8; [ball(t / f"b{i}.stl", i * .6, own) for i in range(12)]   # a size of its own for each run, or results saved by an earlier run would count as known
        ball(t / "cup.stl", 2, 6)
        v = lambda n, i, **k: dict(name=n, date="2026-12-01", note="é", file=f"b{i}.stl", **k)
        first = json.dumps(dict(title="Check of versions", output="v.html", unit="mm", models=[dict(name="Ball", versions=[v("One", 0), v("Two", 1)]), dict(name="Cup", versions=[dict(name="Cup", file="cup.stl")])]), indent=2, ensure_ascii=False).replace("\n", "\r\n").encode(); lib.write_bytes(first)
        V = lambda *a: run(HERE / "versions.py", lib, *a); L = lambda: json.loads(lib.read_text(encoding="utf-8")); ball_ = lambda: L()["models"][0]["versions"]; get = lambda n: next(x for x in ball_() if x["name"] == n)
        add = lambda n, i, *x, note="A note.": V("add", "Ball", t / f"b{i}.stl", "--name", n, "--note", note, *x)
        (t / "broken.stl").write_bytes(b"\0" * 90)
        tries = [("an unknown model", lambda: V("add", "Bell", t / "b2.stl", "--name", "x", "--note", "y", "--from", "One"), "no model called"), ("a missing file", lambda: add("x", 99, "--from", "Two"), "File not found"), ("a name that is used", lambda: add("Two", 2, "--from", "Two"), "already has a version"),
                 ("an empty note", lambda: add("x", 2, "--from", "Two", note=" "), "needs a note"), ("no made from", lambda: add("x", 2), "--from scratch"), ("an unknown made from", lambda: add("x", 2, "--from", "Three"), "no version called"), ("a broken file", lambda: V("add", "Ball", t / "broken.stl", "--name", "x", "--note", "y", "--from", "Two"), "can't be read"), ("a pick where there are no options", lambda: V("pick", "Ball", "Two"), "not one of several")]
        with ThreadPoolExecutor(8) as ex: tries = [(n, r, say) for (n, _, say), r in zip(tries, ex.map(lambda x: x[1](), tries))]
        for name, r, say in tries: ok(f"{name} is refused", r.returncode and say in r.stderr and "Traceback" not in r.stderr, r.stdout + r.stderr)
        ok("and the library is byte for byte the same", lib.read_bytes() == first and not safe.copies(lib))
        r = add("Three", 2, "--from", "2"); ok("a version is added, made from a label", get("Three")["from"] == "Two" and "No live page is running" in r.stdout, r.stdout + r.stderr); ok("with a fingerprint, also for the older ones", all(len(x["fingerprint"]) == 64 for x in ball_())); ok("with a copy from before", len(c := safe.copies(lib)) == 1 and c[0].read_bytes() == first); ok("in the style the file had", b"\r\n" in lib.read_bytes() and "é".encode() in lib.read_bytes())
        with ThreadPoolExecutor(4) as ex: R = list(ex.map(lambda i: add(f"Opt {i}", i, "--from", "Three", "--choice", "Bump", "--wait"), (3, 4, 5, 6)))
        ok("four chats at once all arrive", {f"Opt {i}" for i in (3, 4, 5, 6)} <= {x["name"] for x in ball_()} and all("not built yet" in r.stdout for r in R), [r.stderr for r in R])
        r = V("pick", "Ball", "Opt 3", "--why", "It is rounder"); x = get("Opt 3"); ok("a pick has its date and reason", x.get("picked") and x["picked_on"] == time.strftime("%Y-%m-%d") and x["why"] == "It is rounder", r.stderr)
        V("pick", "Ball", "Opt 4"); ok("a pick can move", get("Opt 4").get("picked") and not {"picked", "picked_on", "why"} & set(get("Opt 3")))
        r = add("From scratch", 7, "--from", "scratch"); ok("a version from scratch", get("From scratch")["from"] is None, r.stderr)
        r = add("After 4", 8, "--from", "Opt 4"); before = lib.read_bytes(); r = V("pick", "Ball", "Opt 5"); ok("but not once work went on from it", r.returncode and "After 4" in r.stderr and lib.read_bytes() == before, r.stdout + r.stderr)
        r = add("Turned", 9, "--from", "After 4", "--up", "+Y", "--front", "-Z"); ok("axes that start with a minus", get("Turned").get("front") == "-Z", r.stderr)
        # limits for the thickness colors
        def limits(i, whole, one, unit="mm"):
            f = t / f"thin{i}"; f.mkdir(); d = dict(title="Thin", output="v.html", unit=unit, models=[dict(name=n, versions=[dict(name="One", file="../b0.stl")]) for n in ("Ball", "Cup")])
            if whole is not None: d["thin_levels"] = whole
            if one is not None: d["models"][1]["thin_levels"] = one
            (f / "l.json").write_text(json.dumps(d)); r = run(HERE / "build_viewer.py", f / "l.json"); html = (f / "v.html").read_text(encoding="utf-8") if (f / "v.html").exists() else ""
            return r, [json.loads(x) for x in re.findall(r'"thin": ?(null|false|\[[^\]]*\])', html)]
        cases = [("standard limits in mm", (None, None), [[.4, .8, 1.3, 3], None, None]), ("limits for the library", ([1, 2, 3, 4], None), [[1, 2, 3, 4], None, None]), ("limits for one model", (None, [1, 2, 3, 4]), [[.4, .8, 1.3, 3], None, [1, 2, 3, 4]]), ("no limits in another unit", (None, None, "inch"), [None] * 3),
                 ("thickness off for a library", (False, None), [False, None, None]), ("but on for one model", (False, [1, 2, 3, 4]), [False, None, [1, 2, 3, 4]]), ("true is refused", (True, None), None), ("limits out of order are refused", ([1, 3, 2, 4], None), None), ("three limits are refused", (None, [1, 2, 3]), None)]
        with ThreadPoolExecutor(3) as ex: R = list(ex.map(lambda c: limits(c[0], *c[1][1]), enumerate(cases)))
        for (name, _, want), (r, got) in zip(cases, R): ok(name, got == want and not r.returncode if want else r.returncode and "thin_levels needs 4 numbers" in r.stderr and "Traceback" not in r.stderr, [got, r.stderr[-300:]])
        # building: copies and changed files
        B = lambda: run(HERE / "build_viewer.py", lib); r = B(); n = len(safe.copies(lib)); ok("builds", not r.returncode, r.stdout + r.stderr); B(); ok("an unchanged library gets no second copy", len(safe.copies(lib)) == n and safe.copies(lib)[-1].read_bytes() == lib.read_bytes())
        lib.write_bytes(lib.read_bytes().replace("é".encode(), b"by hand")); B(); ok("a library edited by hand gets a copy", len(safe.copies(lib)) == n + 1 and b"by hand" in safe.copies(lib)[-1].read_bytes())
        for i in range(105): (t / "library_backups" / f"library-20200101-000000-{i:06}.json").write_text("{}")
        lib.write_bytes(lib.read_bytes() + b"\r\n"); B(); ok("only the newest 100 copies stay", len(c := safe.copies(lib)) == 100 and c[-1].read_bytes() == lib.read_bytes(), len(c))
        os.utime(t / "b1.stl", (1e9, 1e9)); ok("a new file time alone does not stop a build", not B().returncode)
        # only what is new is worked out again, and the data is the same as from a build with no saved results
        said = lambda r: re.search(r"Ball: \d+ version\(s\), (\w+) new", r.stdout)[1] if "Ball:" in r.stdout else r.stdout + r.stderr
        def at(folder, scripts=HERE, cache=None):
            """build into a folder of its own; returns what was new, and the data files"""
            r = subprocess.run([sys.executable, "-B", str(scripts / "build_viewer.py"), str(lib), str(t / folder / "v.html"), "--folder"], capture_output=True, text=True, encoding="utf-8", errors="replace", env=dict(os.environ, **({k: str(cache) for k in ("TEMP", "TMP", "TMPDIR")} if cache else {})))
            return said(r), {f.name: f.read_bytes() for f in (t / folder / "v_files").glob("*.js")}
        for x in ("p0", "p1", "p2", "p3", "p4", "p5", "empty"): (t / x).mkdir()
        add("Quick", 10, "--from", "Turned"); one = at("p0"); ok("only an added version is worked out", one[0] == "1", one[0]); new = at("p1", cache=t / "empty"); ok("the data is the same as with no saved results", new[0] == str(len(ball_())) and new[1] == one[1], new[0])
        other = t / "scripts"; shutil.copytree(HERE, other, ignore=shutil.ignore_patterns("__pycache__")); [f.write_bytes(f.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")) for f in other.glob("*.py")]; x = at("p2", other); ok("other line endings in the scripts change nothing", x[0] == "none", x[0])
        keep = lib.read_bytes(); (t / "moved").mkdir(); [shutil.copyfile(f, t / "moved" / f.name) for f in t.glob("*.stl")]; lib.write_bytes(keep.replace(b'"file": "', b'"file": "moved/')); x = at("p3"); ok("moved files change nothing", x[0] == "none" and x[1] == one[1], x[0]); lib.write_bytes(keep)
        d = L(); d["models"][0]["versions"][-2]["file"] = "b0.stl"; d["models"][0]["versions"][-2].pop("fingerprint", None); lib.write_text(json.dumps(d), encoding="utf-8"); x = at("p4"); ok("after a changed version, that one and the later ones are worked out", x[0] == "2", x[0]); lib.write_bytes(keep)
        c = t / "empty" / "model_viewer_cache"; f = next(f for f in c.glob("v_*.json") if json.loads(f.read_text())["count"] > 2000); d = json.loads(f.read_text()); f.write_text(json.dumps(dict(d, sum="1:2:3"))); [x.unlink() for x in c.glob("pic_*")]; r = at("p5", cache=t / "empty")[0]; ok("a damaged saved result is noticed and named", f.name in r, r)
        r = run(HERE / "serve.py", lib, "start", "--local", "--port", 8495); d = serve.site(lib); j = serve.running(d); ok("live page runs", bool(j), r.stdout[-400:] + r.stderr[-400:])
        if not j: return
        try:
            ask = lambda: json.loads(urllib.request.urlopen(j["url"] + "api/comments", timeout=20).read()); one = ask(); html = (d / "index.html").read_bytes()
            old = (t / "b1.stl").read_bytes(); ball(t / "b1.stl", 3); r = run(HERE / "serve.py", lib, "start"); ok("an overwritten file stops the build, and is named", r.returncode and '"Two"' in r.stderr + r.stdout and "accept" in r.stderr + r.stdout and "last good build" in r.stderr and "Traceback" not in r.stderr, r.stdout + r.stderr)
            ok("and the page keeps the last good build", ask()["build"] == one["build"] and (d / "index.html").read_bytes() == html)
            r = V("accept", "Ball", "Two"); two = ask(); ok("accepting it updates the page", not r.returncode and two["build"] != one["build"], r.stdout + r.stderr)
            with ThreadPoolExecutor(2) as ex: R = list(ex.map(lambda i: add(f"Late {i}", i, "--from", "Turned"), (10, 11)))
            ok("two chats updating the live page: both versions are on it", {"Late 10", "Late 11"} <= set(dict(ask()["versions"])["Ball"]) and not any(r.returncode for r in R), [r.stdout + r.stderr for r in R])
            view = lambda x, e: subprocess.run(["node", str(HERE / "check_viewer.mjs"), str(x), str(pics / e)], capture_output=True, text=True, encoding="utf-8", errors="replace"); B()
            with ThreadPoolExecutor(2) as ex: a, b = ex.submit(view, j["url"], "served"), ex.submit(view, t / "v.html", "file")
            for name, r in (("served page", a.result()), ("page from disk", b.result())): print(f"--- {name}\n{r.stdout}{r.stderr[-1500:]}---"); ok("viewer check on a " + name, not r.returncode)
        finally: run(HERE / "serve.py", lib, "stop"); time.sleep(1); shutil.rmtree(d, ignore_errors=True)
    print(f"{bad} FAILED" if bad else "all passed", f"in {time.time() - t0:.0f} s"); sys.exit(bool(bad))
if __name__ == "__main__": sys.stdout.reconfigure(encoding="utf-8"); main()
