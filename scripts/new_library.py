"""Write a starter library.json from a folder.   python new_library.py FOLDER library.json [title]
Each subfolder becomes a model and its files the versions, oldest first. Loose files become one model each. Then edit names, order and notes."""
import json, os, sys, time
from pathlib import Path
EXT = {".stl", ".obj", ".glb", ".gltf", ".ply", ".fbx", ".dae", ".blend"}
src, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
if out.exists(): raise SystemExit(f"{out} already exists; edit it instead")
if not src.is_dir(): raise SystemExit(f"{src} is not a folder")
ver = lambda f: dict(name=f.stem.replace("_", " "), date=time.strftime("%Y-%m-%d", time.localtime(f.stat().st_mtime)), note="", file=Path(os.path.relpath(f, out.parent)).as_posix())
found = lambda d: sorted((f for f in d.iterdir() if f.is_file() and f.suffix.lower() in EXT), key=lambda f: f.stat().st_mtime)
models = [dict(name=d.name.replace("_", " "), versions=[ver(f) for f in found(d)]) for d in sorted(src.iterdir()) if d.is_dir() and found(d)]
models += [dict(name=f.stem.replace("_", " "), versions=[ver(f)]) for f in found(src)]
if not models: raise SystemExit("No model files found")
out.write_text(json.dumps(dict(title=sys.argv[3] if len(sys.argv) > 3 else src.name, output="viewer.html", unit="mm", up="+Z", front="-Y", line_up="bottom", models=models), indent=2), encoding="utf-8")
print(f"wrote {out}: {len(models)} models, {sum(len(m['versions']) for m in models)} versions")
