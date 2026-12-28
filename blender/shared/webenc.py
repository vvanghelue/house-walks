"""Encoding helpers of the web exports: light maps to WebP, geometry to one binary blob."""
import bpy, os, subprocess
import numpy as np
rng = np.random.default_rng(1)
enc = lambda v, S: np.clip(np.clip(np.nan_to_num(v) / S, 0, 1) ** (1 / 2.2) * 255 + rng.uniform(0, 1, v.shape), 0, 255).astype(np.uint8)
yup = lambda v: np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1)
norm = lambda v: v / (np.linalg.norm(v, axis=1)[:, None] + 1e-12)
lum = lambda c: c @ np.array([.2126, .7152, .0722], np.float32)


class Out:
    def __init__(self, bake, data, man): self.bake, self.data, self.man, self.blob = bake, data, man, bytearray()

    def image(self, name, arr, S, q=88, sq=False, alpha=None):
        """sq: stored as (value / scale) ^ (1 / 4.4), three times finer steps in dark rooms; the viewer squares the picture first."""
        a = np.asarray(arr, np.float32); h, w = a.shape[:2]
        im = bpy.data.images.new(name, w, h, alpha=alpha is not None); im.colorspace_settings.name = 'Non-Color'
        p = np.ones((h, w, 4), np.float32); p[..., :3] = np.round(np.clip(np.nan_to_num(a) / S, 0, 1) ** (1 / 4.4) * 255) / 255.0 if sq else enc(a, S) / 255.0
        if alpha is not None: im.alpha_mode = 'CHANNEL_PACKED'; p[..., 3] = np.clip(alpha, 0, 1)
        im.pixels.foreach_set(p.ravel()); f = os.path.join(self.bake, name + '.png'); im.filepath_raw = f; im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im)
        o = os.path.join(self.data, name + '.webp')
        how = ['-near_lossless', str(-q), '-q', '60', '-m', '4'] if q < 0 else ['-q', str(q), '-m', '4', '-sharp_yuv', *(['-exact'] if alpha is not None else [])]                 # negative quality: nearly lossless, for light maps whose thin islands must not mix
        subprocess.run(['/opt/homebrew/bin/cwebp', '-quiet', '-mt', *how, f, '-o', o], check=True)
        if not os.environ.get('KEEP_PNG'): os.remove(f)
        self.man['tex'][name] = {'scale': S, 'bytes': os.path.getsize(o), **({'sq': 1} if sq else {})}; print(f'{name}: {w}x{h} {os.path.getsize(o)/1e6:.2f} MB', flush=True)

    def put(self, a):
        while len(self.blob) % 4: self.blob.append(0)
        o = len(self.blob); self.blob.extend(np.ascontiguousarray(a).tobytes()); return [o, int(a.size)]


def fill_holes(p):
    """Colour of a premultiplied picture; the empty parts take averages of ever larger blocks around them, so that no edge turns dark."""
    L = [(p[..., :3], p[..., 3])]
    while min(L[-1][1].shape) > 2: v, w = L[-1]; h, k = (n + n % 2 for n in w.shape); r = lambda q: np.pad(q, [(0, h - q.shape[0]), (0, k - q.shape[1])] + [(0, 0)] * (q.ndim - 2)).reshape(h // 2, 2, k // 2, 2, *q.shape[2:]).sum((1, 3)); L.append((r(v), r(w)))
    out = L[-1][0] / np.maximum(L[-1][1], 1e-6)[..., None]
    for v, w in L[-2::-1]: up = out.repeat(2, 0).repeat(2, 1)[:w.shape[0], :w.shape[1]]; f = np.clip(w * 4, 0, 1)[..., None]; out = v / np.maximum(w, 1e-6)[..., None] * f + up * (1 - f)
    return out


def quat(M):
    m = lambda i, j: M[:, i, j]
    q = np.stack([1 + m(0, 0) - m(1, 1) - m(2, 2), 1 - m(0, 0) + m(1, 1) - m(2, 2), 1 - m(0, 0) - m(1, 1) + m(2, 2), 1 + m(0, 0) + m(1, 1) + m(2, 2)], 1)
    i = q.argmax(1); r = np.sqrt(np.maximum(q[np.arange(len(q)), i], 1e-9)) * .5; f = .25 / r; c = np.empty((len(M), 4, 4))
    d1, d2, d3 = m(2, 1) - m(1, 2), m(0, 2) - m(2, 0), m(1, 0) - m(0, 1); s1, s2, s3 = m(0, 1) + m(1, 0), m(0, 2) + m(2, 0), m(1, 2) + m(2, 1)
    c[:, 0] = np.stack([r, s1 * f, s2 * f, d1 * f], 1); c[:, 1] = np.stack([s1 * f, r, s3 * f, d2 * f], 1)
    c[:, 2] = np.stack([s2 * f, s3 * f, r, d3 * f], 1); c[:, 3] = np.stack([d1 * f, d2 * f, d3 * f, r], 1)
    return norm(c[np.arange(len(M)), i])


def leaves(V, day, dusk, keep=1.0):
    """Root, size, rotation and light of oval leaves (5 vertices each) from their vertices; fewer leaves are each a little larger."""
    V = V.reshape(-1, 5, 3); s = rng.permutation(len(V))[:int(len(V) * keep)]; V, day, dusk = V[s], day[s], dusk[s]; P = lambda i: yup(V[:, i])
    x = P(1) - P(3); size = np.linalg.norm(x, axis=1) / .54; x = norm(x); y = norm(P(2) - P(0)); z = norm(np.cross(x, y)); y = norm(y + .095 * z); z = np.cross(x, y)
    return np.concatenate([P(0), (size * keep ** -.42)[:, None], quat(np.stack([x, y, z], 2)), day, dusk], 1)


def coverage(tri, w, h):
    """Texels whose centre lies in a triangle of the light map."""
    T = tri * [w, h] - .5; mask = np.zeros((h, w), bool)
    for t in T:
        x0, y0 = np.maximum(np.ceil(t.min(0) - .01), 0).astype(int); x1, y1 = np.minimum(np.floor(t.max(0) + .01), [w - 1, h - 1]).astype(int)
        if x1 < x0 or y1 < y0: continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); e = []
        for i in range(3):
            p, q = t[i], t[(i + 1) % 3]; e.append((q[0] - p[0]) * (Y - p[1]) - (q[1] - p[1]) * (X - p[0]))
        e = np.stack(e); mask[y0:y1 + 1, x0:x1 + 1] |= (e >= -.01).all(0) | (e <= .01).all(0)
    return mask


def clean_edges(a, tri, ring=4, floor=.62):
    """Where two parts touch, the last texels of a surface lie inside its neighbour and bake black: a dark hairline that flickers from afar.
    Bring the outer texels of each island back near the light found a little further inside, then refill the margin."""
    a = a.astype(np.float32); h, w = a.shape[:2]; mask = coverage(tri, w, h)
    near = lambda m: [np.roll(m, d, ax) for ax in (0, 1) for d in (1, -1)]

    def grow(v, known, n):                         # spread known values outwards, n texels
        v, known = v * known[..., None], known.copy()
        for _ in range(n):
            c = sum(k.astype(np.float32) for k in near(known)); s_ = sum(near(v)); new = ~known & (c > 0)
            v[new] = s_[new] / c[new][:, None]; known |= new
        return v, known

    def blur(v, n):
        for ax in (0, 1):
            c = np.cumsum(np.pad(v, [(n + 1, n) if i == ax else (0, 0) for i in (0, 1)]), ax, dtype=np.float64)
            v = (np.take(c, np.arange(2 * n + 1, c.shape[ax]), ax) - np.take(c, np.arange(0, c.shape[ax] - 2 * n - 1), ax)).astype(np.float32)
        return v
    L_ = lum(a) * mask; dark = mask & (L_ < .10 * blur(L_, 14) / np.maximum(blur(mask.astype(np.float32), 14), 1))
    for _ in range(2): dark = mask & np.logical_or.reduce([dark] + near(dark))
    v, k = grow(a, mask & ~dark, 9); fill = dark & k; a[fill] = v[fill]; inner = mask.copy()
    for _ in range(ring): inner &= np.logical_and.reduce(near(inner))
    ref, ok = grow(a, inner, ring + 1); edge = mask & ~inner & ok; low = edge & (lum(a) < lum(ref) * floor); a[low] = ref[low] * floor
    out, k = grow(a, mask, 10); a[k] = out[k]; return a


def buried(tri, pos, nor, n, bvh, step=2):
    """Texels of the light map that lie inside a wall or behind a ceiling: most rays that leave them meet the back of a face. tri: uv, pos and nor: 3D points and normal of each triangle."""
    from mathutils import Vector
    par, seen = list(range(len(tri))), {}                                                    # which triangles touch in the light map: islands
    def root(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for i, t in enumerate(np.round(tri * 65536).astype(int).tolist()):
        for q in t: j = seen.setdefault(tuple(q), i); par[root(i)] = root(j)
    label = np.full((n, n), -1, np.int32); cov, bad = np.zeros((n, n), bool), np.zeros((n, n), bool); cast = bvh.ray_cast; D = [Vector(d).normalized() for d in ((.31, .52, .79), (-.67, .24, -.70), (.45, -.83, .33))]
    for i, (t, P, N) in enumerate(zip(tri * n - .5, pos, nor)):
        d = (t[1, 0] - t[0, 0]) * (t[2, 1] - t[0, 1]) - (t[2, 0] - t[0, 0]) * (t[1, 1] - t[0, 1])
        if abs(d) < 1e-9: continue
        x0, y0 = np.maximum(np.ceil(t.min(0) - .01), 0).astype(int); x1, y1 = np.minimum(np.floor(t.max(0) + .01), n - 1).astype(int)
        if x1 < x0 or y1 < y0: continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); b = ((X - t[0, 0]) * (t[2, 1] - t[0, 1]) - (t[2, 0] - t[0, 0]) * (Y - t[0, 1])) / d; c = ((t[1, 0] - t[0, 0]) * (Y - t[0, 1]) - (X - t[0, 0]) * (t[1, 1] - t[0, 1])) / d
        m = (b > -.01) & (c > -.01) & (b + c < 1.01); cov[y0:y1 + 1, x0:x1 + 1] |= m; label[y0:y1 + 1, x0:x1 + 1][m] = root(i); k = m & (X % step == 0) & (Y % step == 0); ys, xs = Y[k], X[k]
        if not len(xs): continue
        p = P[0] + b[k][:, None] * (P[1] - P[0]) + c[k][:, None] * (P[2] - P[0]) + N * .002; dirs = [q if q.dot(Vector(N)) > 0 else -q for q in D]
        for x, y, o in zip(xs, ys, p.tolist()):
            o = Vector(o); s = 0
            for q in dirs:
                h = cast(o, q)
                if h[0] is not None and h[1].dot(q) > 0: s += 1
            if s >= 2: bad[y:y + step, x:x + step] = True
    return cov, bad & cov, label


def smooth_thin(a, ok, label, thin=12, rounds=60):
    """Spread the light along islands only a few texels wide, where the denoiser leaves blotches. Never from one island to another."""
    def box(m, r):                                                                           # how many set texels around each one
        for ax in (0, 1): c = np.cumsum(np.pad(m.astype(np.int32), [(r + 1, r) if i == ax else (0, 0) for i in (0, 1)]), ax); m = np.take(c, np.arange(2 * r + 1, c.shape[ax]), ax) - np.take(c, np.arange(0, c.shape[ax] - 2 * r - 1), ax)
        return m
    r = thin; core = box(ok, r) == (2 * r + 1) ** 2; m = ok & (box(core, r) == 0); n = len(a); at = np.flatnonzero(m); A = a.reshape(-1, 3); L = label.ravel(); OK = ok.ravel(); pos = np.full(n * n, -1, np.int32); pos[at] = np.arange(len(at)); N = []
    for d in (1, -1, n, -n): q = np.clip(at + d, 0, n * n - 1); same = OK[q] & (L[q] == L[at]) & (pos[q] >= 0); N.append(np.where(same, pos[q], np.arange(len(at))))
    v = A[at]
    for _ in range(rounds): v = .2 * v + .2 * (v[N[0]] + v[N[1]] + v[N[2]] + v[N[3]])
    A[at] = v; return a


def clean_buried(a, cov, bad, label=None):
    """Replace the hidden parts, and the two texels next to them and to each border, by the light found just inside; then fill the empty space smoothly so that the picture compresses well."""
    a = a.astype(np.float32).copy(); near = lambda m: [np.roll(m, d, ax) for ax in (0, 1) for d in (1, -1)]
    def grow(v, known, n):
        v, known = v * known[..., None], known.copy()
        for _ in range(n):
            c = sum(k.astype(np.float32) for k in near(known)); s = sum(near(v)); new = ~known & (c > 0); v[new] = s[new] / c[new][:, None]; known |= new
        return v, known
    ok = cov & ~np.logical_or.reduce([bad] + near(bad)); inner = ok
    for _ in range(2): inner = inner & np.logical_and.reduce(near(inner))
    ref, k = grow(a, inner, 4); e = ok & ~inner & k; a[e] = ref[e]
    if label is not None: a = smooth_thin(a, ok, label)
    a, k = grow(a, ok, 14)
    lost = cov & ~k; L = [(a * k[..., None], k.astype(np.float32))]                          # empty space: averages of ever larger blocks
    while len(L[-1][1]) > 8 and len(L[-1][1]) % 2 == 0: v, w = L[-1]; r = lambda q: q.reshape(len(q) // 2, 2, len(q) // 2, 2, *q.shape[2:]).sum((1, 3)); L.append((r(v), r(w)))
    out = L[-1][0] / np.maximum(L[-1][1], 1e-9)[..., None]
    for v, w in L[-2::-1]: up = out.repeat(2, 0).repeat(2, 1); f = np.minimum(w, 1)[..., None]; out = v / np.maximum(w, 1e-9)[..., None] * f + up * (1 - f)
    print('  hidden', round(100 * bad.sum() / cov.sum(), 1), '% of the surface', flush=True); return out
