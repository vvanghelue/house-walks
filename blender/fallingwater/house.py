"""Fallingwater (Frank Lloyd Wright, 1935-39). Feet: x along Bear Run (upstream = +x), y towards the hillside, z = 0 on the living room floor.
Outlines and levels were read from measured drawings of the house; furniture and joinery are simplified by eye."""
from common import *
import random

T1, B1 = 3.5, -1.7                       # first floor parapet: top, bottom
C1, F2 = 7.6, 9.2                        # ceiling of the living room, second floor
T2, B2 = 12.1, 7.8                       # second floor parapet
C2, R0, R1, F3 = 15.6, 16.2, 16.9, 17.3  # second floor ceiling, eaves, third floor
T3, C3, Q0, Q1 = 20.6, 24.3, 24.9, 25.6  # third floor parapet, ceiling, top roof
EN = -1.4                                # entry, loggia and drive
TOWER, WTOP = 32.8, 28.5                 # chimney, west tower
WT = 11.8                                # west terrace floor

# stone walls: x0, x1, y0, y1, z0, z1
STONE = [
    # chimney mass, through all floors
    (12.55, 16.8, 27.1, 31.0, -10.5, TOWER), (12.55, 13.7, 31.0, 35.6, -4, TOWER), (13.7, 16.8, 31.0, 35.6, 4.2, F2 + .1), (13.7, 16.8, 31, 35.6, F2 + 3.6, TOWER),
    (12.55, 16.8, 35.6, 38.3, -4, TOWER), (14.25, 16.8, 38.3, 42.8, C1, TOWER), (14.4, 16.5, 42, 44.2, 0, C1),
    # west tower
    (1.0, 2.8, 48.4, 49.4, -6, WTOP), (1.0, 2.8, 52.0, 53.5, -6, WTOP), (1.0, 2.8, 49.4, 52.0, -6, F3 - .45), (1.0, 2.8, 49.4, 52.0, 24, WTOP), (1.0, 2.8, 45.7, 47.3, -6, WTOP), (1.0, 2.8, 47.3, 48.4, -6, F2), (1.0, 2.8, 47.3, 48.4, 15.6, F3), (1.0, 2.8, 47.3, 48.4, 24, WTOP),
    (1.0, 2.8, 39.2, 43.3, -7.5, WTOP), (1.0, 2.8, 43.3, 45.7, -6, F2), (1.0, 2.8, 43.3, 45.7, 24, WTOP), (1.0, 4.8, 37.6, 39.2, -7.5, WTOP),
    (1.0, 5.4, 53.5, 55.4, F2 - .4, WTOP), (5.4, 7.4, 53.5, 55.4, 15.8, WTOP), (7.4, 16.4, 53.5, 55.4, -3, WTOP), (14.7, 16.4, 52.2, 53.5, 0, WTOP), (14.7, 16.4, 45.8, 50, 0, WTOP), (14.7, 16.4, 50, 52.2, 15.8, WTOP),
    (14.7, 16.4, 50, 52.2, 0, F2),
    # kitchen passage and servants' sitting room
    (-9, 8.3, 59.2, 60.8, -3, 11.4), (-10, -8.4, 50.2, 53.4, -4, 10.2), (-10, 1.0, 45.9, 47.7, -4, 4.6),
    # back wall of the living room
    (16.4, 27.2, 49.2, 50.5, -3, C1), (26, 27.2, 47.2, 49.2, -3, C1), (26, 46.6, 45.2, 47.2, -10.5, C1), (46.6, 47.7, 45.2, 47.2, -10.5, 1.2), (47.7, 51.7, 45.2, 47.2, -10.5, C1), (50.4, 51.7, 42.8, 45.2, -3, C1), (47, 51.7, 41.7, 42.8, -3, C1),
    (41, 44.9, 41.4, 42.4, EN, C1), (36.9, 38.4, 35.6, 41.8, 0, C1), (38.4, 40.6, 35.6, 37.1, 0, C1),
    # east wall of the living room
    (50.25, 51.7, 26.3, 37.8, -10.5, C1), (47, 50.25, 35.6, 37.8, -3, C1), (48.3, 51.7, 22.8, 26.3, -3, C1),
    # south piers of the living room
    (12.5, 15.4, 14.2, 16.8, -10.5, C1), (37, 40, 14.3, 16.8, 0, C1), (12.6, 15.4, 16.8, 27.1, -10.5, -1.7),
    # loggia, long east wall, plunge pool
    (54.1, 60, 41.4, 42.9, EN - 3, 18.2), (51.2, 54.1, 41.4, 42.9, C1, 18.2), (60, 64.7, 40.7, 42.9, EN - 3, 18.2),
    (57.7, 78, 33, 34.6, -10.8, 18.2), (78, 81.1, 31.6, 34.6, -10.8, 18.2), (78, 79.5, 28, 31.6, F2 - .4, R0), (57.6, 67.3, 28.9, 30.5, -10.8, 2.2), (51.7, 57.6, 28.9, 30.5, -10.8, EN),
    # second floor
    (16.4, 19.4, 45.9, 47.4, F2, C2), (26, 34.2, 45.3, 46.8, F2, C2), (26, 27.4, 46.8, 50.6, F2, 13.7), (41.4, 47.2, 45.5, 47, F2, C2), (51.2, 52.7, 42.9, 45.2, F2, 18.2),
    (31.8, 38.7, 33.5, 35, F2, C2), (51.2, 52.7, 35.9, 38.2, C1, C2), (51.2, 52.7, 27.3, 34.9, C1, C2), (51.2, 52.7, 34.9, 35.9, C1, 11.5), (50.6, 52.7, 24.4, 27.3, C1, C2),
    # third floor
    (18.5, 22.3, 45, 46.4, F3, C3), (29.1, 33.9, 44.7, 46, F3, C3), (40.6, 47.5, 44.6, 46, F3 - .4, Q1),
    # bridge to the guest house
    (30.7, 39.3, 71.4, 74.4, -2, 19.5),
    # retaining walls and road bridge
    (79.5, 94.9, 24.9, 26.7, -11.5, 1.5), (93, 94.9, 21.1, 24.9, -11.5, 1.5), (94.9, 99.2, 21.1, 22.9, -11.5, 1.5), (81.1, 85, 29.6, 30.9, -11.5, 1.5), (83.7, 85, 26.7, 29.6, -11.5, 1.5),
    (113, 119.4, 21.1, 22.9, -11.5, 1.5), (117.6, 119.4, 22.9, 26.6, -11.5, 1.5), (92.3, 99.2, -9.4, -7.5, -11.5, 1.5), (92.3, 94, -12.8, -9.4, -11.5, 1.5), (113, 119, -9.4, -7.5, -11.5, 1.5), (117.3, 119, -26, -9.4, -9, 1.2),
    # stone feet of the concrete bolsters
    (25, 27.5, 17.6, 45, -11.6, -8.6), (37.2, 39.7, 17.6, 45, -11.6, -8.6), (49.3, 51.9, 17.6, 45.2, -11.6, -8.6), (52, 81, 20, 21.6, -11.6, -8.4),
]


def inside(x, y, z, near=None, m=.0):
    return any(a - m < x < b + m and c - m < y < d + m and e - m < z < f + m for a, b, c, d, e, f in (STONE if near is None else near))


def courses(rng, z0=-13.0, z1=34.0):
    """Global course table: every wall shares the same bed joints, as thin ledge stones run through the house."""
    out, z = [], z0
    while z < z1:
        thin = rng.random() < .52
        h = rng.uniform(.10, .19) if thin else rng.uniform(.22, .46)
        out.append((z, z + h, thin)); z += h
    return out


def stones(ground=None):
    """Coursed sandstone, one record per stone: wall, face (0 -x, 1 +x, 2 -y, 3 +y), a0, a1, z0, z1, projection of the 4 front corners, tone. Feet."""
    rng = random.Random(1936)
    CO = courses(rng); out = []; g = .012
    for k, (x0, x1, y0, y1, z0, z1) in enumerate(STONE):
        near = [q for j, q in enumerate(STONE) if j != k and all(q[2 * i] < STONE[k][2 * i + 1] + .3 and q[2 * i + 1] > STONE[k][2 * i] - .3 for i in range(3))]
        for fc in range(4):
            ax, side = fc // 2, 1 if fc % 2 else -1
            a0, a1 = (y0, y1) if ax == 0 else (x0, x1)
            face = STONE[k][fc]
            P = (lambda a, z, d: (face + side * d, a, z)) if ax == 0 else (lambda a, z, d: (a, face + side * d, z))
            for za, zb, thin in CO:
                lo, hi = max(za, z0), min(zb, z1)
                if hi - lo < .05: continue
                ledge = thin and rng.random() < .33
                a = a0
                while a < a1 - 1e-4:
                    ln = rng.uniform(1.4, 4.6) if thin else rng.uniform(.7, 2.8)
                    b = a1 if a + ln > a1 - .45 else a + ln
                    p = rng.uniform(.10, .21) if ledge and rng.random() < .8 else rng.uniform(.012, .085)
                    hid = [inside(*P(t, (lo + hi) / 2, .10), near) for t in (a + .06, (a + b) / 2, b - .06)]
                    if all(hid) or (ground and max(ground(*P(t, 0, .1)[:2]) for t in (a, b)) > hi + .3):
                        a = b; continue
                    ea = p * .55 if a == a0 else -g; eb = p * .55 if b == a1 else -g
                    out.append((k, fc, a - ea, b + eb, lo + g, hi - g, *(max(.004, p + rng.uniform(-.018, .018)) for _ in range(4)), rng.random()))
                    a = b
    return np.array(out)


def masonry(M, c, ground=None):
    S = stones(ground)
    V, T, R = [], [], []
    for k, fc, a, b, lo, hi, p0, p1, p2, p3, r in S:
        ax, side = int(fc) // 2, 1 if fc % 2 else -1
        face = STONE[int(k)][int(fc)]
        P = (lambda a, z, d: (face + side * d, a, z)) if ax == 0 else (lambda a, z, d: (a, face + side * d, z))
        q = [(a, lo), (b, lo), (b, hi), (a, hi)]; n = len(V)
        V += [P(u, z, -.05) for u, z in q] + [P(u, z, d) for (u, z), d in zip(q, (p0, p1, p2, p3))]
        f = [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        if (ax == 0) != (side > 0): f = [tuple(reversed(t)) for t in f]
        for t in f: T += [(n + t[0], n + t[1], n + t[2]), (n + t[0], n + t[2], n + t[3])]
        R += [r] * 10
    link('Masonry', mesh_np('Masonry', np.array(V) * F, np.array(T), np.array(R)), M['stone'], c)
    boxes('Stone cores', STONE, M['mortar'], c)
    # copings
    cap = [(a - .06, b + .06, d - .06, e + .06, g1 - .02, g1 + .13) for a, b, d, e, g0, g1 in STONE if not inside((a + b) / 2, (d + e) / 2, g1 + .2) and g1 not in (C1, C2, C3, F2, R0, B1, EN)]
    boxes('Stone copings', cap, M['stone'], c, .012)
    print(len(S), 'stones')


# ---------------------------------------------------------------- generic parts

def plate(name, rects, holes, z0, z1, mat, c, bev=0.0, seg=3):
    """Union of rectangles minus holes, extruded: one clean mesh."""
    xs = sorted({v for r in rects + holes for v in r[:2]}); ys = sorted({v for r in rects + holes for v in r[2:4]})
    ins = lambda x, y, L: any(a < x < b and d < y < e for a, b, d, e in L)
    n, m = len(xs) - 1, len(ys) - 1
    on = [[ins((xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2, rects) and not ins((xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2, holes) for j in range(m)] for i in range(n)]
    V, idx, fs = [], {}, []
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
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me)
    if z1 - z0 > 1e-6: bmesh.ops.dissolve_limit(bm, angle_limit=.01, verts=bm.verts, edges=bm.edges)
    bm.to_mesh(me); bm.free()
    ob = link(name, me, mat, c)
    return bevel(ob, bev * F, seg) if bev else ob


def band(name, pts, t, z0, z1, mat, c, bev=.2, seg=4):
    """Parapet: open polyline (outer face), thickness t to the left of the path, rounded edges."""
    n = len(pts); off = []
    for i in range(n):
        d = [np.array(pts[j + 1], float) - np.array(pts[j], float) for j in (i - 1, i) if 0 <= j < n - 1]
        N = [np.array([-v[1], v[0]]) / np.hypot(*v) for v in d]
        b = sum(N); b = b / np.dot(b, N[0]) if len(N) > 1 else N[0]
        off.append(tuple(np.array(pts[i]) + b * t))
    return round_edges(prism(name, list(pts) + off[::-1], 'z', z0, z1, mat, c, 0), bev, seg)


def round_edges(ob, w, seg=4):
    bevel(ob, w * F, seg); smooth(ob.data)
    return ob


FRAMES, PANES = [], []


def glz(ax, c, a0, a1, z0, z1, V=(), H=(), t=.09, w=.085, glass=True, hr=None):
    """Red steel window in the plane x = c (ax 'x') or y = c. V: mullions, H: rails, hr: (from, to) range of the rails."""
    B = (lambda p, q, u, v, d=t: (c - d, c + d, p, q, u, v)) if ax == 'x' else (lambda p, q, u, v, d=t: (p, q, c - d, c + d, u, v))
    for a in (a0 + w, *V, a1 - w): FRAMES.append(B(a - w, a + w, z0, z1))
    for z in (z0 + w, z1 - w): FRAMES.append(B(a0, a1, z - w, z + w))
    for z in H:
        for p, q in (hr or [(a0, a1)]): FRAMES.append(B(p, q, z - w * .75, z + w * .75, t * .85))
    if glass:
        e = [a0, *V, a1]
        for p, q in zip(e, e[1:]):
            PANES.append([(c, p, z0), (c, q, z0), (c, q, z1), (c, p, z1)] if ax == 'x' else [(p, c, z0), (q, c, z0), (q, c, z1), (p, c, z1)])


def door(ax, c, a0, w, ang, z0, z1, M, col, rails=(.35,)):
    """Glass door leaf hinged at a0, opened by ang degrees."""
    s = 1 if w > 0 else -1; w = abs(w)
    it = [(-.07, .07, 0, .24, z0, z1), (-.07, .07, w - .24, w, z0, z1), (-.07, .07, 0, w, z0, z0 + .3), (-.07, .07, 0, w, z1 - .24, z1)] + [(-.06, .06, 0, w, z0 + r * (z1 - z0) - .06, z0 + r * (z1 - z0) + .06) for r in rails]
    a = boxes(f'Door {len(col.objects)}', it, M['red'], col); b = quad(f'Door pane {len(col.objects)}', [(0, 0, z0), (0, w, z0), (0, w, z1), (0, 0, z1)], M['glass'], col)
    for o in (a, b):
        o.location = ((c * F, a0 * F, 0) if ax == 'x' else (a0 * F, c * F, 0))
        o.rotation_euler = (0, 0, math.radians((0 if s > 0 else 180) + ang + (0 if ax == 'x' else -90)))


def stair(name, ax, a0, a1, b0, b1, z0, z1, n, mat, c, t=.25, solid=False):
    """n risers from (a0, z0) to (a1, z1); treads between b0 and b1."""
    it = []
    for k in range(n - (0 if solid else 1)):
        p, q = a0 + (a1 - a0) * k / n, a0 + (a1 - a0) * (k + 1) / n
        z = z0 + (z1 - z0) * (k + 1) / n
        lo, hi = min(p, q), max(p, q)
        bot = (z0 - .3 if solid is True else z - t - .5) if solid else z - t
        it.append((lo - .06, hi + .06, b0, b1, bot, z) if ax == 'x' else (b0, b1, lo - .06, hi + .06, bot, z))
    return boxes(name, it, mat, c, .006)


# ---------------------------------------------------------------- the house

HATCH = (39.0, 50.6, 8.15, 14.35)


def structure(M):
    c = coll('Structure')
    con = M['concrete']
    # --- first floor
    r1 = [(.3, 62.5, .3, 15.7), (11.2, 62.5, 15, 29.2), (12.6, 51.6, 29, 47), (16.2, 27, 45, 50.4), (1.1, 16.3, 37.7, 55.5)]
    plate('Slab 1', r1, [HATCH, (36.9, 51.6, 37.8, 47)], B1 + .02, -.06, con, c)
    plate('Entry slab', [(38.4, 57.6, 36.9, 45.2), (51.7, 57.6, 30.5, 36.9)], [], EN - 1.2, EN - .06, con, c)
    band('Parapet 1', [(10.9, 16.05), (0, 16.05), (0, 0), (62.85, 0), (62.85, 29.0)], .65, B1, T1, con, c)
    band('Alcove parapet', [(12.7, 29.3), (10.9, 29.3), (10.9, 15.5)], .3, B1, 2.6, con, c, .1)
    n = 22                                                                                       # curved planter wall around the stair hatch
    arc = [(50.7 + 3.45 * math.cos(a), 11.25 + 3.45 * math.sin(a)) for a in np.linspace(-math.pi / 2, math.pi / 2, n)]
    band('Hatch parapet', [(38.75, 7.8), *arc, (40, 14.7)], .5, -.05, 2.3, con, c, .1, 3)
    boxes('Hatch planter', [(47.7, 50.5, 8.3, 14.2, -.5, .9)], con, c, .01)
    # bolsters: concrete brackets that carry the cantilever
    for k, (a, b, a2, b2) in enumerate(((24.9, 27.4, 25.4, 27.0), (37.2, 39.7, 37.7, 39.3), (49.4, 51.9, 49.9, 51.4))):
        v = [(a, 14.8, B1), (b, 14.8, B1), (b2, 17.7, -8.6), (a2, 17.7, -8.6), (a, 46, B1), (b, 46, B1), (b2, 46, -8.6), (a2, 46, -8.6)]
        me = bpy.data.meshes.new('Bolster'); me.from_pydata([tuple(q * F for q in p) for p in v], [], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
        round_edges(link(f'Bolster {k+1}', me, con, c), .12)
    # --- second floor
    r2 = [(14.5, 39.2, -5.9, 24), (14.5, 78.7, 22.3, 33.4), (12.6, 57.8, 33, 45.3), (16.3, 51.9, 45, 50.6), (2.7, 16.5, 38, 53.6), (17.4, 27.4, 47.2, 54.8), (33.4, 41.3, 50, 71.5), (57, 61.5, 33, 41.5), (6.9, 14.5, 36.6, 40)]
    h2 = [(37.6, 47, 42.4, 45.2), (52.8, 55, 25.6, 36), (12.7, 14.4, 30, 38)]
    REC = (18.5, 36, 17.2, 34.5)                                                                 # raised light coffer of the living room
    plate('Slab 2 lower', r2, h2 + [REC], C1, C1 + .8, con, c)
    plate('Slab 2 upper', r2, h2, C1 + .8, F2 - .06, con, c)
    band('Parapet 2 master', [(14.2, 23.4), (14.2, -6.2), (39.5, -6.2), (39.5, 22.0)], .65, B2 - .15, T2, con, c)
    band('Parapet 2 guest', [(39.3, 22.0), (79.05, 22.0), (79.05, 28.2)], .65, B2 - .15, T2, con, c)
    plate('Master west sill', [(14.2, 14.7, 23.0, 27.2)], [], B2 - .1, 11.4, con, c)
    # trellis and west canopy
    hol = [(40.0, 51.25, a, a + 2.6) for a in (-4.1, -.85, 2.35, 5.55, 8.75, 11.95, 15.15, 18.35)]
    round_edges(plate('Trellis', [(38.9, 51.95, -6.65, 22.4)], hol, B2 - .15, 8.5, con, c), .13, 3)
    round_edges(plate('West canopy', [(10.8, 14.6, -1.9, 29.5)], [], B2 - .1, 8.5, con, c), .28, 4)
    # --- eaves of the second floor and third floor terrace
    re = [(5.6, 85.2, 20.1, 33.1), (51, 61.7, 33, 41.5), (16.5, 52.3, 33, 51.2), (33.3, 41.4, 51, 71.6), (12, 17, 27, 43)]
    round_edges(plate('Roof 2', re, [(23, 34, 46.9, 49.5)], R0, R1, con, c), .3, 5)
    ri = [(16.8, 51.2, 24, 50.6), (2.7, 14.8, 38, 53.6), (16.3, 27.4, 45, 54.8)]
    plate('Slab 3', ri, [(23, 34, 46.9, 49.5)], C2, F3 - .06, con, c)
    plate('Bridge ceiling', [(33.5, 41.2, 50, 71.5), (52, 77.9, 24, 33.2), (52, 61, 33, 41.5)], [], C2, R0 + .1, con, c)
    band('Parapet 3', [(16.7, 27.8), (51.2, 27.8), (51.2, 45.2), (47.4, 45.2)], .65, R1 - .2, T3, con, c)
    round_edges(plate('Roof 2 skylight trellis', [(61.6, 67.3, 34.4, 41.4)], [(62.6, 66.5, 34.5, 40.6)], R0, R1, con, c), .2, 3)
    boxes('Roof planter', [(34, 39.3, 33.1, 40.4, F3 - .1, F3 + 1.5)], con, c, .03)
    # --- top roof
    rt = [(16.6, 45.3, 40.2, 46), (16.6, 41.6, 45, 50.6), (16.6, 27.2, 50, 54), (3.3, 14, 33.2, 54), (12.6, 16.8, 38, 54)]
    round_edges(plate('Roof 3', rt, [], Q0, Q1, con, c), .28, 5)
    plate('Ceiling 3', [(16.7, 43.6, 40.7, 50.2), (2.6, 16.6, 39, 53.6), (16.6, 27, 45, 53.6), (6.8, 12.8, 36.6, 39.1)], [], C3, Q0 + .1, M['plaster'], c)
    boxes('Roof vents', [(18, 43.5, 43, 47, Q1, Q1 + 1.0)], con, c, .03)
    # --- west terrace and its tail beams, study balcony
    plate('West terrace slab', [(-27.3, 1.1, 41.7, 58.7)], [], 10.25, WT - .06, con, c)
    band('West parapet', [(-8.4, 58.95), (-27.6, 58.95), (-27.6, 41.4), (1.05, 41.4)], .65, 10.2, 15.5, con, c)
    for x in (-19.3, -15.1, -11.2): round_edges(box(f'Tail beam {x}', x - .4, x + .4, 58, 70, 10.6, 12.6, con, c, 0), .15, 3)
    plate('Study balcony', [(-3.8, 1.1, 42.2, 46.4)], [], 17.2, 18.0, con, c)
    band('Balcony parapet', [(1.05, 46.7), (-4.1, 46.7), (-4.1, 41.9), (1.05, 41.9)], .55, 17.0, 20.6, con, c)
    # concrete walls
    W = [(17.4, 27.4, 54.2, 55, F2 - .3, C2 + .3), (26.6, 27.4, 50.4, 54.6, F2 - .3, C2 + .3), (27.4, 36.9, 50.2, 50.8, F2 - .4, C2 + .2), (33.3, 33.95, 50.6, 71.5, 6.6, R0 + .1), (40.75, 41.4, 50.2, 64.8, 6.6, R0 + .1),
         (17, 27, 53, 53.8, F3, Q0 + .1), (26.3, 27, 49.9, 53.5, F3, Q0 + .1), (21.4, 41.3, 49.3, 50.1, F3 - .4, Q0 + .1), (40.6, 41.3, 46, 49.6, F3 - .4, Q0 + .1)]
    boxes('Concrete walls', W, con, c, .05)
    P = [(16.8, 20, 41.5, 42, F2, C2), (22.4, 40.3, 41.5, 42, F2, C2), (31.2, 31.8, 26, 41.5, F2, C2), (38.7, 39.25, 22.6, 41.5, F2, C2), (42.4, 52.7, 37.8, 38.2, F2, C2), (39.2, 40, 37.8, 38.2, F2, C2), (14.6, 15.4, 44.2, 47, 0, C1), (16.5, 17, 38.3, 42, 0, C1)]
    boxes('Partitions', P, M['plaster'], c)
    boxes('Servants room', [(-10, 1, 50, 50.2, -2, -1.9)], con, c)
    # --- drive trellis: beams from the house to the cliff, two of them bend around trees
    be = [(45.9, 50.8, 63.5), (49.0, 50.8, 63.5), (52.1, 42.9, 62.6), (55.4, 43.7, 63.6), (58.4, 45.4, 63), (61.6, 43.7, 61.6), (64.8, 42.6, 61), (68.0, 35.3, 59.2), (71.1, 38.6, 58.2), (74.2, 35.3, 58.7), (77.3, 35.3, 57.4)]
    for k, (x, a, b) in enumerate(be): round_edges(box(f'Drive beam {k+1}', x, x + .72, a, b, 7.0, 8.0, con, c, 0), .12, 3)
    boxes('Drive edge beams', [(52, 65.4, 42.9, 43.7, 7.0, 8.0), (64.7, 78.1, 34.5, 35.3, 7.0, 8.0)], con, c, .04)
    for k, (x, y) in enumerate(((58.3, 44.0), (71.5, 37.2))):
        ar = [(x + 1.75 * math.cos(a), y + 1.75 * math.sin(a)) for a in np.linspace(-.5 * math.pi, .5 * math.pi, 14)]
        band(f'Tree ring {k+1}', ar, .6, 7.0, 8.0, con, c, .1, 3)
    # --- road bridge
    plate('Bridge deck', [(98.6, 113.4, -13, 23.2)], [], -3.4, EN + .45, con, c)
    for x in (98.2, 113.1): round_edges(box(f'Bridge parapet {x:.0f}', x, x + .72, -8.3, 22.1, -3.6, 1.75, con, c, 0), .3, 5)
    boxes('Bridge lanterns', [(a, a + 1.3, b, b + 1.3, EN + .4, EN + 1.1) for a in (101.8, 108.9) for b in (-4.6, 17.2)], M['stone'], c, .02)
    # guest house link: curved wall and stepped canopy
    n = 26
    ang = np.linspace(-math.radians(38), math.radians(66), n)
    out = [(41 + 8.6 * math.cos(a), 72 + 8.6 * math.sin(a)) for a in ang]; inn = [(41 + 7.1 * math.cos(a), 72 + 7.1 * math.sin(a)) for a in ang]
    prism('Curved stone wall', out + inn[::-1], 'z', 2, 15.0, M['stone_flat'], c, .01)
    for k in range(5):
        a = np.linspace(math.radians(-90 + 34 * k), math.radians(-90 + 34 * k + 35), 9)
        o2 = [(41 + 8.9 * math.cos(q), 72 + 8.9 * math.sin(q)) for q in a]; i2 = [(41 + 1.2 * math.cos(q), 72 + 1.2 * math.sin(q)) for q in a]
        round_edges(prism(f'Canopy step {k+1}', o2 + i2[::-1], 'z', 15.2 + 1.0 * k, 16.4 + 1.0 * k, con, c, 0), .1, 3)


def floors(M):
    """Waxed flagstone, inside and outside, one plane per level."""
    c = coll('Floors')
    fl = M['flag']
    plate('Floor 1', [(.6, 62.2, .6, 15.45), (11.2, 62.2, 15, 28.9), (12.6, 50.3, 28, 45.2), (16.4, 26, 45, 49.2)], [HATCH, (36.9, 51.7, 37.8, 47.2), (40.6, 47, 35.6, 37.8), (12.5, 15.4, 14.2, 16.8)], 0, 0, fl, c)
    plate('Kitchen floor', [(2.7, 14.7, 37.7, 53.6)], [], 0, 0, M['cork'], c)
    plate('Entry floor', [(38.4, 50.4, 37.8, 42.8), (44.9, 50.4, 41, 45.2), (50.4, 57.6, 30.5, 43), (57.6, 68, 34.6, 42)], [], EN, EN, fl, c)
    plate('Floor 2', [(14.8, 38.9, -5.6, 24), (14.4, 78.4, 22.6, 33), (16.8, 57.8, 33, 45.3), (16.4, 51.7, 45, 50.3), (2.8, 16.4, 39, 53.5), (6.9, 14.4, 36.6, 41), (33.9, 40.8, 50, 71.4), (57, 61.4, 33, 41.4), (17, 26.6, 48, 54.3)],
          [(37.6, 47, 42.4, 45.2), (52.8, 55, 25.6, 36)], F2, F2, fl, c)
    plate('Floor 3', [(16.8, 50.6, 28.4, 45), (16.4, 40.7, 44, 49.4), (2.8, 15, 39, 53.5), (14.9, 16.6, 42.7, 45.9), (6.8, 14.3, 36.6, 43), (17, 26.4, 45, 53.1)], [(24.3, 34, 46.9, 49.5)], F3, F3, fl, c)
    plate('West terrace floor', [(-27, 1.0, 42, 58.4)], [], WT, WT, fl, c)
    plate('Bridge floor', [(98.9, 113.1, -12.8, 23)], [(102.1, 110.2, -4.6, 18.5)], EN + .47, EN + .47, fl, c)
    plate('Bridge roadway', [(102.1, 110.2, -4.6, 18.5)], [], EN + .46, EN + .46, M['gravel'], c)
    plate('Roof 2 gravel', [(7.2, 83.9, 21.6, 27.7), (51.3, 83.9, 27, 31.6), (52, 61, 31, 41)], [], R1 + .04, R1 + .04, M['gravel'], c)
    # stairs
    s = coll('Stairs')
    stair('Entry steps', 'y', 37.8, 35.6, 40.65, 46.95, EN, 0, 3, M['flag'], s, solid=True)
    stair('Main stair', 'x', 37.6, 47, 42.45, 45.15, 0, F2, 14, M['flag'], s, .35, 'thick')
    stair('Upper stair', 'x', 34.3, 23.6, 46.95, 49.4, F2, F3, 13, M['flag'], s, .35, 'thick')
    stair('Terrace stair', 'y', 24.2, 36, 52.9, 54.9, 0, F2, 14, M['concrete'], s, .3)
    stair('Loggia steps', 'y', 30.5, 28.9, 51.8, 57.5, EN, 0, 3, M['flag'], s, solid=True)
    stair('West terrace steps', 'x', 1.0, -2.3, 48.4, 52.8, WT + 5.0, WT, 7, M['flag'], s, solid=False)
    stair('Pool steps', 'x', 58.6, 71, 30.6, 32.9, EN, -8.4, 11, M['flag'], s, .3, True)
    # suspended stair to the stream: treads on steel rods
    n = 13
    it, rods = [], []
    for k in range(n):
        x = 38.95 + 13.2 * k / n; z = -.75 - 8.9 * k / n
        it.append((x, x + 1.05, 8.5, 14.0, z - .22, z))
        for y in (8.42, 14.08):
            rods.append((x + .45, x + .57, y - .06, y + .06, z - .3, -.5 if k > 1 else z + .6))
    it.append((51.2, 55.9, 8.2, 14.3, -9.95, -9.65))
    boxes('Hanging treads', it, M['concrete'], s, .01); boxes('Hanging rods', rods + [(55.2, 55.4, y, y + .2, -12, -1.6) for y in (8.6, 13.7)], M['red'], s)


def glazing(M):
    c = coll('Glazing')
    H = lambda a, b: (a + (b - a) * .36, a + (b - a) * .70)
    # living room, south
    v = [16.55, 19, 21.5, 24, 26.4, 28.9, 31.3, 33.8, 36.25]
    glz('y', .38, 14.1, 38.85, T1 - .02, B2, v, H(T1, B2), hr=[(14.1, 16.55), (36.25, 38.85)])
    glz('x', 14.12, .5, 4.4, 0, B2, [1.8], (4.4,), hr=[(.5, 1.8)]); door('x', 14.12, 9.7, -2.7, 78, .05, B2, M, c); door('x', 14.12, 4.4, 2.6, -80, .05, B2, M, c)
    glz('x', 14.12, 9.7, 14.25, 0, B2, [12.4], (2.8, 5.4), hr=[(12.4, 14.25)])
    glz('x', 11.05, 15.7, 29.1, 2.6, B2, [18.4, 21.1, 23.8, 26.5], (4.3, 6.1)); glz('y', 15.75, 11.0, 12.5, 2.6, B2, [], (4.3, 6.1)); glz('y', 29.1, 11.0, 12.6, 2.6, B2)
    glz('x', 38.75, .5, 7.8, 0, B2, [1.9, 6.4], (2.8, 5.4), hr=[(.5, 1.9), (6.4, 7.8)])
    glz('x', 38.75, 11.15, 14.3, 0, B2, [], (3.0,)); FRAMES.append((38.66, 38.84, 8.0, 11.15, B2 - .17, B2)); door('x', 38.75, 8.1, 2.9, 84, .05, B2 - .17, M, c)
    glz('y', 15.1, 40, 50.5, 2.5, B2, [42.6, 45.2, 47.8], H(2.5, B2)); boxes('Desk sill', [(40, 50.5, 14.9, 15.3, 0, 2.5)], M['concrete'], c, .01)
    glz('x', 50.45, 15.1, 16.6, 0, B2, [], (2.8, 5.4)); door('x', 50.45, 16.6, 3.0, -82, .05, B2, M, c); glz('x', 50.45, 19.7, 22.8, 0, B2, [], (2.8,))
    PANES.extend([[(40, a, 8.45), (51.25, a, 8.45), (51.25, b, 8.45), (40, b, 8.45)] for a, b in ((15.1, 17.8), (18.3, 21))])                 # glass over the reading corner
    # stair hatch
    for y in (8.2, 14.3): glz('y', y, 39, 47.6, 0, B2 - .1, [41.9, 44.75], (2.5, 5.0))
    glz('x', 47.6, 8.2, 14.3, 0.9, B2 - .1, [11.2], (2.8, 5.0))
    # kitchen, entry, stairs
    glz('y', 37.0, 4.7, 12.6, 0, F2, [6.8], (1.8, 3.6, 5.4, 7.2)); glz('y', 46.2, 46.6, 47.7, 1.2, C1, [], (2.8, 4.4, 6.0))
    door('x', 51.0, 38.0, 3.2, -72, EN, C1 - .6, M, c, (.18, .36, .54, .72)); FRAMES.append((50.8, 51.2, 37.8, 41.7, C1 - .6, C1 - .4)); glz('x', 51.0, 37.8, 41.7, C1 - .5, C1)
    glz('x', -9.2, 47.7, 50.2, 4.7, 10.2); glz('y', 46.6, -10, 1, 4.7, 10.2, [-8.7, -2.6])
    # second floor
    glz('y', 23.55, 14.4, 16.6, F2, R0, [], (11.2, 13.4)); glz('y', 23.55, 16.6, 19.05, F2, R0, [], (11.2, 13.4)); glz('y', 23.55, 24.05, 31.4, F2, R0, [26.5, 28.9], (11.2, 13.4), hr=[(28.9, 31.4)]); FRAMES.append((19.05, 24.05, 23.46, 23.64, R0 - .17, R0))
    glz('x', 31.35, 22.4, 23.6, T2 - .1, R0)
    glz('y', 22.35, 31.3, 50.7, T2 - .1, R0, [33.8, 38.6, 48.2], H(T2, R0)); glz('x', 14.45, 23.5, 27.2, 11.4, R0, [], (13, 14.6)); glz('x', 51.95, 22.3, 24.5, F2, R0, [], (11.2, 13.4))
    door('y', 23.55, 19.15, 2.38, 78, F2 + .05, R0 - .17, M, c); door('y', 23.55, 23.95, -2.38, -78, F2 + .05, R0 - .17, M, c)
    # landing windows
    glz('y', 50.55, 41.4, 51.8, 9.9, R0, [44, 46.6, 49.2], (11.5, 13.1, 14.7)); glz('x', 51.75, 45.2, 50.6, 9.9, R0, [47.9], (11.5, 13.1, 14.7)); boxes('Landing sill', [(41.3, 52.1, 50.3, 50.9, 7.6, 9.9), (51.5, 52.1, 45.2, 50.9, 7.6, 9.9)], M['concrete'], c, .03)
    glz('x', 41.0, 64.8, 69.2, F2, R0, [67], (11.5, 13.8))
    # tower: the three-storey corner window
    zs = [F2 + .1 + 1.31 * k for k in range(1, 12)]
    glz('y', 36.5, 6.75, 12.6, 3.0, Q0, [8.6], [3.0 + 1.31 * k for k in range(1, 17)]); glz('x', 6.8, 36.5, 38.3, 3.0, Q0, [], [3.0 + 1.31 * k for k in range(1, 17)]); glz('y', 38.35, 4.8, 6.85, 3.0, Q0, [], [3.0 + 2.62 * k for k in range(1, 9)])
    glz('x', 1.9, 47.3, 48.4, F2, 15.6); glz('x', 1.9, 43.3, 45.7, F2, 15.6, [], (11.4, 13.6)); glz('x', 1.9, 47.3, 48.4, F3, 24); glz('x', 1.9, 43.3, 45.7, F3 + .7, 24, [], (20, 22))
    # third floor
    glz('y', 40.75, 16.8, 19.2, F3, Q0); glz('y', 40.75, 24.2, 34, F3, Q0, [26.6, 29.0, 31.5]); FRAMES.append((19.2, 24.2, 40.66, 40.84, Q0 - .17, Q0)); door('y', 40.75, 19.3, 2.38, 78, F3 + .05, Q0 - .17, M, c); door('y', 40.75, 24.1, -2.38, -78, F3 + .05, Q0 - .17, M, c); door('x', 1.0, 51.95, -2.5, -96, F3 - .4, 24, M, c)
    glz('y', 40.75, 34, 43.6, F3 + 1.6, Q0, [36.4], H(F3 + 1.6, Q0)); glz('x', 43.6, 40.7, 44.6, F3, Q0, [], (19.8, 22.3)); boxes('Gallery sill', [(34, 43.7, 40.55, 40.95, F3 - .1, F3 + 1.6)], M['concrete'], c, .01)
    boxes('Red steel', FRAMES, M['red'], c, .004)
    V = [tuple(q * F for q in p) for P in PANES for p in P]
    me = bpy.data.meshes.new('Glass'); me.from_pydata(V, [], [tuple(range(4 * k, 4 * k + 4)) for k in range(len(PANES))]); link('Glass', me, M['glass'], c)


def furniture(M):
    c = coll('Furniture')
    wal, B = M['walnut'], lambda n, *a, m='walnut', b=.012: box(n, *a, M[m], c, b)
    def cushions(n, ax, a0, a1, b0, b1, z, k, m='linen', h=.42):
        w = (a1 - a0) / k
        for i in range(k):
            p, q = a0 + w * i + .03, a0 + w * (i + 1) - .03
            round_edges(B(f'{n} {i+1}', *((p, q, b0, b1) if ax == 'x' else (b0, b1, p, q)), z, z + h, m=m, b=0), .11, 3)
    # built-in seats
    B('South seat', 16.2, 36.7, .7, 3.6, .75, 1.0); boxes('South seat feet', [(16.4 + 2.5 * k, 16.55 + 2.5 * k, .8, 3.2, 0, .75) for k in range(9)], wal, c); cushions('South cushion', 'x', 16.3, 36.6, 1.1, 3.7, 1.0, 7); cushions('South back', 'x', 16.3, 36.6, .72, 1.12, 1.35, 7, h=1.35)
    B('West seat', 12.8, 15.9, 17, 28.1, .75, 1.0); cushions('West cushion', 'y', 17.1, 28, 13.3, 16, 1.0, 4); cushions('West back', 'y', 17.1, 28, 12.85, 13.25, 1.35, 4, h=1.25)
    B('East seat', 46.3, 50.1, 25.8, 35.4, .75, 1.0) if False else B('East seat', 47.0, 50.1, 26.5, 35.4, .75, 1.0); cushions('East cushion', 'y', 26.6, 35.3, 46.9, 49.7, 1.0, 3); cushions('East back', 'y', 26.6, 35.3, 49.75, 50.15, 1.35, 3, h=1.25)
    for i, (x, y, m) in enumerate(((21.0, 6.6, 'red_wool'), (24.2, 7.4, 'gold_wool'), (30.6, 6.4, 'red_wool'), (19.6, 21.5, 'gold_wool'), (20.4, 24.6, 'red_wool'), (43.4, 29.6, 'gold_wool'))):
        round_edges(B(f'Hassock {i+1}', x - 1, x + 1, y - 1, y + 1, .28, 1.3, m=m, b=0), .16, 3); B(f'Hassock base {i+1}', x - .85, x + .85, y - .85, y + .85, 0, .28)
    for i, (x, y) in enumerate(((27.4, 6.9), (18.6, 18.6), (43.6, 32.8))):
        B(f'Low table {i+1}', x - 1.3, x + 1.3, y - 1.0, y + 1.0, 1.15, 1.32); B(f'Low table foot {i+1}', x - .9, x + .9, y - .6, y + .6, 0, 1.15)
    # hearth: the natural boulder comes through the floor, the red kettle swings over the fire
    B('Hearth back', 13.65, 13.75, 31.0, 35.6, 0, 4.2, m='soot', b=0); boxes('Hearth sides', [(13.7, 16.7, 31.0, 31.08, 0, 4.2), (13.7, 16.7, 35.52, 35.6, 0, 4.2), (13.7, 16.7, 31, 35.6, 4.12, 4.2)], M['soot'], c)
    boxes('Fire grate', [(14.4 + .3 * k, 14.48 + .3 * k, 31.8, 34.8, .5, .6) for k in range(6)] + [(14.3, 16.2, y, y + .1, .1, .5) for y in (31.9, 34.6)], M['iron'], c)
    for k, (y, z, r) in enumerate(((32.6, .85, .24), (33.4, .88, .27), (34.0, .8, .2), (33.0, 1.3, .2))):
        cyl(f'Log {k+1}', 0, 0, -1.2, 1.2, r, M['bark'], c, 14).matrix_world = __import__('mathutils').Matrix.Translation((15.2 * F, y * F, z * F)) @ __import__('mathutils').Euler((math.pi / 2, 0, .2 * k)).to_matrix().to_4x4()
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=24, radius=.92 * F, location=(17.55 * F, 30.3 * F, 2.3 * F)); o = bpy.context.object; o.name = 'Kettle'; smooth(o.data); o.data.materials.append(M['kettle'])
    for q in list(o.users_collection): q.objects.unlink(o)
    c.objects.link(o)
    tube('Kettle arm', [(16.75 * F, 28.4 * F, 4.6 * F), (17.55 * F, 30.3 * F, 4.6 * F), (17.55 * F, 30.3 * F, 3.2 * F)], .012, M['iron'], c, bez=False)
    boxes('Hearth shelf', [(16.8, 17.6, 36.0, 41.6, z, z + .16) for z in (2.2, 4.0, 5.6)], wal, c, .006)
    # dining
    B('Dining table', 26.0, 29.1, 38.4, 45.1, 2.2, 2.4); boxes('Dining table legs', [(26.4, 28.7, 39.2, 39.45, 0, 2.2), (26.4, 28.7, 43.6, 43.85, 0, 2.2)], wal, c, .006)
    boxes('Buffet', [(28.2, 35.8, 44.2, 45.15, 2.5, 2.7), (28.2, 35.8, 44.3, 45.15, 4.4, 4.55), (28.2, 28.4, 44.3, 45.15, 0, 4.4), (35.6, 35.8, 44.3, 45.15, 0, 4.4), (17, 25.9, 47.6, 49.1, 2.4, 2.6), (17, 25.9, 47.7, 49.1, 0, 2.4)], wal, c, .006)
    for i, (x, y, s) in enumerate(((25.1, 40.4, -1), (25.1, 43.0, -1), (30.0, 40.4, 1), (30.0, 43.0, 1), (38.6, 22.6, 0))):       # three-legged chairs
        B(f'Chair seat {i+1}', x - .7, x + .7, y - .65, y + .65, 1.38, 1.5); 
        if s: B(f'Chair back {i+1}', x + s * .62 - .06, x + s * .62 + .06, y - .45, y + .45, 1.5, 2.9)
        else: B(f'Chair back {i+1}', x - .45, x + .45, y + .56, y + .68, 1.5, 2.9)
        boxes(f'Chair legs {i+1}', [(x - .6, x - .5, y - .05, y + .05, 0, 1.4), (x + .5, x + .6, y - .5, y - .4, 0, 1.4), (x + .5, x + .6, y + .4, y + .5, 0, 1.4)], wal, c)
    B('Desk', 36.4, 41.3, 17.0, 21.4, 2.2, 2.38); boxes('Desk legs', [(36.8, 37.0, 17.4, 21, 0, 2.2), (40.6, 40.9, 17.4, 21, 0, 2.2)], wal, c, .006); boxes('Window shelf', [(40.3, 50.2, 15.35, 16.4, 2.3, 2.45)], wal, c, .006)
    boxes('Books', [(41 + .19 * k, 41.16 + .19 * k, 15.5, 16.1, 2.45, 3.1 + .25 * math.sin(k * 7.3)) for k in range(22)], M['books'], c)
    # light coffer: wood grid with translucent panels
    X0, X1, Y0, Y1 = 18.5, 36, 17.2, 34.5
    g = [(X0, X1, y - .06, y + .06, C1 - .05, C1 + .35) for y in np.linspace(Y0 + .06, Y1 - .06, 7)] + [(x - .06, x + .06, Y0, Y1, C1 - .05, C1 + .35) for x in np.linspace(X0 + .06, X1 - .06, 7)]
    boxes('Coffer grid', g, wal, c, .004)
    quad('Coffer light', [(X0, Y0, C1 + .5), (X0, Y1, C1 + .5), (X1, Y1, C1 + .5), (X1, Y0, C1 + .5)], M['coffer'], c)
    # kitchen
    boxes('Kitchen units', [(2.8, 4.7, 39.4, 50, 0, 2.9), (12.8, 14.6, 38.4, 41.6, 0, 3.0), (9.9, 13, 51.6, 53.4, 0, 3), (2.8, 4.0, 40, 50, 4.6, 6.8)], wal, c, .008)
    # second floor
    for n, x0, x1, y0, y1, m in (('Master', 24.6, 31.1, 30.4, 36.8, 'red_wool'), ('Guest', 44.8, 51.1, 30.7, 33.9, 'gold_wool'), ('Study', 9.0, 14.6, 46.0, 49.2, 'gold_wool')):
        z = F2; B(f'{n} bed base', x0, x1, y0, y1, z, z + .8); round_edges(B(f'{n} mattress', x0 + .05, x1 - .05, y0 + .05, y1 - .05, z + .8, z + 1.6, m='linen', b=0), .15, 3)
        round_edges(B(f'{n} blanket', x0 + .02, x0 + (x1 - x0) * .6, y0 - .02, y1 + .02, z + .75, z + 1.68, m=m, b=0), .15, 3)
        round_edges(B(f'{n} pillow', x1 - 1.5, x1 - .2, y0 + .4, y1 - .4, z + 1.6, z + 2.0, m='linen', b=0), .15, 3)
    boxes('Wardrobes', [(22.6, 31.1, 39.6, 41.4, F2, 14.6), (42.6, 51.1, 36, 37.7, F2, 14.6), (19.6, 25.9, 45.9, 47.2, F2, 14.6), (7.6, 14.6, 52.1, 53.4, F2, 14.6), (2.9, 4.3, 40, 48.6, F3, F3 + 2.6), (4.4, 10.6, 52.4, 53.4, F3, 23)], wal, c, .008)
    boxes('Bed shelves', [(28.8, 31.0, 26.8, 30.2, F2 + 1.7, F2 + 1.85), (39.3, 41.8, 22.7, 27.2, F2 + 1.9, F2 + 2.05), (15, 19.6, 24, 27, F2 + 1.0, F2 + 1.2)], wal, c, .006); cushions('Master window cushion', 'x', 15.1, 19.5, 24.1, 26.9, F2 + 1.2, 2)
    B('Study desk', 3.0, 6.7, 39.4, 43.2, F3 + 2.2, F3 + 2.4); B('Study seat', 12.9, 14.9, 44.9, 53, F3, F3 + 1.0); cushions('Study cushion', 'y', 45, 52.9, 12.8, 14.8, F3 + 1.0, 3, 'red_wool')
    B('Gallery bed', 35.8, 38.7, 43, 49, F3, F3 + .9); cushions('Gallery mattress', 'y', 43, 49, 35.9, 38.6, F3 + .9, 1, 'gold_wool', .55)
    # baths
    boxes('Bath tubs', [(32.0, 34.4, 35.3, 41.2, F2, F2 + 1.4), (24, 26.4, 48.5, 54, F2, F2 + 1.4)], M['ceramic'], c, .04); boxes('Bath tiles', [(31.85, 38.65, 34.95, 35.05, F2, 13), (31.85, 38.65, 33.45, 33.55, F2, 13)], M['cork'], c)
    # terrace furniture
    boxes('Terrace planters', [(47.8, 50.4, 8.4, 14.1, .9, .95)], M['soil'], c)
    boxes('Retaining planter soil', [(81.1, 83.7, 26.7, 29.6, .9, 1.0), (94, 99.2, -12.8, -9.4, .6, .8), (113, 117.6, 22.9, 26.6, .6, .8)], M['soil'], c)
    boxes('Roof planter soil', [(34.25, 39.05, 33.35, 40.2, F3 + 1.5, F3 + 1.52)], M['soil'], c)


def build(M, ground=None):
    FRAMES.clear(); PANES.clear()
    structure(M); floors(M); masonry(M, coll('Masonry'), ground); glazing(M); furniture(M)
