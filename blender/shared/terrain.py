"""Terrain, rocks and ground cover helpers."""
from common import *
from plants import *
from mathutils import noise as mn, Vector


def sm(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def polydist(P, x, y):
    """Distance to a polyline, arc length of the nearest point, side (+ = right of the path)."""
    P = np.array(P, float); best = np.full(x.shape, 1e9); arc = np.zeros(x.shape); side = np.zeros(x.shape); s = 0
    for a, b in zip(P, P[1:]):
        d = b - a; L = np.hypot(*d); u = np.clip(((x - a[0]) * d[0] + (y - a[1]) * d[1]) / L ** 2, 0, 1); px, py = x - a[0] - u * d[0], y - a[1] - u * d[1]; q = np.hypot(px, py)
        m = q < best - 1e-9; best = np.where(m, q, best); arc = np.where(m, s + u * L, arc); side = np.where(m, np.sign(d[1] * px - d[0] * py), side); s += L
    return best, arc, side


_G = np.random.default_rng(8).uniform(-1, 1, (256, 256))


def vn(x, y):
    """Smooth value noise, -1 to 1."""
    i, j = np.floor(x).astype(int), np.floor(y).astype(int); u, v = x - i, y - j; u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v); g = lambda a, b: _G[a & 255, b & 255]
    return (g(i, j) * (1 - u) + g(i + 1, j) * u) * (1 - v) + (g(i, j + 1) * (1 - u) + g(i + 1, j + 1) * u) * v


def rock_mesh(name, seed, sub=5, flat=.55):
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)
    for v in bm.verts:
        p = v.co.normalized(); s = Vector((seed * 3.1, seed * 1.7, seed * .9)); q = Vector([math.copysign(abs(t) ** .62, t) for t in p]); q *= .80
        q *= 1 + .34 * mn.noise(p * 1.1 + s) + .13 * mn.noise(p * 2.7 + s); q += p * (.05 * mn.noise(p * 5 + s) + .035 * mn.noise(p * 9 + s) + .015 * mn.noise(p * 17 + s)); q.z *= flat; v.co = q
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); smooth(me); return me


def conifer(name, rng, H, R, low=.05, step=.36, size=.40, narrow=1.0):
    """Fir: whorls of drooping branches that carry flat sprays. Metres. Returns wood and leaves."""
    V, T, o, P, D, Rn = [], [], 0, [], [], []
    def limb(a, b, r0, r1, n):
        nonlocal o
        d = b - a; d = d / np.linalg.norm(d); s = np.cross(d, [.3, .8, .5]); s /= np.linalg.norm(s); t = np.cross(d, s); q = np.arange(n) * 2 * np.pi / n
        for p, r in ((a, r0), (b, r1)): V.append(p + r * (np.cos(q)[:, None] * s + np.sin(q)[:, None] * t))
        i = np.arange(n); j = (i + 1) % n; T.append(np.stack([o + i, o + j, o + n + j], 1)); T.append(np.stack([o + i, o + n + j, o + n + i], 1)); o += 2 * n
    r = lambda z: max(.02, .021 * H * (1 - z / H) ** .9)
    for a, b in zip(np.linspace(-.3, H, 9), np.linspace(-.3, H, 9)[1:]): limb(np.array([0, 0, a]), np.array([0, 0, b]), r(max(a, 0)), r(b), 9)
    z = H * low
    while z < H - .15:
        u = z / H; L = R * (1 - u) ** (.82 * narrow) * min(1, .55 + u * 4)
        for a in np.linspace(0, 6.283, 6 if u < .8 else 5, endpoint=False) + rng.uniform(0, 1.2):
            l = L * rng.uniform(.62, 1.15) + .12; d = np.array([math.cos(a), math.sin(a), 0]); dr = rng.uniform(.10, .34) * (1 - u) - .35 * u; tip = np.array([0, 0, z]) + d * l + [0, 0, -dr * l]; limb(np.array([0, 0, z]), tip, .012 * l + .004, .003, 4)
            tone = rng.uniform(0, 1); side = np.array([-d[1], d[0], 0])
            for t in np.arange(.12, 1.01, min(.5, .125 / l)):
                b = np.array([0, 0, z]) + (tip - [0, 0, z]) * t
                for s in (-1, 1): P.append(b); D.append(side * s * rng.uniform(.6, 1.1) + d * .75 + [0, 0, -.28 - .2 * rng.uniform()]); Rn.append(tone * .5 + rng.uniform(0, .5))
        z += step * rng.uniform(.75, 1.25) * (1 - .45 * u)
    w = mesh_np(name + ' wood', np.concatenate(V), np.concatenate(T)); smooth(w); return w, leaf_cloud(name + ' leaves', rng, np.array(P), np.array(D), size * (1.25 if R > 4 else 1), OVAL, np.array(Rn))


def fern_patch(name, rng, n=5, h0=.25, h1=.5, size=.085):
    P, D, R = [], [], []
    for _ in range(n):
        c = rng.uniform(-.42, .42, 2); h = rng.uniform(h0, h1); tone = rng.uniform(0, 1)
        for a in np.linspace(0, 6.28, 9, endpoint=False) + rng.uniform(0, 1):
            d = np.array([math.cos(a), math.sin(a)])
            for t in np.linspace(.12, 1, 13):
                for s in (-1, 1): P.append((*(c + d * t * h), h * .85 * math.sin(t * 2.3) + .02)); D.append((*(np.array([-d[1], d[0]]) * s + d * .4), -.15)); R.append(tone)
    return leaf_cloud(name, rng, np.array(P), np.array(D), size, OVAL, np.clip(np.array(R) + rng.normal(0, .1, len(R)), 0, 1))


def carpet(name, g, sc, children, c, rng, ground_h, steep=.9):
    """Patches laid on the slope: each instancer face follows the ground. g in metres."""
    x, y = g[:, 0] / F, g[:, 1] / F; e = .7; z = ground_h(x, y); gx = (ground_h(x + e, y) - ground_h(x - e, y)) / (2 * e); gy = (ground_h(x, y + e) - ground_h(x, y - e)) / (2 * e)
    k = np.hypot(gx, gy) < steep; g, z, gx, gy, sc = g[k], z[k], gx[k], gy[k], sc[k]; r = rng.uniform(0, 6.28, len(g)); pick = rng.integers(0, len(children), len(g))
    for j, (me, mat) in enumerate(children):
        s = pick == j; q = sc[s] * .5; ca, sa = np.cos(r[s]) * q, np.sin(r[s]) * q; n = int(s.sum()); cor = []
        for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            dx, dy = a * ca - b * sa, a * sa + b * ca; cor.append(np.stack([g[s, 0] + dx, g[s, 1] + dy, z[s] * F + .008 + dx * gx[s] + dy * gy[s]], 1))
        em = bpy.data.meshes.new(f'{name} emitter {j+1}'); em.vertices.add(n * 4); em.loops.add(n * 4); em.polygons.add(n)
        em.vertices.foreach_set('co', np.stack(cor, 1).reshape(-1, 3).astype(np.float32).ravel()); em.loops.foreach_set('vertex_index', np.arange(n * 4, dtype=np.int32)); em.polygons.foreach_set('loop_start', np.arange(0, n * 4, 4, dtype=np.int32)); em.update(calc_edges=True)
        eo = link(f'{name} emitter {j+1}', em, None, c); ch = link(f'{name} patch {j+1}', me, mat, c); ch.parent = eo; eo.instance_type, eo.use_instance_faces_scale = 'FACES', True; eo.show_instancer_for_render = eo.show_instancer_for_viewport = False
    return len(g)
