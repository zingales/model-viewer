"""Pack the versions of a model exactly, one part per version.
Nothing is rounded: coordinates are the STL's own 32-bit numbers and every triangle is kept.
Part k holds only the points and triangles that no earlier version has, and which triangles of earlier parts version k uses again.
It depends on versions 1 to k alone, so adding a version leaves the earlier parts as they are, byte for byte."""
import gzip, numpy as np
from concurrent.futures import ThreadPoolExecutor

squeeze = lambda b: gzip.compress(b, 6, mtime=0)      # no time in it: the same data must give the same bytes

def unique_rows(a):
    """sorted rows without repeats, and where each row went"""
    k = a[:, 0].astype(np.uint64) << np.uint64(32) | a[:, 1].astype(np.uint64); o = np.lexsort((a[:, 2], k)); s = a[o]
    new = np.r_[True, (s[1:] != s[:-1]).any(1)]; inv = np.empty(len(a), np.int64); inv[o] = np.cumsum(new) - 1
    return s[new], inv

def turn(t):
    """start each triangle at its lowest corner; keeps which way it faces"""
    k = t.argmin(1)[:, None]; return np.take_along_axis(t, (k + np.arange(3)) % 3, 1)

def _planes(z):
    b = z.astype("<u4").view(np.uint8).reshape(-1, 4); return b"".join(b[:, i].tobytes() for i in range(4))
def _zig(d):
    d = d.astype(np.uint32).view(np.int32); return ((d << 1) ^ (d >> 31)).view(np.uint32)
def _near(c):
    """a number that is close for triangles that are close"""
    q = ((c - c.min(0)) / max(np.ptp(c, 0).max(), 1e-9) * 2047).astype(np.int64); m = np.zeros(len(c), np.int64)
    for b in range(11):
        for a in range(3): m |= ((q[:, a] >> b) & 1) << (3 * b + a)
    return m

def pack(meshes):
    """returns info (one entry per version: at, new, old, tris = where its points start and how many of each; keep = [earlier part, bytes]; need = parts to load; cut = bytes of the shape),
    the parts, and all points, all triangles, and which triangles each version has"""
    n = [len(m) for m in meshes]
    with ThreadPoolExecutor(4) as ex: per = list(ex.map(lambda m: unique_rows(m.reshape(-1, 3)), meshes))
    V, inv = unique_rows(np.concatenate([u for u, _ in per])); want = []; s = 0
    for (u, i), m in zip(per, meshes):
        want.append(turn(inv[s:s + len(u)][i].reshape(-1, 3))); s += len(u)
        assert (V[want[-1]] == np.take_along_axis(m, ((lambda t: t.argmin(1)[:, None] + np.arange(3))(inv[s - len(u):s][i].reshape(-1, 3)) % 3)[:, :, None], 1)).all(), "points changed"
    del per; W = np.concatenate(want); start = np.cumsum([0, *n]); T, tid = unique_rows(W); again = np.zeros(len(W), np.int64)      # again: 1 for the second copy of a triangle in one file, and so on
    for k in range(len(n)):
        x = tid[start[k]:start[k + 1]]; o = np.argsort(x, kind="stable"); z = x[o]; first = np.r_[True, z[1:] != z[:-1]]
        again[start[k] + o] = np.arange(n[k]) - np.maximum.accumulate(np.where(first, np.arange(n[k]), 0))
        if not first.all(): print(f"  note: version {k + 1} lists {n[k] - first.sum()} triangle(s) twice; kept as they are")
    if d := int(again.max()):
        key, tid = np.unique(tid * (d + 1) + again, return_inverse=True); T = T[key // (d + 1)]
    first = np.full(len(T), len(n)); 
    for k in reversed(range(len(n))): first[tid[start[k]:start[k + 1]]] = k
    xyz = V.view(np.float32).astype(float); where = np.full(len(V), -1, np.int64); owner = np.zeros(len(V), np.int64); have = 0; own = []; info = []; raw = []; points = []; loc = np.empty(len(V), np.int64)
    for k in range(len(n)):
        t = np.flatnonzero(first == k)
        if len(t): t = t[np.argsort(_near(xyz[T[t]].mean(1)), kind="stable")]
        flat = T[t].ravel(); _, f = np.unique(flat, return_index=True); used = flat[np.sort(f)]; old = where[used] >= 0; loc[used] = np.arange(len(used)); idx = loc[flat]
        top = np.maximum.accumulate(idx) if len(idx) else idx; back = (np.r_[-1, top[:-1]] + 1 - idx) if len(idx) else idx           # 0 means "the next point not seen yet"
        fresh, seen = used[~old], where[used[old]]; dv = np.diff(V[fresh], axis=0, prepend=np.zeros((1, 3), np.uint32))
        where[fresh] = have + np.arange(len(fresh)); owner[fresh] = k; points.append(V[fresh]); has = np.zeros(len(T), bool); has[tid[start[k]:start[k + 1]]] = True
        keep = [(j, np.packbits(has[o], bitorder="little").tobytes()) for j, o in enumerate(own) if has[o].any()]
        raw.append([b"".join(_planes(_zig(dv[:, a])) for a in range(3)) + _planes(_zig(np.diff(seen, prepend=0))) + np.packbits(old, bitorder="little").tobytes() + _planes(back), *[b for _, b in keep]])
        need = sorted({k, *(j for j, _ in keep), *np.flatnonzero(np.bincount(owner[T[has]].ravel(), minlength=1)).tolist()})
        info.append(dict(at=have, new=len(fresh), old=int(old.sum()), tris=len(t), keep=[j for j, _ in keep], need=need)); have += len(fresh); own.append(t)
    with ThreadPoolExecutor(6) as ex: small = list(ex.map(squeeze, [b for r in raw for b in r]))
    parts = []; i = 0
    for q, r in zip(info, raw):
        b = small[i:i + len(r)]; i += len(r); q["cut"] = len(b[0]); q["keep"] = [[j, len(x)] for j, x in zip(q["keep"], b[1:])]; parts.append(b"".join(b))
    P = np.concatenate(points); order = np.concatenate(own); Q = where[T[order]]; number = np.empty(len(T), np.int64); number[order] = np.arange(len(T)); mask = np.zeros((len(n), len(T)), bool)
    for k in range(len(n)): mask[k][number[tid[start[k]:start[k + 1]]]] = True
    # take it apart again and compare
    A, B, C = unpack(info, parts); assert (A == P).all() and (B == Q).all() and (C == mask).all() and (mask.sum(1) == n).all(), "packed copy differs from the source"
    for k in range(len(n)):          # and against the triangles as they were read
        a = where[want[k]]; b = Q[mask[k]]; key = lambda t: np.sort(t[:, 0].astype(np.uint64) << np.uint64(42) ^ t[:, 1].astype(np.uint64) << np.uint64(21) ^ t[:, 2].astype(np.uint64)) if len(P) < 1 << 21 else unique_rows(t.astype(np.uint32))[0]
        assert (key(a) == key(b)).all(), "triangles changed"
        for j in info[k]["need"]: assert j <= k
    return info, parts, P, Q, mask

def unpack(info, parts):
    P = []; T = []; M = np.zeros((len(parts), sum(q["tris"] for q in info)), bool); first = np.cumsum([0, *(q["tris"] for q in info)])
    for k, (q, part) in enumerate(zip(info, parts)):
        b = np.frombuffer(gzip.decompress(part[:q["cut"]]), np.uint8); p = 0
        def planes(n):
            nonlocal p
            a = np.stack([b[p + i * n:p + (i + 1) * n] for i in range(4)], 1).copy().view("<u4").ravel(); p += 4 * n; return a
        run = lambda z: np.cumsum((z >> 1) ^ (0 - (z & 1)), dtype=np.uint32)
        P.append(np.stack([run(planes(q["new"])) for _ in range(3)], 1)); seen = run(planes(q["old"])); n = q["new"] + q["old"]; w = (n + 7) // 8
        old = np.unpackbits(b[p:p + w], bitorder="little")[:n].astype(bool); p += w; back = planes(3 * q["tris"]).astype(np.int64); g = np.empty(n, np.int64); g[old] = seen; g[~old] = q["at"] + np.arange(q["new"])
        i = np.cumsum(back == 0) - 1; z = back != 0; i[z] += 1 - back[z]; T.append(g[i].reshape(-1, 3)); M[k, first[k]:first[k + 1]] = True; s = q["cut"]
        for j, size in q["keep"]: M[k, first[j]:first[j + 1]] = np.unpackbits(np.frombuffer(gzip.decompress(part[s:s + size]), np.uint8), bitorder="little")[:info[j]["tris"]]; s += size
    return np.concatenate(P), np.concatenate(T), M
