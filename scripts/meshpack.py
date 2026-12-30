"""Pack several versions of a model into one exact blob.
Nothing is rounded: coordinates are the STL's own 32-bit numbers and every triangle is kept.
Points and triangles that versions share are stored once; each triangle carries one bit per version."""
import gzip, numpy as np

def unique_rows(a):
    o = np.lexsort(a.T[::-1]); s = a[o]
    new = np.r_[True, (s[1:] != s[:-1]).any(1)]
    inv = np.empty(len(a), np.int64); inv[o] = np.cumsum(new) - 1
    return s[new], inv

def turn(t):
    """start each triangle at its lowest corner; keeps which way it faces"""
    k = t.argmin(1)[:, None]; return np.take_along_axis(t, (k + np.arange(3)) % 3, 1)

def _planes(z):
    b = z.astype("<u4").view(np.uint8).reshape(-1, 4); return b"".join(b[:, i].tobytes() for i in range(4))
def _zig(d):
    d = d.astype(np.uint32).view(np.int32); return ((d << 1) ^ (d >> 31)).view(np.uint32)

def pack(meshes):
    ntri = [len(m) for m in meshes]
    V, inv = unique_rows(np.concatenate([m.reshape(-1, 3) for m in meshes]))
    want = turn(inv.reshape(-1, 3)); _, same = unique_rows(want)
    again = np.zeros(len(want), np.int64); s = 0                               # 1 for the second copy of a triangle in one file, and so on
    for i, n in enumerate(ntri):
        k = same[s:s + n]; o = np.argsort(k, kind="stable"); z = k[o]; start = np.r_[True, z[1:] != z[:-1]]
        again[s + o] = np.arange(n) - np.maximum.accumulate(np.where(start, np.arange(n), 0))
        if not start.all(): print(f"  note: version {i + 1} lists {n - start.sum()} triangle(s) twice; kept as they are")
        s += n
    T, tinv = unique_rows(np.column_stack([want, again])); T = T[:, :3]
    assert (V[inv] == np.concatenate([m.reshape(-1, 3) for m in meshes])).all() and (T[tinv] == want).all(), "points or triangles changed"
    mask = np.zeros(len(T), np.uint32); s = 0
    for i, n in enumerate(ntri):
        k = tinv[s:s + n]; s += n
        assert len(np.unique(k)) == n, "triangles merged"
        mask[k] |= 1 << i
    xyz = V.view(np.float32).astype(float); c = xyz[T].mean(1)
    q = ((c - c.min(0)) / max(np.ptp(c, 0).max(), 1e-9) * 2047).astype(np.int64); m = np.zeros(len(T), np.int64)
    for b in range(11):
        for a in range(3): m |= ((q[:, a] >> b) & 1) << (3 * b + a)
    o = np.lexsort((m, mask)); T, mask = T[o], mask[o]
    flat = T.ravel(); _, first = np.unique(flat, return_index=True); order = flat[np.sort(first)]
    new = np.empty(len(V), np.int64); new[order] = np.arange(len(order)); V = V[order]; idx = new[flat]; T = idx.reshape(-1, 3)
    top = np.maximum.accumulate(idx); back = np.r_[-1, top[:-1]] + 1 - idx      # 0 means "the next new point"
    dv = np.diff(V, axis=0, prepend=np.zeros((1, 3), np.uint32))
    raw = b"".join(_planes(_zig(dv[:, a])) for a in range(3)) + _planes(back) + _planes(mask)
    info, blob = dict(nv=len(V), nt=len(T), versions=ntri), gzip.compress(raw, 6)
    a, b, c = unpack(info, blob)
    assert (a == V).all() and (b == T).all() and (c == mask).all(), "packed copy differs from the STLs"
    return info, blob, V, T, mask

def unpack(info, blob):
    b = np.frombuffer(gzip.decompress(blob), np.uint8); p = 0; nv, nt = info["nv"], info["nt"]
    def planes(n):
        nonlocal p
        a = np.stack([b[p + i * n:p + (i + 1) * n] for i in range(4)], 1).copy().view("<u4").ravel(); p += 4 * n; return a
    V = np.stack([np.cumsum((z >> 1) ^ (0 - (z & 1)), dtype=np.uint32) for z in (planes(nv) for _ in range(3))], 1)
    back = planes(3 * nt).astype(np.int64); mask = planes(nt)
    idx = np.cumsum(back == 0) - 1; k = back != 0; idx[k] = idx[k] + 1 - back[k]
    return V, idx.reshape(-1, 3), mask

