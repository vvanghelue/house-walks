"""Building parts shared by the houses: plates, sheets, walls that follow a sloping ceiling, windows, stairs. Feet in, metres out."""
from common import *


def plate(name, rects, holes, z0, z1, mat, c, bev=0.0, seg=3):
    """Union of rectangles minus holes, extruded: one clean mesh."""
    import bmesh
    xs = sorted({v for r in rects + holes for v in r[:2]}); ys = sorted({v for r in rects + holes for v in r[2:4]})
    ins = lambda x, y, L: any(a < x < b and d < y < e for a, b, d, e in L)
    n, m = len(xs) - 1, len(ys) - 1; V, idx, fs = [], {}, []
    on = [[ins((xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2, rects) and not ins((xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2, holes) for j in range(m)] for i in range(n)]
    def v(i, j, k):
        if (i, j, k) not in idx: idx[i, j, k] = len(V); V.append((xs[i] * F, ys[j] * F, (z1 if k else z0) * F))
        return idx[i, j, k]
    O = lambda i, j: 0 <= i < n and 0 <= j < m and on[i][j]
    for i in range(n):
        for j in range(m):
            if not on[i][j]: continue
            fs.append((v(i, j, 1), v(i + 1, j, 1), v(i + 1, j + 1, 1), v(i, j + 1, 1)))
            if z1 - z0 > 1e-6:
                fs.append((v(i, j, 0), v(i, j + 1, 0), v(i + 1, j + 1, 0), v(i + 1, j, 0)))
                if not O(i, j - 1): fs.append((v(i, j, 0), v(i + 1, j, 0), v(i + 1, j, 1), v(i, j, 1)))
                if not O(i + 1, j): fs.append((v(i + 1, j, 0), v(i + 1, j + 1, 0), v(i + 1, j + 1, 1), v(i + 1, j, 1)))
                if not O(i, j + 1): fs.append((v(i + 1, j + 1, 0), v(i, j + 1, 0), v(i, j + 1, 1), v(i + 1, j + 1, 1)))
                if not O(i - 1, j): fs.append((v(i, j + 1, 0), v(i, j, 0), v(i, j, 1), v(i, j + 1, 1)))
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], fs)
    bm = bmesh.new(); bm.from_mesh(me)
    if z1 - z0 > 1e-6: bmesh.ops.dissolve_limit(bm, angle_limit=.01, verts=bm.verts, edges=bm.edges)
    bm.to_mesh(me); bm.free(); ob = link(name, me, mat, c)
    return bevel(ob, bev * F, seg) if bev else ob


def round_edges(ob, w, seg=4):
    bevel(ob, w * F, seg); smooth(ob.data); return ob


def sheet(name, polys, mat, c, facing=None):
    """Free polygons (lists of points in feet). facing: +1 / -1 turns every polygon up / down."""
    V, fs = [], []
    for p in polys:
        nz = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1]))
        if facing and nz * facing < 0: p = p[::-1]
        fs.append(tuple(range(len(V), len(V) + len(p)))); V += [tuple(q * F for q in t) for t in p]
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], fs); return link(name, me, mat, c)


def solid(name, polys, mat, c):
    """Many prisms in one mesh. polys: (axis, a0, a1, [(p, q), ...]): outline in the plane across the axis, 'x' (y, z), 'y' (x, z), 'z' (x, y)."""
    import bmesh
    V, fs = [], []
    for ax, a0, a1, P in polys:
        n, o = len(P), len(V); at = {'x': lambda p, a: (a, *p), 'y': lambda p, a: (p[0], a, p[1]), 'z': lambda p, a: (*p, a)}[ax]
        V += [tuple(q * F for q in at(p, a)) for a in (a0, a1) for p in P]
        fs += [tuple(o + i for i in reversed(range(n))), tuple(o + n + i for i in range(n))] + [(o + k, o + (k + 1) % n, o + n + (k + 1) % n, o + n + k) for k in range(n)]
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], fs)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); return link(name, me, mat, c)


def wall(ax, c0, c1, a0, a1, z0, top, ops=()):
    """Wall between c0 and c1 (thickness), from a0 to a1 along the other axis, up to top: a height or (function, knots). ax 'x': plane x = c.
    ops: openings (from, to, sill, head). Returns prisms for solid()."""
    f, knots = (top if isinstance(top, tuple) else ((lambda a: top), ())); out = []
    cut = sorted({a0, a1, *[v for o in ops for v in o[:2]]})
    for p, q in zip(cut, cut[1:]):
        o = next((o for o in ops if o[0] < (p + q) / 2 < o[1]), None); k = [p, *[t for t in knots if p < t < q], q]
        up = [(a, f(a)) for a in reversed(k)]
        if not o: out.append((ax, c0, c1, [(p, z0), (q, z0), *up])); continue
        if o[2] > z0 + .01: out.append((ax, c0, c1, [(p, z0), (q, z0), (q, o[2]), (p, o[2])]))
        if min(z for _, z in up) > o[3] + .01: out.append((ax, c0, c1, [(p, o[3]), (q, o[3]), *up]))
    return out


FRAMES, PANES = [], []


def glz(ax, c, a0, a1, z0, z1, V=(), H=(), t=.17, w=.11, glass=True, h=.11):
    """Window in the plane x = c (ax 'x') or y = c. V: mullions, H: rails (height, or (height, half width))."""
    B = (lambda p, q, u, v, d=t: (c - d, c + d, p, q, u, v)) if ax == 'x' else (lambda p, q, u, v, d=t: (p, q, c - d, c + d, u, v))
    for a in (a0 + w, *V, a1 - w): FRAMES.append(B(a - w, a + w, z0, z1))
    for z in (z0 + h, z1 - h): FRAMES.append(B(a0, a1, z - h, z + h, t * .97))
    for z in H: z, b = z if isinstance(z, tuple) else (z, h); FRAMES.append(B(a0, a1, z - b, z + b, t * .94))
    if glass:
        e = [a0, *V, a1]
        for p, q in zip(e, e[1:]): PANES.append([(c, p, z0), (c, q, z0), (c, q, z1), (c, p, z1)] if ax == 'x' else [(p, c, z0), (q, c, z0), (q, c, z1), (p, c, z1)])


def window_meshes(name, mat, glass, c, bev=.004):
    boxes(name, FRAMES, mat, c, bev); V = [tuple(q * F for q in p) for P in PANES for p in P]
    me = bpy.data.meshes.new('Glass'); me.from_pydata(V, [], [tuple(range(4 * k, 4 * k + 4)) for k in range(len(PANES))]); link('Glass', me, glass, c); FRAMES.clear(); PANES.clear()


def stair(name, ax, a0, a1, b0, b1, z0, z1, n, mat, c, t=.25, solid=False):
    """n risers from (a0, z0) to (a1, z1); treads between b0 and b1. solid: 'thick' or True (filled down to z0)."""
    it = []
    for k in range(n - (0 if solid else 1)):
        p, q = a0 + (a1 - a0) * k / n, a0 + (a1 - a0) * (k + 1) / n; z = z0 + (z1 - z0) * (k + 1) / n; lo, hi = min(p, q), max(p, q)
        bot = (min(z0, z1) - .3 if solid is True else z - t - .5) if solid else z - t
        it.append((lo - .06, hi + .06, b0, b1, bot, z) if ax == 'x' else (b0, b1, lo - .06, hi + .06, bot, z))
    return boxes(name, it, mat, c, .006)
