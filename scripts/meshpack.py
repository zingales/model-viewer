"""Pack the versions of a model exactly, one part per version.
Nothing is rounded: coordinates are the STL's own 32-bit numbers and every triangle is kept.
Part k holds only the points and triangles that no earlier version has, and which triangles of earlier parts version k uses again.
It depends on versions 1 to k alone, so adding a version leaves the earlier parts as they are, byte for byte, and only its own part has to be made."""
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

def _mix(a):
    h = np.zeros(len(a), np.uint64)
    with np.errstate(over="ignore"):
        for c in range(3): h = (h ^ a[:, c].astype(np.uint64)) * np.uint64(0x9E3779B97F4A7C15); h ^= h >> np.uint64(29)
    return h

def _find(pool, rows):
    """where each row first stands in pool, or -1. Sorted by a short code for speed, but the rows themselves are compared"""
    if not len(pool) or not len(rows): return np.full(len(rows), -1, np.int64)
    h = _mix(pool); o = np.argsort(h, kind="stable"); z = h[o]; twin = np.flatnonzero(z[1:] == z[:-1])
    if (pool[o[twin]] != pool[o[twin + 1]]).any():             # two different rows with one code: sort by the rows instead
        _, i = unique_rows(np.concatenate([pool, rows]).astype(np.uint32)); at = np.full(i.max() + 1, -1, np.int64); n = len(pool); at[i[:n][::-1]] = np.arange(n)[::-1]; return at[i[n:]]
    q = _mix(rows); i = np.searchsorted(z, q); i[i == len(z)] = 0; i = o[i]; return np.where((pool[i] == rows).all(1), i, -1)

def _again(x):
    """1 for the second time a number is listed, 2 for the third, and so on"""
    o = np.argsort(x, kind="stable"); z = x[o]; n = np.arange(len(x)); out = np.empty(len(x), np.int64); out[o] = n - np.maximum.accumulate(np.where(np.r_[True, z[1:] != z[:-1]], n, 0)); return out

class Pack:
    """the versions of one model, packed one after the other. Give it info and parts of earlier versions to go on from there.
    info: one entry per version: at, new, old, tris = where its points start and how many of each; keep = [earlier part, bytes]; need = parts to load; cut = bytes of the shape.
    P, T = all points and triangles so far; has[k] = which triangles version k has (those up to part k)"""
    def __init__(self, info=(), parts=()):
        self.info, self.parts, self.has = [], [], []; p, t = [], []; self.P = np.zeros((0, 3), np.uint32); self.T = np.zeros((0, 3), np.int64)
        for q, b in zip(info, parts): x, y, h = open_part(q, b, self.info); p.append(x); t.append(y); self.info.append(q); self.parts.append(b); self.has.append(h)
        if p: self.P, self.T = np.concatenate(p), np.concatenate(t)

    def add(self, mesh):
        k, n = len(self.info), len(mesh); u, i = unique_rows(mesh.reshape(-1, 3)); i = i.reshape(-1, 3); assert (u[i] == mesh).all(), "points changed"
        spot = _find(self.P, u); L, tid = unique_rows(turn(i).astype(np.uint32)); copy = np.zeros(len(L), np.int64); mine = tid      # L: its triangles in order, each once
        if len(L) < n:
            print(f"  note: version {k + 1} lists {n - len(L)} triangle(s) twice; kept as they are"); c = _again(tid); d = int(c.max()) + 1; key, mine = np.unique(tid * d + c, return_inverse=True); L, copy = L[key // d], key % d
        g = spot[L]; known = np.flatnonzero((g >= 0).all(1)); at = np.full(len(L), -1, np.int64); at[known] = _find(self.T, g[known])
        if copy.any():                             # the second copy of a triangle is the second one in the pool, if there is one
            _, ids = unique_rows(self.T.astype(np.uint32)) if len(self.T) else (0, np.zeros(0, np.int64)); nth = _again(ids); d = int(max(nth.max(initial=0), copy.max())) + 1; z = np.flatnonzero(copy); z = z[at[z] >= 0]
            pool = ids * d + nth; o = np.argsort(pool); ask = ids[at[z]] * d + copy[z]; w = np.searchsorted(pool[o], ask); w[w == len(o)] = 0; at[z] = np.where(pool[o[w]] == ask, o[w], -1) if len(o) else -1
        hit = np.zeros(len(self.T), bool); hit[at[at >= 0]] = True; xyz = u.view(np.float32).astype(float); t = np.flatnonzero(at < 0)
        if len(t): t = t[np.argsort(_near(xyz[L[t]].mean(1)), kind="stable")]
        flat = L[t].ravel().astype(np.int64); _, f = np.unique(flat, return_index=True); used = flat[np.sort(f)]; old = spot[used] >= 0; loc = np.empty(len(u), np.int64); loc[used] = np.arange(len(used)); idx = loc[flat]
        top = np.maximum.accumulate(idx) if len(idx) else idx; back = (np.r_[-1, top[:-1]] + 1 - idx) if len(idx) else idx           # 0 means "the next point not seen yet"
        fresh, seen = used[~old], spot[used[old]]; dv = np.diff(u[fresh], axis=0, prepend=np.zeros((1, 3), np.uint32)); have = len(self.P); spot[fresh] = have + np.arange(len(fresh))
        start = np.cumsum([0, *(q["tris"] for q in self.info)]); keep = [(j, np.packbits(hit[a:b], bitorder="little").tobytes()) for j, (a, b) in enumerate(zip(start, start[1:])) if hit[a:b].any()]
        raw = [b"".join(_planes(_zig(dv[:, a])) for a in range(3)) + _planes(_zig(np.diff(seen, prepend=0))) + np.packbits(old, bitorder="little").tobytes() + _planes(back), *[b for _, b in keep]]
        with ThreadPoolExecutor(6) as ex: small = list(ex.map(squeeze, raw))
        owner = np.searchsorted(np.cumsum([*(q["new"] for q in self.info), len(fresh)]), spot, side="right"); need = sorted({k, *(j for j, _ in keep), *np.unique(owner).tolist()}); assert need[-1] == k
        q = dict(at=have, new=len(fresh), old=int(old.sum()), tris=len(t), keep=[[j, len(x)] for (j, _), x in zip(keep, small[1:])], need=need, cut=len(small[0])); part = b"".join(small)
        # open what was packed, and compare it with the triangles as they were read
        P, T, has = open_part(q, part, self.info); self.P = np.concatenate([self.P, P]); self.T = np.concatenate([self.T, T]); at[t] = len(hit) + np.arange(len(t)); there = np.zeros(len(self.T), bool); there[at] = True
        assert (self.P[self.T[at[mine]]] == np.take_along_axis(mesh, ((i.argmin(1)[:, None] + np.arange(3)) % 3)[:, :, None], 1)).all() and there.sum() == n and (there == has).all(), "packed copy differs from the source"
        self.info.append(q); self.parts.append(part); self.has.append(has)

    def mask(self, k):
        """which of all triangles version k has"""
        m = np.zeros(len(self.T), bool); m[:len(self.has[k])] = self.has[k]; return m

def open_part(q, part, info):
    """the points and triangles a part adds, and which triangles up to there its version has"""
    b = np.frombuffer(gzip.decompress(part[:q["cut"]]), np.uint8); p = 0; first = np.cumsum([0, *(x["tris"] for x in info), q["tris"]])
    def planes(n):
        nonlocal p
        a = np.stack([b[p + i * n:p + (i + 1) * n] for i in range(4)], 1).copy().view("<u4").ravel(); p += 4 * n; return a
    run = lambda z: np.cumsum((z >> 1) ^ (0 - (z & 1)), dtype=np.uint32)
    P = np.stack([run(planes(q["new"])) for _ in range(3)], 1); seen = run(planes(q["old"])); n = q["new"] + q["old"]; w = (n + 7) // 8
    old = np.unpackbits(b[p:p + w], bitorder="little")[:n].astype(bool); p += w; back = planes(3 * q["tris"]).astype(np.int64); g = np.empty(n, np.int64); g[old] = seen; g[~old] = q["at"] + np.arange(q["new"])
    i = np.cumsum(back == 0) - 1; z = back != 0; i[z] += 1 - back[z]; M = np.zeros(first[-1], bool); M[first[-2]:] = True; s = q["cut"]
    for j, size in q["keep"]: M[first[j]:first[j + 1]] = np.unpackbits(np.frombuffer(gzip.decompress(part[s:s + size]), np.uint8), bitorder="little")[:info[j]["tris"]]; s += size
    return P, g[i].reshape(-1, 3), M
