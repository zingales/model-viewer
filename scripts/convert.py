"""Blender: save a file's visible meshes as triangles (Blender's axes: Z up, front towards -Y). Modifiers are applied."""
import bpy, sys, numpy as np
src, out, names = sys.argv[-3:]; names = [n for n in names.split("|") if n]; e = src.lower().rsplit(".", 1)[1]
if e != "blend":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    {"glb": lambda: bpy.ops.import_scene.gltf(filepath=src), "gltf": lambda: bpy.ops.import_scene.gltf(filepath=src),
     "dae": lambda: bpy.ops.wm.collada_import(filepath=src), "ply": lambda: bpy.ops.wm.ply_import(filepath=src), "fbx": lambda: bpy.ops.import_scene.fbx(filepath=src)}[e]()
missing = [n for n in names if n not in bpy.data.objects]
if missing: raise SystemExit("not in the file: " + ", ".join(missing) + ". It has: " + ", ".join(o.name for o in bpy.data.objects if o.type == "MESH"))
dg = bpy.context.evaluated_depsgraph_get(); parts = []
for o in bpy.context.view_layer.objects:
    if o.type not in {"MESH", "CURVE", "SURFACE", "FONT", "META"} or (o.name not in names if names else not o.visible_get()): continue
    x = o.evaluated_get(dg); m = x.to_mesh(); m.calc_loop_triangles(); M = np.array(x.matrix_world)
    v = np.empty(len(m.vertices) * 3); m.vertices.foreach_get("co", v); v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    t = np.empty(len(m.loop_triangles) * 3, "i4"); m.loop_triangles.foreach_get("vertices", t); t = t.reshape(-1, 3)
    parts.append(v[t if np.linalg.det(M[:3, :3]) > 0 else t[:, ::-1]]); x.to_mesh_clear()
np.save(out, (np.concatenate(parts) if parts else np.zeros((0, 3, 3))).astype("<f4"))
