"""Blender: how far (mm) each new triangle lies from the previous version's surface. Exact nearest-surface distance."""
import sys, numpy as np
from mathutils.bvhtree import BVHTree
d = np.load(sys.argv[-2]); V = d["V"].tolist()
tree = BVHTree.FromPolygons(V, d["before"].tolist(), all_triangles=True)
near = tree.find_nearest; pts = d["points"]
np.save(sys.argv[-1], np.fromiter((near(p)[3] for p in pts.tolist()), np.float32, len(pts)))
