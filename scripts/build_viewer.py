"""Build the model viewer: one HTML file that opens in any browser, offline.
    python build_viewer.py library.json [output.html] [--only NAME,NAME] [--folder]
--folder keeps each model in its own file beside the page, for sets too big to send as one file.
Models are stored exactly. The build stops if a packed model differs from its source. See SKILL.md for the library format."""
import argparse, base64, hashlib, inspect, json, os, shutil, struct, sys, tempfile, time, zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
import meshpack, read_model, safe
from history import history, text
HERE = Path(__file__).resolve().parent
CACHE = Path(tempfile.gettempdir()) / "model_viewer_cache"; CACHE.mkdir(exist_ok=True)
CHAT_LIMIT_MB = 30
b64 = lambda b: base64.b64encode(b).decode()

def total(m):
    """one number for a set of triangles, whatever their order; check_viewer.mjs works out the same in the browser"""
    with np.errstate(over="ignore"):
        u = np.uint32; h = np.full(m.shape[:2], 0x811C9DC5, u)
        for c in range(3): h = (h ^ m[:, :, c]) * u(0x9E3779B1); h ^= h >> u(15)
        e = (h * u(0x85EBCA6B)) ^ h[:, [1, 2, 0]]; e = (e ^ (e >> u(13))) * u(0xC2B2AE35); e ^= e >> u(16)
        g = h[:, 0] * h[:, 1] + h[:, 1] * h[:, 2] + h[:, 2] * h[:, 0]; g ^= g >> u(11)
        return f"{len(m)}:{e.sum(dtype=u)}:{g.sum(dtype=u)}"

def far(xyz, before, tris, move, levels, tag):
    """0-4 per triangle: largest distance of its corners and centre from the previous version's surface"""
    used, inv = np.unique(tris, return_inverse=True); a, b = CACHE / f"{tag}.npz", CACHE / f"{tag}.npy"
    np.savez(a, V=xyz, before=before, points=np.concatenate([xyz[used], xyz[tris].mean(1)]) + move)
    try: read_model.run_blender("how_far.py", a, b); d = np.load(b)
    finally: a.unlink(missing_ok=True); b.unlink(missing_ok=True)
    return np.digitize(np.maximum(d[:len(used)][inv.reshape(-1, 3)].max(1), d[len(used):]), levels).astype(np.uint8)

def png(im):
    h, w, _ = im.shape; raw = b"".join(b"\0" + r.tobytes() for r in im); part = lambda k, d: struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d))
    return b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)) + part(b"IDAT", zlib.compress(raw, 9)) + part(b"IEND", b"")

def picture(xyz, t):
    a = xyz[t]; n = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]); s = np.linalg.norm(n, axis=1); r = np.random.default_rng(0)
    k = r.choice(len(t), 400000, p=s / s.sum()); u = r.random((2, len(k), 1)); u = np.where(u[0] + u[1] > 1, 1 - u, u)
    p = a[k, 0] + u[0] * (a[k, 1] - a[k, 0]) + u[1] * (a[k, 2] - a[k, 0]); nn = n[k] / s[k][:, None]
    W, H = 96, 128; lo, hi = xyz[t].reshape(-1, 3).min(0), xyz[t].reshape(-1, 3).max(0); g = min((W - 4) / (hi[0] - lo[0]), (H - 4) / (hi[1] - lo[1]))
    x = ((p[:, 0] - (lo[0] + hi[0]) / 2) * g + W / 2).astype(int).clip(0, W - 1); y = (((lo[1] + hi[1]) / 2 - p[:, 1]) * g + H / 2).astype(int).clip(0, H - 1)
    o = np.argsort(p[:, 2]); im = np.zeros((H, W, 4), np.uint8); sh = (.35 + .65 * np.abs(nn @ [-.45, .45, .77]))[:, None]
    im[y[o], x[o]] = np.concatenate([np.array([214, 208, 198]) * sh, np.full((len(k), 1), 255)], 1)[o].astype(np.uint8)
    return b64(png(im))

def skin(m, base, L, sums):
    """textures for versions that have a "render" file: a table for the page and one blob per version. The triangles must be the version's own, exactly"""
    table, blobs = {}, {}
    for i, v in enumerate(m["versions"]):
        if "render" not in v: continue
        blob = b""
        f = (base / v["render"]).resolve()
        if not f.exists(): raise SystemExit(f"{m['name']}: file not found: {f}")
        z = np.load(f); get = lambda k, d: v.get(k, m.get(k, L.get(k, d))); o = np.argsort(z["part"], kind="stable")
        co = read_model.place(z["co"].astype("<f4").view("<u4"), get("up", "+Z"), get("front", "-Y"), get("scale", 1)); nr = read_model.place(z["nrm"].astype("<f4").view("<u4"), get("up", "+Z"), get("front", "-Y"))
        if total(co) != sums[i]: raise SystemExit(f"{m['name']}, {v['name']}: the render file's triangles are not those of {v['file']}")
        a = np.concatenate([co.view("<f4"), nr.view("<f4"), z["uv"].astype("<f4")], 2)[o].astype("<f4"); g = meshpack.squeeze(a.tobytes()); t = dict(at=len(blob), size=len(g), parts=[]); blob += g
        for k, (w, h) in enumerate(z["size"].tolist()):
            q = dict(n=int((z["part"] == k).sum()), w=w, h=h, maps={})
            for s in ("color", "nx", "ny", "rough", "metal", "glow"):
                if f"{k}_{s}" in z: b = z[f"{k}_{s}"].tobytes(); q["maps"][s] = [len(blob), len(b)]; blob += b
            t["parts"].append(q)
        table[i], blobs[i] = t, blob
    return table, blobs

def model(L, m, base):
    V = m["versions"]
    if len(V) > 32: raise SystemExit("32 versions per model at most")
    get = lambda v, k, d: v.get(k, m.get(k, L.get(k, d)))
    src = [((base / v["file"]).resolve(), dict(up=get(v, "up", "+Z"), front=get(v, "front", "-Y"), scale=get(v, "scale", 1), objects=v.get("objects"))) for v in V]
    for f, _ in src:
        if not f.exists(): raise SystemExit(f"{m['name']}: file not found: {f}")
    changes = bool(read_model.find_blender()) and get(m, "changes", True); align = get(m, "align", "as-is"); line = L["line_up"]; now = m["_now"]
    # Saved results, one file per version. A version's own data depends only on it and the versions before it, so its name does too:
    # what the files hold (not where they are), the settings, and these scripts (however Git ends their lines; not the page's code)
    code = b"".join((HERE / f).read_bytes().replace(b"\r\n", b"\n") for f in ("meshpack.py", "how_far.py", "read_model.py", "convert.py")) + "".join(map(inspect.getsource, (total, far, png, picture, model))).encode()
    prints = safe.fingerprints(f for f, _ in src); key = hashlib.sha256(code + repr([changes, align, line, L["change_levels"]]).encode()).hexdigest(); names = []
    for (f, o), h in zip(src, m["_h"]): key = hashlib.sha256((key + repr([prints[f], o, h["p"]])).encode()).hexdigest(); names.append(key[:24])
    def saved(n):
        try: f = CACHE / f"{n}.json"; d = json.loads(f.read_text()); os.utime(f); return d
        except (OSError, ValueError): return None
    def save(n, d): safe.swap(CACHE / f"{n}.json", json.dumps(d).encode())
    done = []
    for n in names:
        if (d := saved("v_" + n)) is None: break
        done.append(d)
    had = len(done); pic = saved("pic_" + names[now])
    if had < len(V) or pic is None:
        cut = lambda d: d["info"]["cut"] + sum(n for _, n in d["info"]["keep"]); pack = meshpack.Pack([d["info"] for d in done], [base64.b64decode(d["part"])[:cut(d)] for d in done])
        for k, d in enumerate(done):
            if total(pack.P[pack.T[pack.mask(k)]]) != d["sum"]: raise SystemExit(f"{m['name']}: a saved result in {CACHE} is damaged. Delete v_{names[k]}.json there and build again.")
        for f, o in src[had:]:
            x = read_model.read(f, **o); pack.add(x); p = x.view(np.float32).reshape(-1, 3); done.append(dict(info=pack.info[-1], sum=total(x), count=len(x), box=[p.min(0).astype(float).tolist(), p.max(0).astype(float).tolist()]))
        xyz, T = pack.P.view(np.float32).astype(float), pack.T
        home = lambda b: -np.array([(b[0][0] + b[1][0]) / 2, b[1][1] if line == "top" else b[0][1], (b[0][2] + b[1][2]) / 2])
        def lev(i):
            has = pack.mask(i); z = np.zeros(int(has.sum()), np.uint8)
            b = m["_h"][i]["p"]
            if b >= 0 and changes:
                move = home(done[i]["box"]) - home(done[b]["box"]) if align == "center" else np.zeros(3); old = pack.mask(b)
                new = ~old[has] | bool(np.abs(move).max() > 0)
                if new.any(): z[new] = far(xyz, T[old], T[has][new], move, L["change_levels"], f"{names[i]}_{os.getpid()}")
            done[i]["part"] = b64(pack.parts[i] + meshpack.squeeze(z.tobytes())); save("v_" + names[i], done[i])
        with ThreadPoolExecutor(1 if sum(d["count"] for d in done) > 8e6 else 3) as ex: list(ex.map(lev, range(had, len(V))))
        if pic is None: pic = picture(xyz, T[pack.mask(now)]); save("pic_" + names[now], pic)
    box = [np.array(d["box"]) for d in done]
    r = dict(info=[d["info"] for d in done], sums=[d["sum"] for d in done], count=[d["count"] for d in done], parts=[base64.b64decode(d["part"]) for d in done], pic=pic, box=[d["box"] for d in done],
             apart=[i for i in range(1, len(V)) if np.abs(sum(box[i]) - sum(box[0])).max() / 2 > .2 * (box[0][1] - box[0][0]).max()], size=[[round(float(q), 2) for q in b[1] - b[0]] for b in box])
    print(f"{m['name']}: {len(V)} version(s), {len(V) - had or 'none'} new to work out, {sum(map(len, r['parts'])) / 1e6:.1f} MB, newest is {' x '.join(str(r['size'][now][a]) for a in (1, 0, 2))} {L['unit']} (height x width x depth)", flush=True)
    if r["apart"] and align != "center": print(f'  NOTE: versions of {m["name"]} sit in different places. If that is not a real change, set "align": "center" on this model.')
    return dict(r, changes=changes, align=align)

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("library"); ap.add_argument("output", nargs="?"); ap.add_argument("--only", help="comma-separated model names"); ap.add_argument("--folder", action="store_true"); ap.add_argument("--site", action="store_true", help="for serve.py"); ap.add_argument("--pins", action="store_true", help="include the open pins from Claude; left out otherwise, because they are working notes"); ap.add_argument("--main", action="store_true", help="only the main line, without unused options")
    arg = ap.parse_args(); t0 = time.time(); lib = Path(arg.library).resolve()
    if arg.site: import serve; turn = safe.only_one(serve.site(lib) / "building")      # a second build waits and reads the library after this one, so the newest library wins
    L = json.loads(lib.read_text(encoding="utf-8-sig"))
    for k, d in dict(title="Models", output="viewer.html", unit="mm", line_up="bottom", change_levels=[0.01, 0.03, 0.1, 0.25]).items(): L.setdefault(k, d)
    if len(L["change_levels"]) != 4 or L["line_up"] not in ("top", "bottom"): raise SystemExit("change_levels needs 4 numbers; line_up is top or bottom")
    if L["unit"] == "mm": L.setdefault("thin_levels", [0.4, 0.8, 1.3, 3])
    for x in (L, *L["models"]):
        if (q := x.get("thin_levels")) not in (None, False) and (not isinstance(q, list) or len(q) != 4 or q != sorted(set(q)) or q[0] <= 0): raise SystemExit("thin_levels needs 4 numbers, each bigger than the one before it, or false to turn thickness off")
    out = Path(arg.output).resolve() if arg.output else lib.parent / L["output"]
    if arg.site: import serve; out = serve.site(lib) / "index.html"; arg.folder = True
    if arg.only:
        want = [x.strip() for x in arg.only.split(",")]; miss = set(want) - {m["name"] for m in L["models"]}
        if miss: raise SystemExit("not in the library: " + ", ".join(sorted(miss)))
        L["models"] = [m for m in L["models"] if m["name"] in want]
    try: safe.keep_copy(lib)
    except OSError as e: print(f"NOTE: no copy of the library could be kept: {e}")
    marked = [(m, v, (lib.parent / v["file"]).resolve()) for m in L["models"] for v in m["versions"] if v.get("fingerprint")]; now = safe.fingerprints(f for _, _, f in marked if f.exists())
    if odd := [(m, v, f) for m, v, f in marked if f in now and now[f] != v["fingerprint"]]:
        raise SystemExit("STOPPED: the file of a version changed since it was added, so its history would be wrong:\n" + "\n".join(f'  {m["name"]}, "{v["name"]}": {f}' for m, v, f in odd)
                         + "\nIf the new content is right for that version: versions.py LIBRARY accept MODEL VERSION\nIf not: put the old file back, and save the new shape as a file and version of its own.")
    if not read_model.find_blender(): print('NOTE: Blender not found, so "Show changes" will be switched off.')
    for m in L["models"]:
        H = history(m["versions"])
        if arg.main:
            keep = [i for i, h in enumerate(H) if h["main"] or h["state"] == "reference"]; H = [H[i] if H[i]["state"] == "reference" else dict(H[i], p=keep.index(H[i]["p"]) if H[i]["p"] >= 0 else -1, option=False, state="main", go=True) for i in keep]; m["versions"] = [m["versions"][i] for i in keep]
        m["_h"] = H; m["_now"] = max((i for i, h in enumerate(H) if h["main"]), default=len(H) - 1)
        if len(H) > 1: print(f"{m['name']} history:\n{text(m['versions'], H)}")
    # small models side by side, big ones one at a time so the computer doesn't run out of memory
    weigh = lambda m: sum(f.stat().st_size for v in m["versions"] if (f := lib.parent / v["file"]).exists()); big = {m["name"] for m in L["models"] if weigh(m) > 100e6}
    if len({m["name"] for m in L["models"]}) != len(L["models"]): raise SystemExit("two models have the same name")
    done = {}; go = lambda m: done.__setitem__(m["name"], model(L, m, lib.parent))
    with ThreadPoolExecutor(4) as ex: list(ex.map(go, [m for m in L["models"] if m["name"] not in big]))
    for m in L["models"]:
        if m["name"] in big: go(m)
    R = [done[m["name"]] for m in L["models"]]
    for m, r in zip(L["models"], R): r["table"], r["skin"] = skin(m, lib.parent, L, r["sums"])
    page = {k: L[k] for k in ("title", "unit", "line_up", "change_levels")}; page["thin"] = L.get("thin_levels"); page["built"] = time.strftime("%Y-%m-%d %H:%M"); page["models"] = []; page["build"] = str(time.time_ns()); page["server"] = arg.site
    data = {}                                              # every piece once, named by its content, so an open page never mixes two builds and a browser keeps what did not change (so no build times in the data)
    def piece(b): n = hashlib.sha256(b).hexdigest()[:24]; data[n] = b; return [n, len(b)]
    for m, r in zip(L["models"], R):
        parts = [piece(p) for p in r["parts"]]; skins = {i: piece(b) for i, b in r["skin"].items()}
        page["models"].append(dict(name=m["name"], pieces=parts, skinned=skins, parts=r["info"], skins=r["table"], spots=m.get("spots", L.get("spots")), pic=r["pic"], nv=sum(q["new"] for q in r["info"]), count=r["count"], sums=r["sums"], changes=r["changes"], align=r["align"], now=m["_now"], box=r["box"], thin=m.get("thin_levels"),
                                   versions=[dict({k: v[k] for k in ("name", "date", "note", "picked_on", "why") if k in v}, **h) for v, h in zip(m["versions"], m["_h"])]))
    if arg.pins and not arg.site:
        import comments
        have = {m["name"]: [v["name"] for v in m["versions"]] for m in L["models"]}; pins = [c for c in comments.public(comments.load(lib)["comments"]) if c.get("kind") == "pin" and c["status"] != "resolved"]
        page["pins"] = [dict({k: v for k, v in c.items() if k in ("kind", "id", "model", "text", "choices", "point", "normal", "radius", "view", "published")}, versions=vs, status="open") for c in pins if (vs := [v for v in c["versions"] if v in have.get(c["model"], [])])]
        print(f"included {len(page['pins'])} pin(s) from Claude")
    if arg.folder:
        if arg.site: page["part"] = serve.PART
        d = out.with_name(out.stem + "_files"); d.mkdir(exist_ok=True); page["folder"] = d.name
        keep = set()
        for n, x in data.items():
            f = d / f"{n}.{'bin' if arg.site else 'js'}"; keep.add(f.name)
            # the server sends the plain data in steps of 1 MB; a page opened from disk can only load scripts, so there it is text
            if not f.exists(): t = f.with_suffix(".tmp"); t.write_bytes(x if arg.site else f'part("{n}","{b64(x)}")'.encode()); t.replace(f)
            else: os.utime(f)
        for f in [*d.glob("*.js"), *d.glob("*.bin")]:
            if len(f.stem) == 24 and f.name not in keep and (not arg.site or time.time() - f.stat().st_mtime > 86400): f.unlink()
    esc = lambda s: s.replace("&", "&amp;").replace("<", "&lt;")
    blobs = "\n".join(f'<script type="text/plain" id="p{n}">{b64(x)}</script>' for n, x in data.items() if not arg.folder)
    h = (HERE / "viewer_template.html").read_text(encoding="utf-8").replace("__TITLE__", esc(L["title"])).replace("/*LIBRARY*/null", json.dumps(page).replace("<", "\\u003c")).replace("<!--DATA-->", blobs)
    t = out.with_suffix(".tmp"); t.write_text(h, encoding="utf-8"); t.replace(out)
    if arg.site: safe.swap(out.with_name("versions.json"), json.dumps([[m["name"], [v["name"] for v in m["versions"]]] for m in L["models"]]).encode()); out.with_name("build.txt").write_text(page["build"])
    mb = out.stat().st_size / 2**20; print(f"wrote {out}  {mb:.1f} MB in {time.time() - t0:.0f} s")
    if arg.folder: print(f"plus {d}  {sum((d / n).stat().st_size for n in keep) / 2**20:.0f} MB. Keep the page and this folder together.")
    elif mb > CHAT_LIMIT_MB: print(f"WARNING: over {CHAT_LIMIT_MB} MB, too big to send in chat. Use --main to leave out unused options, --only for a few models, or --folder. Do not simplify the models.")
if __name__ == "__main__": main()
