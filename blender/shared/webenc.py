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

    def image(self, name, arr, S, q=88):
        a = np.asarray(arr, np.float32); h, w = a.shape[:2]
        im = bpy.data.images.new(name, w, h); im.colorspace_settings.name = 'Non-Color'
        p = np.ones((h, w, 4), np.float32); p[..., :3] = enc(a, S) / 255.0
        im.pixels.foreach_set(p.ravel()); f = os.path.join(self.bake, name + '.png'); im.filepath_raw = f; im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im)
        o = os.path.join(self.data, name + '.webp')
        subprocess.run(['/opt/homebrew/bin/cwebp', '-quiet', '-mt', '-q', str(q), '-m', '4', '-sharp_yuv', f, '-o', o], check=True); os.remove(f)
        self.man['tex'][name] = {'scale': S, 'bytes': os.path.getsize(o)}; print(f'{name}: {w}x{h} {os.path.getsize(o)/1e6:.2f} MB', flush=True)

    def put(self, a):
        while len(self.blob) % 4: self.blob.append(0)
        o = len(self.blob); self.blob.extend(np.ascontiguousarray(a).tobytes()); return [o, int(a.size)]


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
