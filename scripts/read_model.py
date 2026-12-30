"""Read a model as exact 32-bit coordinates: STL and OBJ here, everything else through Blender."""
import os, shutil, subprocess, tempfile, glob
from pathlib import Path
import numpy as np

def find_blender(old=False):
    """old=True: a version before 5, the last that opens .dae files"""
    d = (lambda c: c + ":/") if os.name == "nt" else (lambda c: f"/mnt/{c.lower()}/")       # under WSL, use the Windows Blender
    tools = sorted(glob.glob(d("D") + "Tools/Blender*/blender.exe") + glob.glob(d("C") + "Program Files/Blender Foundation/Blender */blender.exe"), reverse=True)
    if old: tools = [x for x in tools if "Blender-4" in x or "Blender 4" in x]; first = [os.environ.get("BLENDER_4")]
    else: first = [os.environ.get("BLENDER"), shutil.which("blender"), d("C") + "Program Files (x86)/Steam/steamapps/common/Blender/blender.exe", "/Applications/Blender.app/Contents/MacOS/Blender"]
    return next((x for x in first + tools if x and Path(x).exists()), None)

def run_blender(script, *args, open_file=None, old=False):
    exe = find_blender(old)
    win = os.name != "nt" and str(exe).endswith(".exe")
    p = lambda x: subprocess.run(["wslpath", "-w", str(x)], capture_output=True, text=True, check=True).stdout.strip() if win and isinstance(x, Path) else str(x)
    if not exe: raise SystemExit("Blender" + (" 4 (needed for .dae files)" if old else "") + " not found. Set the " + ("BLENDER_4" if old else "BLENDER") + " environment variable to its full path.")
    r = subprocess.run([exe, "--background", "--factory-startup", "--disable-autoexec", "--python-exit-code", "1", *([p(open_file)] if open_file else []),
                        "--python", p(Path(__file__).resolve().with_name(script)), "--", *map(p, args)], capture_output=True, text=True, errors="replace")
    if r.returncode: raise SystemExit(f"Blender could not run {script}:\n" + (r.stdout + r.stderr)[-1500:])

def stl(path):
    b = Path(path).read_bytes(); n = int.from_bytes(b[80:84], "little") if len(b) >= 84 else -1
    if n >= 0 and len(b) >= 84 + 50 * n and not (b[:5] == b"solid" and b"facet" in b[:1000]):
        return np.frombuffer(b, dtype=[("n", "V12"), ("v", "<u4", (3, 3)), ("a", "<u2")], count=n, offset=84)["v"].copy()
    if b[:5] != b"solid" or b"endsolid" not in b[-300:]: raise SystemExit(f"{path}: not a complete STL")
    v = np.array([l.split()[1:4] for l in b.decode(errors="replace").splitlines() if l.strip().startswith("vertex")], dtype=np.float64)
    if len(v) % 3: raise SystemExit(f"{path}: not a complete STL")
    return v.astype("<f4").view("<u4").reshape(-1, 3, 3)

def obj(path):
    v, f = [], []
    with open(path, encoding="utf-8", errors="replace") as h:
        for l in h:
            if l.startswith("v "): v.append(l.split()[1:4])
            elif l.startswith("f "):
                c = [int(x.split("/")[0]) for x in l.split()[1:]]; c = [x - 1 if x > 0 else len(v) + x for x in c]
                f += [(c[0], c[i], c[i + 1]) for i in range(1, len(c) - 1)]
    return np.array(v, dtype=np.float64).astype("<f4").view("<u4")[np.array(f, np.int64)]

def axis(s):
    """'+Z' -> (column, minus?)"""
    s = s.upper().strip(); s = s if s[0] in "+-" else "+" + s
    return "XYZ".index(s[1]), s[0] == "-"

def read(path, up="+Z", front="-Y", scale=1, objects=None):
    """triangles as raw bits, turned so up is +Y and front is +Z. Turning only swaps axes and signs, so it is exact."""
    path = Path(path); e = path.suffix.lower()
    if e == ".stl": t = stl(path)
    elif e == ".obj": t = obj(path)
    elif e in (".blend", ".glb", ".gltf", ".ply", ".fbx", ".dae"):
        with tempfile.TemporaryDirectory() as d:
            run_blender("convert.py", path, Path(d) / "m.npy", "|".join([objects] if isinstance(objects, str) else objects or []), open_file=path if e == ".blend" else None, old=e == ".dae")
            t = np.load(f"{d}/m.npy").view("<u4")
    else: raise SystemExit(f"{path}: {e} is not supported. Export it as STL first.")
    if not len(t): raise SystemExit(f"{path}: no triangles found")
    return place(t, up, front, scale, path)

def place(t, up="+Z", front="-Y", scale=1, path="model"):
    """turn raw coordinates so up is +Y and front is +Z"""
    if scale != 1: t = (t.view("<f4").astype(float) * scale).astype("<f4").view("<u4")
    if not np.isfinite(t.view("<f4")).all(): raise SystemExit(f"{path}: has broken coordinates (not numbers)")
    (u, un), (f, fn) = axis(up), axis(front)
    if u == f: raise SystemExit(f"up {up} and front {front} are on the same axis")
    U, F = np.zeros(3), np.zeros(3); U[u] = -1 if un else 1; F[f] = -1 if fn else 1; R = np.cross(U, F); r = int(np.abs(R).argmax())
    flip = lambda c, neg: c ^ np.uint32(0x80000000 if neg else 0)
    return np.stack([flip(t[..., r], R[r] < 0), flip(t[..., u], un), flip(t[..., f], fn)], -1)
