"""Stahl House, Case Study House 22 (Pierre Koenig, Los Angeles, 1960). Feet: x east from the outer wall of the bedroom wing, y north from the glass end of the living room, z = 0 on the floor slab.
Plan, column grid (20 ft), heights, roof edges and pool were read from published plans and sections; furniture and colours were set by eye from the photographs of 1960."""
from common import *
from parts import *
import random

BB, BT, DK, RT = 8.9, 9.9, 10.32, 10.9          # beams: bottom and top; pans of the roof deck; top of the fascia
HEAD = 7.4                                       # doors and cupboards
ROOF = [(-18, 41.8), (31.8, 41.8), (31.8, -7.1), (61.5, -7.1), (61.5, 70.6), (-18, 70.6)]
POOL = [(0, 35, 29.7, 42.3), (0, 20, 17.6, 42.3), (.1, 10, 42.2, 49.7), (30, 35, 42.2, 49.7)]        # water
INLET = POOL[2:]
WATER = -.42


def faces(name, quads, mat, c):
    """quads: (points, direction): each one is turned to face its direction."""
    V, f = [], []
    for P, d in quads:
        a, b = np.subtract(P[1], P[0]), np.subtract(P[2], P[0])
        if np.dot(np.cross(a, b), d) < 0: P = P[::-1]
        f.append(tuple(range(len(V), len(V) + len(P)))); V += [tuple(q * F for q in p) for p in P]
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], f); return link(name, me, mat, c)


def deck(a0, a1, b0, b1, pan, depth, at, step=1.0, w0=.15, w1=.085, end=True):
    """Folded steel deck: pans at height `pan`, ribs of the given depth. at(a, b, h) places a point; ribs run along b. Returns quads for faces()."""
    n = int(round((a1 - a0) / step)); s = (a1 - a0) / n; Q = []; d = np.sign(depth); up = np.subtract(at(0, 0, 1), at(0, 0, 0)); ex = np.subtract(at(1, 0, 0), at(0, 0, 0)); ey = np.subtract(at(0, 1, 0), at(0, 0, 0)); lo = pan + depth
    q = lambda p, h0, r, h1, dr: Q.append(([at(p, b0, h0), at(p, b1, h0), at(r, b1, h1), at(r, b0, h1)], dr))
    for k in range(n):
        c = a0 + s * (k + .5); e0, e1 = a0 + s * k, a0 + s * (k + 1)
        q(e0, pan, c - w0, pan, up * d); q(c + w0, pan, e1, pan, up * d); q(c - w0, pan, c - w1, lo, -ex); q(c + w1, lo, c + w0, pan, ex); q(c - w1, lo, c + w1, lo, up * d)
        if end:
            for b, o in ((b0, -ey), (b1, ey)): Q.append(([at(c - w0, b, pan), at(c + w0, b, pan), at(c + w1, b, lo), at(c - w1, b, lo)], o))
    return Q


def ibeam(ax, c, a0, a1, z0=BB, z1=BT, w=.5, t=.05, web=.03):
    """Steel I-beam along x or y: three boxes."""
    it = [(c - w / 2, c + w / 2, z0, z0 + t), (c - w / 2, c + w / 2, z1 - t, z1), (c - web, c + web, z0 + t, z1 - t)]
    return [(a0, a1, p, q, u, v) if ax == 'x' else (p, q, a0, a1, u, v) for p, q, u, v in it]


def hcol(x, y, z0=0, z1=BB, s=.17, t=.03):
    return [(x - s, x + s, y - s, y - s + t, z0, z1), (x - s, x + s, y + s - t, y + s, z0, z1), (x - .02, x + .02, y - s + t, y + s - t, z0, z1)]


COLS = [(x, y) for x in (-10, 0, 20, 40, 60) for y in (50, 70)] + [(x, y) for x in (40, 60) for y in (30, 10, 0)]


def steel(M):
    c = coll('Steel'); B = [*ibeam('x', 50, -21, 60.2), *ibeam('x', 70, -18, 60.2), *ibeam('y', 40, -8.1, 49.9), *ibeam('y', 60, -8.1, 69.9), *ibeam('x', 0, 40.1, 59.9)]
    boxes('Beams', B, M['steel'], c); boxes('Columns', [b for x, y in COLS for b in hcol(x, y)], M['steel'], c)
    # strips that close the deck above the glass
    boxes('Closures', [(0, 60, 49.96, 50.04, BT, DK), (39.96, 40.04, 0, 50, BT, DK), (59.96, 60.04, 0, 70, BT, DK), (40, 60, -.04, .04, BT, DK)], M['steel'], c)
    r = coll('Roof'); under = lambda a, b, h: (a, b, h); side = lambda a, b, h: (b, a, h)
    Q = deck(-18, 40, 41.8, 70.6, DK, -.41, under) + deck(40, 61.5, 50, 70.6, DK, -.41, under) + deck(-7.1, 41.8, 31.8, 61.5, DK, -.41, side) + deck(41.8, 50, 40, 61.5, DK, -.41, side)
    faces('Roof deck', Q, M['deck'], r)
    E = ROOF + ROOF[:1]; fa = []
    for (x0, y0), (x1, y1) in zip(E, E[1:]):                                              # channel around the roof
        a, b, p, q = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1); fa.append((a - .06, b + .06, p - .06, q + .06, BT + .02, RT))
    boxes('Fascia', fa, M['fascia'], r); boxes('Roof edge', [(a - .05, b + .05, p - .05, q + .05, RT, RT + .1) for a, b, p, q, _, _ in fa], M['steel'], r)
    plate('Roofing', [(-18, 61.5, 41.8, 70.6), (31.8, 61.5, -7.1, 41.8)], [], DK + .02, RT - .12, M['gravel'], r)
    boxes('Flue', [(50.6, 53.4, 17.2, 19.2, RT - .2, RT + 1.6), (43, 44, 55, 56, RT - .2, RT + .9), (13.6, 14.4, 66, 66.8, RT - .2, RT + .8)], M['steel'], r)


def walls(M):
    c = coll('Walls'); W = []; w = lambda *a, **k: W.extend(wall(*a, **k)); T = DK
    # the two blind walls: folded steel deck outside, plasterboard inside
    w('y', 69.45, 69.8, .1, 59.8, 0, T); w('x', .12, .45, 50.2, 69.6, 0, T)
    faces('Deck wall', deck(0, 60, .0, BT + .0, 70.02, .34, lambda a, b, h: (a, h, b)) + deck(50.2, 70.2, .0, BT, .02, -.34, lambda a, b, h: (h, a, b)), M['deckwall'], c)
    boxes('Wall base', [(-.4, 60.2, 70.0, 70.45, -.5, .02), (-.4, 0, 50.2, 70.4, -.5, .02), (-.42, .1, 70.0, 70.45, 0, BT), (-.42, .1, 50.0, 50.3, 0, BT)], M['steel'], c)
    # children: closets, wash corner; between the rooms sliding doors
    w('x', 19.8, 20.15, 50.2, 69.5, 0, T, ops=[(50.6, 53.6, 0, HEAD)]); w('x', 6.45, 6.75, 65.2, 69.5, 0, HEAD); w('x', 13.4, 13.7, 65.2, 69.5, 0, HEAD); w('x', 9.45, 9.7, 65.6, 69.5, 0, HEAD); w('y', 62.5, 62.8, 5.0, 15.1, 0, 5.2)
    # master bedroom, dressing room, bath
    w('x', 39.8, 40.15, 50.1, 69.5, 0, T, ops=[(61.9, 65.0, 0, HEAD)]); w('x', 50.35, 50.65, 56.2, 61.9, 0, HEAD); w('x', 50.35, 50.65, 64.9, 69.5, 0, HEAD); w('x', 53.9, 54.2, 64.2, 69.5, 0, HEAD); w('y', 64.2, 64.5, 50.5, 53.9, 0, HEAD, ops=[(50.8, 53.2, 0, 6.9)])
    w('y', 56.0, 56.3, 40.1, 59.8, 0, T, ops=[(54.6, 57.1, 0, HEAD)]); w('y', 52.8, 53.1, 40.1, 54.0, 0, T, ops=[(40.5, 42.9, 0, HEAD), (47.6, 53.4, 0, HEAD)]); w('x', 46.8, 47.1, 53.0, 56.1, 0, T); w('x', 53.8, 54.1, 52.8, 56.1, 0, T)
    solid('Plaster walls', W, M['plaster'], c)
    # dropped ceilings over the closets and the baths
    k = coll('Ceilings'); boxes('Low ceilings', [(.4, 19.8, 65.1, 69.5, HEAD, HEAD + .2), (20.1, 39.8, 65.1, 69.5, HEAD, HEAD + .2), (40.1, 59.8, 56.2, 69.5, HEAD + .1, HEAD + .3), (40.1, 53.9, 53.0, 56.1, HEAD + .1, HEAD + .3)], M['ceiling'], k)
    solid('Ceiling fronts', [('y', 65.1, 65.3, [(a, HEAD), (b, HEAD), (b, T), (a, T)]) for a, b in ((.4, 19.8), (20.1, 39.8))], M['plaster'], k)
    # low wall of the carport, and the gate
    boxes('Carport wall', [(-20.4, -3.2, 49.85, 50.15, 0, 2.95), (-20.4, -20.1, 50, 70, 0, 2.95)], M['plasterout'], c)


def pool(M):
    c = coll('Pool'); X = sorted({v for r in POOL for v in r[:2]} | {0}); Y = sorted({v for r in POOL for v in r[2:]}); D = lambda x, y: None
    on = lambda x, y: any(a < x < b and p < y < q for a, b, p, q in POOL); deep = lambda x, y: -1.9 if any(a < x < b and 42.3 < y < q for a, b, p, q in INLET) else -6.8; Q, T = [], []
    for x0, x1 in zip(X, X[1:]):
        for y0, y1 in zip(Y, Y[1:]):
            mx, my = (x0 + x1) / 2, (y0 + y1) / 2
            if not on(mx, my): continue
            z = deep(mx, my); Q.append(([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], (0, 0, 1)))
            for (ax, ay), (bx, by), n in (((x0, y0), (x0, y1), (1, 0, 0)), ((x1, y0), (x1, y1), (-1, 0, 0)), ((x0, y0), (x1, y0), (0, 1, 0)), ((x0, y1), (x1, y1), (0, -1, 0))):
                ox, oy = mx - n[0] * ((x1 - x0) / 2 + .05), my - n[1] * ((y1 - y0) / 2 + .05); wall_ = lambda u, v: ([(ax, ay, u), (bx, by, u), (bx, by, v), (ax, ay, v)], n)
                if not on(ox, oy): T.append(wall_(-.62, .0)); Q.append(wall_(z, -.62))
                elif deep(ox, oy) > z + .1: Q.append(wall_(z, deep(ox, oy)))
    faces('Pool shell', Q, M['pool'], c); faces('Pool tiles', T, M['pooltile'], c)
    boxes('Pool steps', [(33.8, 35, 29.7, 42.2, -6.7, -1.2), (32.6, 33.81, 29.7, 42.2, -6.7, -2.1), (31.4, 32.61, 29.7, 42.2, -6.7, -3.0)], M['pool'], c, .01)
    cyl('Pool lamp', 10, 17.63, 0, 0, .1, M['steel'], c) if False else None
    w = plate('Water', POOL, [], WATER, WATER, M['water'], c); w.data.update()


def floors(M):
    c = coll('Floors'); f = M['floor']; t = M['terrace']
    plate('Floor', [(-.02, 60.4, 49.7, 70.0), (39.6, 60.4, -.5, 50.0)], [], -.5, 0, f, c); plate('Floor carport', [(-21, -.02, 50, 71)], [], -.5, -.02, t, c)
    G = lambda n, r: plate(n, [r], [], -.45, 0, t, c, .012, 2)                               # pavement of the terrace, cast in fields with open joints
    for i, r in enumerate([(10.05, 19.95, 42.3, 49.66), (20.05, 29.95, 42.3, 49.66), (35.05, 39.55, 40.05, 49.95), (35.05, 39.55, 29.75, 39.95), (20.05, 29.75, 14.8, 29.65), (29.85, 39.55, 14.8, 29.65), (-8.2, -.05, 42.3, 49.95), (-1.1, -.05, 30, 42.2), (-1.1, -.05, 16.6, 29.9), (-1.1, 9.95, 16.6, 17.55), (10.05, 19.95, 16.6, 17.55)]): G(f'Terrace {i}', r)
    for i, (a, b) in enumerate(((-.45, 10.5), (29.5, 35.35))): plate(f'Footbridge {i}', [(a, b, 44.2, 47.3)], [], -.36, .10, t, c, .02, 3)
    # foundation beams that carry the living room over the slope, and the edge beam
    s = coll('Structure'); P = [(12.5, -.48), (-.4, -.48), (-.4, -1.7), (8.6, -7.6), (12.5, -7.6)]
    solid('Foundation beams', [('x', a, a + 1.5, P) for a in (39.8, 49.3)], M['concrete'], s); boxes('Edge beams', [(39.8, 60.2, -.4, .9, -1.7, -.49), (39.8, 41, 12, 50, -2.2, -.49), (59.2, 60.2, 0, 70, -1.6, -.49)], M['concrete'], s)


def windows(M):
    c = coll('Glazing'); K = dict(t=.10, w=.075, h=.07); g = lambda ax, p, a, b, V=(), **k: glz(ax, p, a, b, 0, BB, V, **{**K, **k})
    # bedrooms on the pool: one panel of each room slid open
    g('y', 50.0, .15, 10); g('y', 49.72, .3, 10.2); g('y', 50.0, 30, 39.9); g('y', 49.72, 29.8, 39.7)
    # living wing, pool side: entrance panel open, and the panel on the terrace
    g('x', 40.0, 30.1, 45, [35, 40]); g('x', 39.72, 39.8, 44.9); g('x', 40.0, 10, 20); g('x', 39.72, 10.2, 20.1); g('x', 40.0, .1, 10)
    for a, b in ((10, 20), (20, 30)): FRAMES.append((a, b, 49.62, 50.1, 0, .035)); FRAMES.append((a, b, 49.62, 50.1, BB - .12, BB))
    for a, b in ((45, 50), (20, 30)): FRAMES.append((39.62, 40.1, a, b, 0, .035)); FRAMES.append((39.62, 40.1, a, b, BB - .12, BB))
    # the city
    g('y', 0.0, 40.1, 59.9, [50]); g('x', 60.0, .1, 10); g('x', 60.0, 10, 30, [20]); g('x', 60.0, 30, 50, [40]); g('x', 60.0, 50.1, 55.9); g('x', 60.0, 56.3, 64.5, [60.4], H=[(3.2, .05)])
    window_meshes('Window frames', M['steel'], M['glass'], c)
    boxes('Bath wall panel', [(59.85, 60.15, 64.5, 70, 0, BB)], M['plasterout'], c)


def furniture(M):
    c = coll('Furniture'); rnd = random.Random(22)
    B = lambda n, *a, m='mahogany', b=.012: box(n, *a, M[m], c, b); soft = lambda n, *a, m='white', r=.10: round_edges(B(n, *a, m=m, b=0), r, 3); S = lambda n, it, m, b=.006: boxes(n, it, M[m], c, b)
    def turned(name, x, y, prof, m, n=32, cl=None):
        V = [((x + r * math.cos(2 * math.pi * k / n)) * F, (y + r * math.sin(2 * math.pi * k / n)) * F, z * F) for r, z in prof for k in range(n)]; f = [(j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k) for j in range(len(prof) - 1) for k in range(n)]
        me = bpy.data.meshes.new(name); me.from_pydata(V, [], f + [tuple(range((len(prof) - 1) * n, len(prof) * n))]); smooth(me); return link(name, me, M[m], cl or c)
    def put(obs, x, y, rot, z=0):
        r = math.radians(rot)
        for o in obs:
            q = o.location.copy(); o.location = (x * F + q.x * math.cos(r) - q.y * math.sin(r), y * F + q.x * math.sin(r) + q.y * math.cos(r), z * F + q.z); o.rotation_euler = (0, 0, r)
    ball = lambda n, x, y, z, r, m, k=14: turned(n, x, y, [(max(.004, r * math.sin(math.pi * i / k)), z - r * math.cos(math.pi * i / k)) for i in range(k + 1)], m, 24)
    # ---------------------------------------------------------------- living room
    def settee(n, x, y, rot, w=5.4):                                                        # open black frame, yellow cushions
        h = w / 2; o = [S(f'{n} frame', [(-h, -h + .14, -1.25, -1.05, 0, 1.95), (h - .14, h, -1.25, -1.05, 0, 1.95), (-h, -h + .14, 1.05, 1.25, 0, 2.35), (h - .14, h, 1.05, 1.25, 0, 2.35), (-h, -h + .14, -1.25, 1.25, 1.85, 2.0), (h - .14, h, -1.25, 1.25, 1.85, 2.0), (-h, h, -1.2, -1.08, .75, .95), (-h, h, 1.05, 1.18, .75, .95), (-h, -h + .12, -1.2, 1.2, .75, .92), (h - .12, h, -1.2, 1.2, .75, .92)], 'black')]
        for i in range(2): a, b = -h + .16 + i * (w - .32) / 2, -h + .16 + (i + 1) * (w - .32) / 2; o += [soft(f'{n} seat {i}', a + .02, b - .02, -1.2, 1.0, .94, 1.42, m='yellow'), soft(f'{n} back {i}', a + .02, b - .02, .62, 1.12, 1.42, 2.75, m='yellow')]
        o.append(soft(f'{n} pillow', h - 1.7, h - .35, .25, .72, 1.42, 2.55, m='orange', r=.18)); put(o, x, y, rot)
    settee('Settee west', 42.6, 6.6, 90, 6.2); settee('Settee east', 57.7, 6.3, -90, 4.4)
    def tweed(n, x, y, rot):
        o = [soft(f'{n} seat', -1.15, 1.15, -1.2, .9, .7, 1.5, m='tweed'), soft(f'{n} back', -1.3, 1.3, .7, 1.15, .7, 2.6, m='tweed'), soft(f'{n} arm l', -1.35, -1.05, -1.2, 1.0, .7, 2.0, m='tweed'), soft(f'{n} arm r', 1.05, 1.35, -1.2, 1.0, .7, 2.0, m='tweed'), S(f'{n} legs', [(a, a + .12, b, b + .12, 0, .72) for a in (-1.2, 1.08) for b in (-1.05, .85)], 'mahogany'), soft(f'{n} pillow', -.7, .7, .2, .68, 1.5, 2.45, m='blue', r=.18)]; put(o, x, y, rot)
    tweed('Armchair', 50.3, 2.2, 180); tweed('Armchair 2', 47.3, 2.2, 180)
    S('Rug', [(45.2 + i * .75, 45.2 + (i + 1) * .75, 4.0, 10.4, .008, .04) for i in range(0, 12, 3)], 'rug1', 0); S('Rug bands', [(45.2 + i * .75, 45.2 + (i + 1) * .75, 4.0, 10.4, .008, .04) for i in range(1, 12, 3)], 'rug2', 0); S('Rug lines', [(45.2 + i * .75, 45.2 + (i + 1) * .75, 4.0, 10.4, .008, .04) for i in range(2, 12, 3)], 'rug3', 0)
    B('Coffee table top', 46.6, 50.8, 5.9, 8.1, 1.2, 1.3, m='black'); S('Coffee table frame', [(a, a + .14, b, b + .14, 0, 1.2) for a in (46.6, 50.66) for b in (5.9, 7.96)] + [(46.6, 50.8, 5.9, 6.04, 1.08, 1.2), (46.6, 50.8, 7.96, 8.1, 1.08, 1.2), (46.6, 46.74, 5.9, 8.1, 1.08, 1.2), (50.66, 50.8, 5.9, 8.1, 1.08, 1.2)], 'whitesteel')
    S('Magazine', [(48.2, 49.1, 6.3, 7.0, 1.3, 1.325), (48.9, 49.6, 6.9, 7.6, 1.3, 1.32)], 'white', 0); S('Butter box', [(47.2, 47.7, 7.2, 7.45, 1.3, 1.48)], 'yellow'); turned('Red bowl', 49.9, 7.2, [(.1, 1.3), (.3, 1.36), (.36, 1.46), (.33, 1.46), (.1, 1.36)], 'red')
    B('Side table', 57.0, 59.1, 9.7, 11.6, 1.25, 1.4); S('Side table legs', [(a, a + .12, b, b + .12, 0, 1.25) for a in (57.1, 58.88) for b in (9.8, 11.38)], 'black'); turned('Blue vase', 58.0, 10.7, [(.16, 1.4), (.30, 1.62), (.26, 1.88), (.12, 2.02), (.13, 2.1)], 'blueglaze')
    for i, (x, y, h) in enumerate(((43.0, 12.4, 1.5), (43.6, 19.0, .9), (58.6, 13.6, 1.2))): turned(f'White pot {i}', x, y, [(.38, 0), (.40, .1), (.28, h * .30), (.52, h * .42), (.60, h), (.52, h), (.50, h - .12), (.02, h - .14)], 'whitepot')
    # fireplace: hearth of rough stone, hood of white panels in a steel frame on four posts
    x0, x1, y0, y1, z0, z1 = 46.5, 58.0, 15.1, 21.1, 3.75, 9.86; P = [(a, a + .30, b, b + .30, 0, z1) for a in (x0, x1 - .3) for b in (y0, y1 - .3)]
    R = [(x0, x1, y, y + .28, z, z + .28) for y in (y0 + .01, y1 - .29) for z in (z0, z1 - .29)] + [(x, x + .28, y0, y1, z, z + .28) for x in (x0 + .01, x1 - .29) for z in (z0, z1 - .29)]
    S('Hood frame', P + R, 'steel', 0); S('Hood panels', [(x0 + .1, x1 - .1, y0 + .10, y0 + .16, z0 + .1, z1 - .1), (x0 + .1, x1 - .1, y1 - .16, y1 - .10, z0 + .1, z1 - .1), (x0 + .10, x0 + .16, y0 + .1, y1 - .1, z0 + .1, z1 - .1), (x1 - .16, x1 - .10, y0 + .1, y1 - .1, z0 + .1, z1 - .1)], 'hood', 0)
    S('Hood throat', [(x0 + .15, 49.0, y0 + .15, y1 - .15, z0 + .06, z0 + .12), (54, x1 - .15, y0 + .15, y1 - .15, z0 + .06, z0 + .12), (49, 54, y0 + .15, 16.9, z0 + .06, z0 + .12), (49, 54, 19.6, y1 - .15, z0 + .06, z0 + .12)], 'hood', 0); S('Hood flue', [(49, 54, 16.9, 16.96, z0 + .06, z1), (49, 54, 19.54, 19.6, z0 + .06, z1), (49, 49.06, 16.9, 19.6, z0 + .06, z1), (53.94, 54, 16.9, 19.6, z0 + .06, z1)], 'soot', 0)
    B('Hearth core', 47.6, 54.6, 16.9, 19.7, 0, .92, m='soot', b=0); st = []
    def course(a0, a1, b0, b1, z, h, top=False):                                            # ragged stones around the hearth
        for ax, u0, u1, v in (('x', a0, a1, b0), ('x', a0, a1, b1), ('y', b0, b1, a0), ('y', b0, b1, a1)):
            u = u0
            while u < u1 - .15:
                l = min(rnd.uniform(.45, 1.15), u1 - u); d = rnd.uniform(.30, .46); e = rnd.uniform(-.06, .06); o = (v - d * .5 + e, v + d * .5 + e); dz = rnd.uniform(-.05, .07)
                st.append((u + .015, u + l - .015, *o, z, z + h + (dz if top else 0)) if ax == 'x' else (*o, u + .015, u + l - .015, z, z + h + (dz if top else 0))); u += l
    for k in range(4): course(47.55, 54.6, 16.8, 19.8, .02 + k * .32, .30, k == 3)
    for k in range(3): course(55.2, 57.4, 16.8, 19.8, .02 + k * .32, .30, k == 2)
    o = boxes('Hearth stones', st, M['stone'], c, 0); bevel(o, .03, 2); smooth(o.data); B('Planter soil', 55.2, 57.4, 16.8, 19.8, .0, .82, m='soil', b=0)
    S('Logs', [(50.2, 53.0, 17.7 + .5 * i, 18.0 + .5 * i, .93, 1.2) for i in range(3)] + [(51 + i, 51.3 + i, 17.6, 19.1, 1.2, 1.44) for i in range(2)], 'log', .03); S('Embers', [(50.6, 52.8, 17.75, 18.95, .925, .98)], 'ember', 0)
    # ---------------------------------------------------------------- lamps
    for i, (x, y, z, r) in enumerate(((44.4, 6.8, 7.2, .74), (55.4, 4.4, 7.2, .74), (50.0, 26.2, 7.0, .74), (50.0, -3.6, 7.3, .74))): ball(f'Globe {i}', x, y, z, r, 'globe', 18); cyl(f'Globe rod {i}', x, y, z + r - .02, DK - .02, .022, M['steel'], c, 8)
    # ---------------------------------------------------------------- dining table and chairs
    turned('Dining table', 50, 26.2, [(.02, 2.28), (2.28, 2.28), (2.36, 2.33), (2.34, 2.40), (.02, 2.40)], 'black', 48); turned('Dining table foot', 50, 26.2, [(1.1, 0), (1.05, .06), (.16, .16), (.13, 2.28)], 'black'); turned('Flowers bowl', 50, 26.2, [(.2, 2.4), (.42, 2.52), (.46, 2.66), (.4, 2.66), (.1, 2.5)], 'whitepot')
    B('Dining rug', 46.4, 53.6, 22.9, 29.5, .008, .035, m='straw', b=0)
    def chair(n, x, y, rot, m='orange'):
        o = [S(f'{n} frame', [(a, a + .07, b, b + .07, 0, 2.6 if b > 0 else 1.42) for a in (-.75, .68) for b in (-.72, .68)] + [(-.75, .75, .68, .75, 2.05, 2.6), (-.75, .75, -.72, -.65, 1.33, 1.42), (-.75, -.68, -.7, .7, 1.33, 1.42), (.68, .75, -.7, .7, 1.33, 1.42)], 'black', .004), soft(f'{n} seat', -.72, .72, -.7, .66, 1.42, 1.60, m=m, r=.05)]; put(o, x, y, rot)
    for i, a in enumerate((100, 28, -44, -116, 172)): t = math.radians(a); chair(f'Dining chair {i}', 50 + 3.05 * math.cos(t), 26.2 + 3.05 * math.sin(t), a - 90)
    # ---------------------------------------------------------------- kitchen: free-standing cabinets under a luminous ceiling
    KX0, KX1, KY0, KY1, KZ = 44.6, 57.0, 30.4, 50.0, 7.85
    S('Kitchen canopy', [(KX0, KX1, y, y + .16, KZ, KZ + .55) for y in (KY0, KY1 - .16)] + [(x, x + .16, KY0, KY1, KZ, KZ + .55) for x in (KX0, KX1 - .16)] + [(KX0 + .16, KX0 + .5, KY0, KY1, KZ + .1, KZ + .16)], 'steel'); S('Kitchen posts', [(x, x + .16, y, y + .16, 0, KZ) for x in (KX0, KX1 - .16) for y in (KY0, 40.0, 45.3)], 'steel'); S('Kitchen track', [(KX0, KX0 + .4, KY0 + .1, 45, .0, .03)], 'whitesteel', 0)
    S('Luminous ceiling', [(KX0 + .16, KX1 - .16, KY0 + .16, KY1 - .16, KZ + .20, KZ + .24)], 'luminous', 0); S('Ceiling grid', [(KX0 + .1, KX1 - .1, y, y + .07, KZ + .13, KZ + .2) for y in np.arange(KY0 + 2.4, KY1 - 1, 2.4)] + [(x, x + .07, KY0 + .1, KY1 - .1, KZ + .13, KZ + .2) for x in np.arange(KX0 + 4.1, KX1 - 1, 4.1)], 'whitesteel', 0); S('Canopy top', [(KX0, KX1, KY0, KY1, KZ + .55, KZ + .6)], 'plaster', 0)
    def cabinet(n, a, b, p, q, z0, z1, doors, fronts='NS', top=None, gap=.02):
        B(f'{n} body', a + .05, b - .05, p + .06, q - .06, z0, z1, m='dark', b=0); it = []; e = np.linspace(a, b, doors + 1)
        for u, v in zip(e, e[1:]):
            for sd in fronts: it += [(u + gap, v - gap, *((q - .07, q) if sd == 'N' else (p, p + .07)), lo, hi) for lo, hi in ((z0 + .02, z1 - .62), (z1 - .58, z1 - .03))]
        it += [(x, x + .07, p + .02, q - .02, z0, z1) for x in (a, b - .07)]; S(f'{n} fronts', it, 'mahogany', .004)
        S(f'{n} knobs', [(v - .22, v - .15, (q if sd == 'N' else p - .06), (q + .06 if sd == 'N' else p), z1 - .34, z1 - .27) for u, v in zip(e, e[1:]) for sd in fronts], 'chrome', 0); S(f'{n} feet', [(x, x + .1, y, y + .1, 0, z0) for x in np.linspace(a + .3, b - .4, 4) for y in (p + .3, q - .4)], 'chrome', 0)
        if top: S(f'{n} top', [(a - .1, b + .1, p - .08, q + .08, z1, z1 + .13)], top, .01)
    cabinet('Island', 45.4, 56.6, 37.5, 41.3, .5, 2.85, 6, 'NS', 'counter'); cabinet('Counter', 45.0, 56.8, 31.6, 33.7, .5, 2.85, 6, 'N', 'counter')
    S('Bar', [(45.0, 56.8, 30.5, 31.62, .5, 3.42)], 'mahogany'); S('Bar top', [(44.9, 56.9, 30.4, 31.9, 3.42, 3.54)], 'counter', .01); S('Bar splash', [(45, 56.8, 31.6, 31.66, 2.98, 3.42)], 'counter', 0)
    S('Hanging cabinet', [(45.0, 56.8, 30.7, 31.8, 5.9, 5.96), (45.0, 56.8, 30.7, 31.8, KZ - .08, KZ), (45.0, 45.06, 30.7, 31.8, 5.9, KZ), (56.74, 56.8, 30.7, 31.8, 5.9, KZ)] + [(x, x + .05, 30.75, 31.75, 5.95, KZ - .05) for x in (48.9, 52.8)], 'mahogany', 0); S('Hanging cabinet doors', [(45.06, 56.74, 30.72, 30.76, 5.96, KZ - .08), (45.06, 56.74, 31.74, 31.78, 5.96, KZ - .08)], 'frosted', 0)
    S('Sinks', [(47.0, 48.35, 38.5, 40.2, 2.99, 3.0), (48.5, 49.85, 38.5, 40.2, 2.99, 3.0), (48.2, 49.7, 32.2, 33.3, 2.99, 3.0)], 'chrome', 0); S('Sink bowls', [(47.1, 48.25, 38.6, 40.1, 2.995, 3.006), (48.6, 49.75, 38.6, 40.1, 2.995, 3.006), (48.3, 49.6, 32.3, 33.2, 2.995, 3.006)], 'sink', 0); S('Taps', [(48.38, 48.46, 40.25, 40.33, 2.98, 3.85), (48.38, 48.46, 39.6, 40.33, 3.8, 3.87), (48.9, 48.97, 32.12, 32.19, 2.98, 3.75), (48.9, 48.97, 32.12, 32.7, 3.69, 3.75)], 'chrome', .01)
    S('Hob', [(52.0, 54.6, 38.3, 40.4, 2.98, 3.01)], 'chrome', .003); [turned(f'Ring {i}', x, y, [(.30, 3.01), (.30, 3.03), (.02, 3.03)], 'black', 24) for i, (x, y) in enumerate(((52.6, 38.9), (54.0, 38.9), (52.6, 39.9), (54.0, 39.9)))]
    turned('Red casserole', 50.9, 40.2, [(.36, 2.99), (.44, 3.05), (.46, 3.38), (.46, 3.42), (.2, 3.5), (.05, 3.52)], 'red'); turned('Fruit bowl', 46.2, 38.6, [(.2, 2.99), (.5, 3.16), (.56, 3.28), (.5, 3.28), (.1, 3.1)], 'straw')
    for i, (x, y, z, m) in enumerate(((46.0, 38.5, 3.32, 'yellow'), (46.35, 38.4, 3.32, 'orange'), (46.3, 38.8, 3.33, 'red'), (46.02, 38.84, 3.31, 'orange'), (46.18, 38.6, 3.5, 'yellow'))): ball(f'Fruit {i}', x, y, z, .17, m, 8)
    turned('Yellow pot', 54.0, 39.9, [(.28, 3.03), (.32, 3.1), (.32, 3.42), (.05, 3.46)], 'yellow'); turned('Dish 1', 51.6, 31.2, [(.1, 3.54), (.3, 3.6), (.34, 3.68), (.28, 3.68), (.05, 3.6)], 'red'); turned('Dish 2', 53.0, 31.2, [(.12, 3.54), (.16, 3.6), (.15, 4.1), (.08, 4.25)], 'orange'); [turned(f'Glass {i}', 46.2 + i * .33, 32.6, [(.1, 2.99), (.12, 3.4), (.02, 3.4)], 'yellow', 12) for i in range(4)]
    # tall block: cupboards towards the entrance, ovens and refrigerator towards the kitchen
    cabinet('Tall block', 45.0, 56.8, 45.6, 49.9, .3, 2.9, 6, 'NS'); S('Tall fronts', [(u + .02, v - .02, *y, lo, hi) for u, v in zip(np.linspace(45, 56.8, 7), np.linspace(45, 56.8, 7)[1:]) for y, lo, hi in (((49.83, 49.9), 2.92, KZ - .05), ((45.6, 45.67), 5.8, KZ - .05))] + [(45, 45.07, 45.62, 49.88, 2.9, KZ), (56.73, 56.8, 45.62, 49.88, 2.9, KZ)], 'mahogany', .004); S('Tall body', [(45.06, 56.74, 45.66, 49.84, 2.9, KZ - .02)], 'dark', 0)
    S('Ovens', [(45.1, 47.0, 45.58, 45.68, 2.95, 4.3), (45.1, 47.0, 45.58, 45.68, 4.36, 5.7)], 'pink', .01); S('Oven glass', [(45.35, 46.75, 45.55, 45.6, 3.2, 3.9), (45.35, 46.75, 45.55, 45.6, 4.6, 5.3)], 'screen', 0); S('Refrigerator', [(53.0, 56.7, 45.55, 45.7, .4, 5.7)], 'pink', .02); S('Handles', [(54.75, 54.82, 45.44, 45.55, 2.4, 3.6), (54.95, 55.02, 45.44, 45.55, 2.4, 3.6), (45.35, 46.75, 45.48, 45.55, 4.12, 4.18), (45.35, 46.75, 45.48, 45.55, 5.52, 5.58)], 'chrome', 0); S('Niche', [(47.1, 52.9, 45.58, 45.66, 2.95, 5.75)], 'counter', 0); S('Work shelf', [(47.0, 53.0, 45.3, 45.7, 2.9, 3.0)], 'counter', .005)
    # ---------------------------------------------------------------- children's room
    def bed(n, x0, x1, y0, y1, m='white', cover='blue'):
        B(f'{n} base', x0, x1, y0, y1, .35, .8); S(f'{n} legs', [(a, a + .14, b, b + .14, 0, .36) for a in (x0 + .1, x1 - .24) for b in (y0 + .2, y1 - .34)], 'black'); soft(f'{n} mattress', x0 + .05, x1 - .05, y0 + .05, y1 - .05, .8, 1.5, m=m, r=.12); soft(f'{n} cover', x0 - .03, x1 + .03, y0 - .03, y1 - 1.7, .95, 1.58, m=cover, r=.12); soft(f'{n} pillow', x0 + .3, x1 - .3, y1 - 1.5, y1 - .2, 1.48, 1.95, m='white', r=.18)
    bed('Bed 1', 6.0, 9.3, 55.8, 62.4, cover='orange'); bed('Bed 2', 10.6, 13.9, 55.8, 62.4, cover='yellow')
    for a, b in ((.5, 2.3), (17.7, 19.75)): S(f'Closet {a}', [(a, b, 62.6, 69.4, 0, HEAD - .02)], 'plaster', 0); S(f'Closet doors {a}', [((b - .02, b + .06, y + .03, y + 2.2, .1, HEAD - .1) if a < 5 else (a - .06, a + .02, y + .03, y + 2.2, .1, HEAD - .1)) for y in (62.65, 64.9, 67.15)], 'mahogany', .004)
    B('Long desk', .6, 2.2, 55.9, 61.8, 2.2, 2.35); S('Desk legs', [(a, a + .1, b, b + .1, 0, 2.2) for a in (.7, 2.0) for b in (56, 61.6)] + [(a, a + .1, b, b + .1, 0, 2.2) for a in (17.9, 19.2) for b in (54.2, 59.3)], 'black'); B('Desk', 17.8, 19.4, 54.0, 59.6, 2.2, 2.35); chair('Desk chair', 16.9, 57.4, 90, 'blue'); S('Books', [(19.0, 19.3, y, y + .11, 2.35, 3.0 + .18 * math.sin(y * 7)) for y in np.arange(57.4, 59.2, .14)], 'red', 0); S('Books 2', [(.7, 1.1, y, y + .12, 2.35, 3.05 + .16 * math.sin(y * 5)) for y in np.arange(58.4, 60.4, .16)], 'blue', 0)
    for i, x in enumerate((4.0, 15.6)): S(f'Basin cabinet {i}', [(x - 1.4, x + 1.4, 67.5, 69.4, .4, 2.6)], 'mahogany'); S(f'Basin top {i}', [(x - 1.45, x + 1.45, 67.4, 69.45, 2.6, 2.72)], 'counter'); turned(f'Basin {i}', x, 68.4, [(.66, 2.72), (.62, 2.74), (.3, 2.725), (.02, 2.725)], 'ceramic'); S(f'Mirror {i}', [(x - 1.35, x + 1.35, 69.40, 69.45, 3.2, 6.6)], 'mirror', 0)
    def toilet(n, x, y, rot): put([soft(f'{n} bowl', -.55, .55, -1.3, .5, .2, 1.3, m='ceramic', r=.22), soft(f'{n} tank', -.75, .75, .45, 1.0, .9, 2.5, m='ceramic', r=.08)], x, y, rot)
    toilet('Toilet 1', 8.1, 68.3, 0); S('Shower 1', [(9.7, 13.4, 65.6, 69.45, .005, .03), (9.68, 9.74, 65.6, 69.45, 0, HEAD), (13.36, 13.42, 65.6, 69.45, 0, HEAD), (9.7, 13.4, 69.40, 69.46, 0, HEAD)], 'bluetile', 0)
    # ---------------------------------------------------------------- master bedroom
    B('Headboard', 26.0, 34.0, 69.25, 69.42, 0, 3.3); B('Low shelf 1', 20.6, 26.0, 67.9, 69.4, 1.0, 1.75); B('Low shelf 2', 34.0, 39.6, 67.9, 69.4, 1.0, 1.75); bed('Master bed', 26.7, 33.3, 62.2, 69.2, cover='tweed')
    for i, x in enumerate((25.0, 35.0)): turned(f'Bed lamp {i}', x, 68.6, [(.3, 1.75), (.3, 1.8), (.05, 1.85), (.05, 2.4)], 'chrome', 16); turned(f'Bed lamp shade {i}', x, 68.6, [(.42, 2.35), (.34, 3.05), (.02, 3.05)], 'globe', 24)
    def lounge(n, x, y, rot, m='orange'): put([soft(f'{n} seat', -1.1, 1.1, -1.2, 1.0, .95, 1.4, m=m), soft(f'{n} back', -1.1, 1.1, .75, 1.15, 1.2, 2.9, m=m), S(f'{n} frame', [(-1.25, -1.1, -1.2, 1.2, .8, .95), (1.1, 1.25, -1.2, 1.2, .8, .95), (-1.25, -1.15, -1.1, -1, 0, 1.9), (1.15, 1.25, -1.1, -1, 0, 1.9), (-1.25, -1.15, 1, 1.1, 0, 1.9), (1.15, 1.25, 1, 1.1, 0, 1.9), (-1.28, -1.1, -1.2, 1.2, 1.85, 1.95), (1.1, 1.28, -1.2, 1.2, 1.85, 1.95)], 'black')], x, y, rot)
    lounge('Lounge chair', 23.0, 56.0, 60); soft('Footstool', 25.6, 27.6, 54.4, 56.2, .7, 1.25, m='orange'); S('Footstool legs', [(a, a + .1, b, b + .1, 0, .72) for a in (25.8, 27.3) for b in (54.6, 55.9)], 'black'); S('Round table legs', [(21.7, 21.8, 59.5, 59.6, 0, 1.5), (22.6, 22.7, 59.5, 59.6, 0, 1.5), (22.1, 22.2, 60.3, 60.4, 0, 1.5)], 'black', 0); turned('Round table', 22.2, 59.9, [(.02, 1.5), (.85, 1.5), (.85, 1.6), (.02, 1.6)], 'mahogany'); B('Chest', 37.9, 39.7, 54.4, 59.4, .5, 2.7); S('Chest lines', [(37.86, 37.91, 54.5, 59.3, z, z + .03) for z in (1.2, 1.95)], 'black', 0); S('Chest legs', [(a, a + .1, b, b + .1, 0, .5) for a in (38.1, 39.4) for b in (54.7, 59.0)], 'black'); B('Master rug', 25.2, 34.8, 58.0, 66.4, .008, .035, m='tweed', b=0)
    # curtains gathered beside the openings
    def curtain(n, x0, x1, y, m='curtain'):
        k = int((x1 - x0) / .055); X = np.linspace(x0, x1, k); Yc = y + .14 * np.sin(X * 15) + .03 * np.sin(X * 41); V = [(a * F, b * F, z * F) for z in (.05, BB - .1) for a, b in zip(X, Yc)]
        me = bpy.data.meshes.new(n); me.from_pydata(V, [], [(i, i + 1, k + i + 1, k + i) for i in range(k - 1)]); smooth(me); link(n, me, M[m], c)
    curtain('Curtain 1', .6, 2.8, 50.55); curtain('Curtain 2', 37.0, 39.6, 50.55); curtain('Curtain 3', 16.8, 19.6, 50.55) if False else None
    # ---------------------------------------------------------------- dressing room, baths
    S('Wardrobes', [(40.3, 50.3, 67.6, 69.4, 0, HEAD), (40.3, 50.3, 56.4, 58.2, 0, HEAD)], 'plaster', 0); S('Wardrobe doors', [(40.35 + 2.49 * i, 40.35 + 2.49 * i + 2.44, y, y + .07, .1, HEAD - .05) for i in range(4) for y in (67.54, 58.18)], 'mahogany', .004)
    S('Vanity', [(57.9, 59.75, 56.5, 64.2, .5, 2.6)], 'mahogany'); S('Vanity top', [(57.8, 59.8, 56.4, 64.3, 2.6, 2.72)], 'counter'); [turned(f'Basin {i+2}', 58.8, y, [(.62, 2.72), (.58, 2.74), (.3, 2.725), (.02, 2.725)], 'ceramic') for i, y in enumerate((58.6, 61.8))]; S('Make-up table', [(50.7, 52.2, 56.5, 61.6, 2.2, 2.34)], 'counter'); S('Make-up mirror', [(50.66, 50.71, 57, 61, 3.0, 6.0)], 'mirror', 0); toilet('Toilet 2', 52.2, 68.3, 0); toilet('Toilet 3', 45.6, 54.6, -90)
    S('Sunken shower', [(54.2, 59.7, 65.2, 69.4, .004, .03), (54.18, 54.24, 65.2, 69.4, 0, HEAD), (54.2, 59.7, 69.36, 69.44, 0, HEAD), (59.7, 59.76, 65.2, 69.4, 0, HEAD)], 'bluetile', 0); S('Shower kerb', [(54.2, 59.7, 65.0, 65.2, 0, .35)], 'bluetile', .01); S('Bath mat', [(53.6, 57.4, 57.4, 63.8, .004, .02)], 'bluetile', 0)
    S('Guest basin', [(40.4, 42.2, 54.6, 55.95, .5, 2.6)], 'mahogany'); S('Guest basin top', [(40.35, 42.3, 54.5, 56, 2.6, 2.7)], 'counter'); S('Guest mirror', [(40.5, 42.2, 55.93, 55.98, 3.2, 6.2)], 'mirror', 0); S('Laundry', [(47.8, 50.3, 53.8, 55.9, 0, 3.0), (50.6, 53.4, 53.8, 55.9, 0, 3.0)], 'whitepot', .02)
    # ---------------------------------------------------------------- terrace
    def longchair(n, x, y, rot, m='cord'):
        o = [S(f'{n} frame', [(-1.05, -.97, -3.2, 3.2, .95, 1.05), (.97, 1.05, -3.2, 3.2, .95, 1.05), (-1.0, 1.0, -3.2, -3.12, .95, 1.05), (-1.0, 1.0, 3.12, 3.2, .95, 1.05)] + [(a, a + .08, b, b + .08, 0, .96) for a in (-1.04, .96) for b in (-2.6, 2.3)], 'whitesteel', .003), S(f'{n} cords', [(-1.0 + i * .1, -.94 + i * .1, -3.15, .9, 1.03, 1.08) for i in range(20)], m, 0)]
        b = B(f'{n} back', -1.0, 1.0, 0, 2.6, -.03, .03, m=m, b=0); b.location = (0, 0, 0)
        for v in b.data.vertices: v.co.y += 1.3 * F
        r = math.radians(rot); a = math.radians(38); put(o, x, y, rot); from mathutils import Matrix
        b.matrix_world = Matrix.Translation((x * F, y * F, 0)) @ Matrix.Rotation(r, 4, 'Z') @ Matrix.Translation((0, .85 * F, 1.06 * F)) @ Matrix.Rotation(a, 4, 'X'); bpy.context.view_layer.update()
    longchair('Lounger 1', 35.4, 18.2, -52); longchair('Lounger 2', 30.8, 17.4, -52); soft('Lounger pillow', 30.0, 31.6, 18.4, 19.3, 1.4, 1.75, m='red', r=.15)
    turned('Terrace table', 26.6, 25.2, [(.02, 1.4), (1.0, 1.4), (1.02, 1.45), (1.0, 1.5), (.02, 1.5)], 'whitesteel'); S('Terrace table legs', [(26.55, 26.65, 25.15, 25.25, 0, 1.4)], 'whitesteel', 0); turned('Terrace table foot', 26.6, 25.2, [(.6, 0), (.58, .05), (.05, .09)], 'whitesteel'); chair('Terrace chair 1', 24.0, 26.2, 68, 'blue'); chair('Terrace chair 2', 26.0, 22.4, 168, 'orange')
    S('Diving board', [(-6.4, 2.6, 25.5, 27.1, 1.05, 1.2)], 'whitesteel', .01); S('Diving board stand', [(x, x + .15, y, y + .15, -.6, 1.05) for x in (-6.0, -2.0) for y in (25.6, 26.85)], 'chrome', .005)
    for i, (x, y, h, r) in enumerate(((38.6, 28.9, 1.35, 1.0), (8.4, 43.2, 1.2, .9), (28.9, 43.4, 1.2, .9), (21.2, 15.8, 1.1, .8), (-6.8, 43.4, 1.4, 1.0))): turned(f'Terrace pot {i}', x, y, [(.42 * r, 0), (.46 * r, .05), (.78 * r, h * .8), (.8 * r, h), (.7 * r, h), (.68 * r, h - .15), (.02, h - .16)], 'whitepot')
    S('Gate', [(-3.1, -.45, 49.95, 50.05, .1, .2), (-3.1, -.45, 49.95, 50.05, 2.8, 2.9)] + [(-3.1 + .24 * i, -3.03 + .24 * i, 49.96, 50.04, .1, 2.9) for i in range(12)], 'steel', 0); g = bpy.data.objects['Gate']; g.data.transform(__import__('mathutils').Matrix.Translation((3.1 * F, -50 * F, 0))); g.location = (-3.1 * F, 50 * F, 0); g.rotation_euler = (0, 0, math.radians(97))


POTS = [(43.0, 12.4, 1.36, 'cactus', 5.0), (43.6, 19.0, .78, 'snake', 2.0), (58.6, 13.6, 1.08, 'snake', 2.6), (38.6, 28.9, 1.2, 'agave', 1.3), (8.4, 43.2, 1.05, 'snake', 2.2), (28.9, 43.4, 1.05, 'cactus', 2.6), (21.2, 15.8, .95, 'agave', 1.2), (-6.8, 43.4, 1.25, 'snake', 2.6), (55.8, 17.8, .82, 'snake', 1.6), (56.8, 18.9, .82, 'agave', .9), (56.6, 17.4, .82, 'agave', .8), (55.7, 19.3, .82, 'snake', 1.3), (38.9, 55.2, 2.7, 'snake', 1.1)]     # what grows in the pots: see site_model.py


def build(M):
    FRAMES.clear(); PANES.clear(); steel(M); walls(M); pool(M); floors(M); windows(M); furniture(M)
