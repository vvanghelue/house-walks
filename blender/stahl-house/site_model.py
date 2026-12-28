"""The promontory above Los Angeles: a flat top held by the slope, dry grass and chaparral, neighbours on the hillside, and the city down to the sea.
Feet near the house, metres for the city. The city is a simplified map: street grid, hills, and the clusters of towers are at their real bearings and distances."""
from common import *
from parts import plate
from terrain import *
from house import POOL, POTS

C0 = (22., 32.)                                                                                           # centre of the near zone
TOP = [(-34, 100), (-28, 84), (-23, 68), (-21.6, 50), (-15, 40), (-11, 28), (-9, 21), (-4, 14.6), (4.5, 11.0), (14, 10.0), (25, 10.6), (36, 10.6), (44, 8.5), (47.4, 0), (49.4, -6), (51.5, -9.5), (64.3, -9.5), (64.6, 40), (64.6, 84), (66, 100)]       # edge of the flat top
ROAD = [(-900, 640), (-520, 420), (-260, 236), (-150, 160), (-80, 116), (-35, 96), (10, 90.5), (60, 93), (130, 104), (230, 132), (360, 150), (620, 120), (1000, 240)]
ZC = -430.0                                                                                               # the city, feet below the house


def edge(x, y):
    """Distance to the flat top (0 on it) and its angle seen from the middle of the terrace."""
    P = np.array(TOP); ins = np.zeros(x.shape, bool); j = len(P) - 1
    for i in range(len(P)):
        a, b = P[i], P[j]; t = ((a[1] > y) != (b[1] > y)) & (x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1] + 1e-12) + a[0]); ins ^= t; j = i
    d = polydist(TOP, x, y)[0]; return np.where(ins, 0, d), np.degrees(np.arctan2(y - 45, x - 22))


def region(x, y):
    """The hills at large, feet."""
    front = y + 160 * np.sin(x / 830 + .6) + 90 * np.sin(x / 310); t = sm(-1350, 2600, front); h = ZC + 960 * t ** 1.05; env = sm(-1250, -500, front)
    h = h + env * (95 * np.sin(x / 390 + 1.9) + 40 * vn(x / 260, y / 260) + 14 * vn(x / 90, y / 90)) + 190 * np.exp(-((x - 60 - .1 * y) / 330) ** 2) * sm(-300, 60, y) * sm(1500, 300, y)
    bowl = sm(1100, 350, np.abs(x - 120)) * sm(150, -120, y)                                            # the slope falls straight to the city in front of the living room
    return h * (1 - bowl) + bowl * np.maximum(ZC, np.interp(-y, [-150, 0, 90, 200, 420, 760, 1000], [-20, -60, -125, -200, -310, -405, -430]) + 9 * vn(x / 90, y / 90) + 22 * vn(x / 260, y / 260))


def ground_h(x, y):
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); d, a = edge(x, y); n = .8 * vn(x * .13, y * .13) + 1.8 * vn(x * .045 + 5, y * .045)
    S = -np.interp(d, [0, 1.5, 5, 9, 14, 22, 40, 70, 120, 200], [0, 2.2, 7.5, 15, 25, 36, 52, 74, 106, 150]); W = -np.interp(d, [0, 4, 12, 24, 45, 80, 140, 200], [0, .8, 3.2, 8.5, 20, 42, 80, 116]); E = -np.interp(d, [0, .6, 9, 16, 75, 90, 140, 200], [0, .8, 12.5, 14, 15, 24, 52, 80])
    we = sm(-66, -30, a) * sm(75, 60, a); ws = sm(-140, -108, a) * (1 - sm(-66, -30, a)); near = E * we + S * ws + W * np.clip(1 - we - ws, 0, 1); near = near + n * sm(1, 10, d) * (1 - .8 * we * sm(20, 16, d))
    r, s, side = polydist(ROAD, x, y); zr = np.interp(x, [-900, -260, -80, -20, 40, 70, 130, 360, 1000], [70, 14, 2.5, -.5, -1.6, -3, -9.5, -34, -90]); north = side < 0
    up = zr + np.interp(r, [0, 10, 13, 24, 60, 200], [0, 0, 1.2, 14, 32, 105]) + n * 1.6 * sm(13, 40, r); R = region(x, y); k = sm(90, 420, np.where(north, r, d)); h = np.where(north & (y > 60), up, near) * (1 - k) + R * k
    rb = sm(15, 9.5, r); h = h * (1 - rb) + zr * rb                                                       # the road
    top = d <= 0; h = np.where(top & (rb <= 0), -.32, h); st = sm(76, 84, y) * top; h = np.where(top, h * (1 - st) + zr * st, h)
    under = ((x > -.3) & (x < 60.2) & (y > 49.9) & (y < 69.9)) | ((x > 39.8) & (x < 60.2) & (y > -.4) & (y < 50)) | ((x > -8) & (x < 39.6) & (y > 42.5) & (y < 50)) | ((x > 20) & (x < 39.6) & (y > 15) & (y < 42.5)) | ((x > -20.8) & (x < 0) & (y > 50) & (y < 70.6)); h = np.where(under, np.minimum(h, -.75), h)
    for p, q, u, v in POOL: h = np.where((x > p - .8) & (x < q + .8) & (y > u - .8) & (y < v + .8), -8.2, h)
    return h


def attrs(x, y):
    d, a = edge(x, y); r, s, side = polydist(ROAD, x, y); e = 1.2 * vn(x * .5, y * .5); south = sm(18, 14, y + e) * sm(-14, -8, x) * sm(50, 44, x)
    g = (d <= 0) * np.maximum(sm(60.2, 60.8, x + .3 * e) * sm(86, 80, y), np.maximum(sm(17, 16, y), sm(.2, -.6, x) * sm(49, 46, y))); g = np.maximum(g, sm(3.5, 0, d + e) * (y < 60) * .8); road = sm(9.8, 9.0, r + .15 * e)
    pav = (d <= 0) * sm(3.5, 2.5, x) * sm(70, 70.4, y) * (1 - road) * sm(-27, -25, x); straw = np.clip(sm(-.35, .35, vn(x * .06 + 9, y * .06) + .5 * vn(x * .21, y * .21) + .25), 0, 1) * sm(0, 4, d); straw = np.maximum(straw, .5 * (y > 70.6) * (d <= 0) * (x > 3))
    return dict(gravel=g * (1 - road), straw=straw * (1 - g) * (1 - road), road=road, paved=pav)


def ground(M):
    c = coll('Ground', coll('Site')); n = 1000; a = np.linspace(-1, 1, n); g = np.sign(a) * (np.abs(a) * .11 + np.abs(a) ** 3.2 * .89); X, Y = np.meshgrid(C0[0] + g * 1650, C0[1] + g * 1650, indexing='ij'); V = np.stack([X, Y, ground_h(X, Y)], -1).reshape(-1, 3)
    I = np.arange(n * n).reshape(n, n); q = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4); me = mesh_np('Ground', V * F, np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]))
    for k, v in attrs(V[:, 0], V[:, 1]).items(): me.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', v.astype(np.float32))
    smooth(me); link('Ground', me, M['ground'], c); h = coll('Hardscape', coll('Site')); rng = np.random.default_rng(4); it = []
    P = [(46.9, 1.2), (49.0, -6.2), (51.2, -10.0), (64.8, -10.0), (65.0, 6)]                              # dry stone wall that holds the corner of the terrace
    for (x0, y0), (x1, y1) in zip(P, P[1:]):
        L = math.hypot(x1 - x0, y1 - y0); u = 0
        while u < L:
            l = rng.uniform(.7, 1.6); t = (u + l / 2) / L; px, py = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t; w = l / 2 if abs(x1 - x0) > abs(y1 - y0) else .55; v = l / 2 if abs(x1 - x0) <= abs(y1 - y0) else .55
            for k in range(8): j = rng.uniform(-.12, .12, 2); it.append((px - w + j[0], px + w + j[0] - .03, py - v + j[1], py + v + j[1] - .03, -.35 - .62 * (k + 1), -.38 - .62 * k + (rng.uniform(0, .25) if k == 0 else 0)))
            u += l
    o = boxes('Retaining wall', it, M['stone'], h, .02)
    boxes('Street kerb', [(4, 64.4, 81.6, 82.1, -2.2, -.55)], M['concrete'], h, .02)


# ---------------------------------------------------------------- succulents, cacti, palms: triangles with a colour per vertex
class Blades:
    def __init__(self): self.V, self.T, self.C, self.o = [], [], [], 0
    def add(self, v, t, c): self.V.append(v); self.T.append(np.asarray(t) + self.o); self.C.append(np.broadcast_to(c, (len(v), 3)) if np.ndim(c) == 1 else c); self.o += len(v)
    def blade(self, p, d, up, L, w, bend, c0, c1, n=6, fold=.35, tip=.9):
        """Leaf that starts at p along d and bends down; w: width; fold: depth of the gutter."""
        t = np.linspace(0, 1, n); d = d / np.linalg.norm(d); s = np.cross(d, up); s /= np.linalg.norm(s) + 1e-9; m = np.cross(s, d); P = p + L * (t[:, None] * d - (bend * t ** 2)[:, None] * np.array([0, 0, 1.])); W = w * (np.sin(np.pi * np.clip(t * .75 + .22, 0, 1)) ** .8) * (1 - t ** 6 * tip); W[-1] = w * .02
        V = np.concatenate([P + s * W[:, None] / 2 + m * W[:, None] * fold * .5, P, P - s * W[:, None] / 2 + m * W[:, None] * fold * .5]); T = []
        for i in range(n - 1):
            for a in (0, n): T += [(a + i, a + i + 1, a + n + i + 1), (a + i, a + n + i + 1, a + n + i)]
        self.add(V, T, np.tile(np.array(c0) * (1 - t[:, None]) + np.array(c1) * t[:, None], (3, 1)))
    def tube(self, P, R, c, n=9, ribs=0.):
        P = np.asarray(P, float); m = len(P); a = np.arange(n) * 2 * np.pi / n; r = 1 + ribs * np.where(np.arange(n) % 2, -1, 1); V = np.concatenate([P[k] + R[k] * np.stack([np.cos(a) * r, np.sin(a) * r, 0 * a], 1) for k in range(m)]); T = []; i = np.arange(n); j = (i + 1) % n
        for k in range(m - 1): T.append(np.stack([k * n + i, k * n + j, (k + 1) * n + j], 1)); T.append(np.stack([k * n + i, (k + 1) * n + j, (k + 1) * n + i], 1))
        q = np.array(c)[None] * (1 + (.35 if ribs else .12) * np.where(np.arange(n) % 2, -1, 1))[:, None]; self.add(V, np.concatenate(T), np.tile(q, (m, 1)))
    def agave(self, x, y, z, R, rng, n=30, c=((.105, .155, .075), (.215, .270, .130))):
        for k in range(n):
            t = k / n; a = k * 2.39996 + rng.normal(0, .08); e = math.radians(8 + 72 * t ** 1.1 + rng.normal(0, 3)); d = np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)]); self.blade(np.array([x, y, z]), d, np.array([0, 0, 1.]), R * (1 - .30 * t) * rng.uniform(.9, 1.1), R * .20, .12 * (1 - t), c[0], c[1], 6, .5)
    def snake(self, x, y, z, H, rng, n=13):
        for k in range(n):
            a = rng.uniform(0, 6.28); r = H * .10 * math.sqrt(rng.uniform()); d = np.array([math.cos(a) * .16, math.sin(a) * .16, 1.]); self.blade(np.array([x + r * math.cos(a), y + r * math.sin(a), z]), d, np.array([math.cos(a + 1.3), math.sin(a + 1.3), .1]), H * rng.uniform(.55, 1.05), H * .085, -.02, (.045, .085, .035), (.125, .175, .070), 6, .3)
    def cactus(self, x, y, z, H, rng):
        def col(x, y, z, h, r): t = np.concatenate([np.linspace(0, .8, 6), np.linspace(.85, 1, 7)]); self.tube([(x, y, z + h * u) for u in t], [r * (.86 + .14 * min(1, u * 5)) * (1 if u < .85 else math.sqrt(max(.01, 1 - ((u - .85) / .15) ** 2))) for u in t], (.070, .125, .055), 26, .09)
        col(x, y, z, H, H * .075)
        for a, h, l in ((.6, .28, .45), (2.7, .42, .40), (4.6, .20, .36)): q = H * .15; px, py = x + q * math.cos(a), y + q * math.sin(a); self.tube([(x, y, z + H * h), (x + .6 * q * math.cos(a), y + .6 * q * math.sin(a), z + H * (h + .01)), (px, py, z + H * (h + .06))], [H * .04, H * .045, H * .05], (.070, .125, .055), 10, .10); col(px, py, z + H * (h + .05), H * l, H * .052)
    def palm(self, x, y, z, H, rng, R=2.3, n=34):
        P = np.array([(x + .02 * H * math.sin(u * 2.2), y + .015 * H * math.sin(u * 3), z + H * u) for u in np.linspace(-.02, 1, 14)]); self.tube(P, np.linspace(.21, .14, 14) * (1 + .06 * rng.normal(0, 1, 14)), (.17, .135, .10), 12, .05); top = P[-1]
        for k in range(n):
            t = k / n; a = k * 2.39996; e = math.radians(-48 + 118 * t); L = R * rng.uniform(.85, 1.1); d = np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)]); s = np.array([-math.sin(a), math.cos(a), 0]); u = np.linspace(0, 1, 26); C = top + L * (u[:, None] * d - (.42 * u ** 2)[:, None] * np.array([0, 0, 1.])); self.tube(C[::5], np.linspace(.022, .006, len(C[::5])), (.17, .17, .07), 4)
            g = np.array((.060, .098, .032)) if t > .18 else np.array((.26, .18, .085)); V, T = [], []
            for i in range(3, 26):
                f = C[i] - C[i - 1]; f /= np.linalg.norm(f); l = L * .34 * math.sin(math.pi * (u[i] * .82 + .14))
                for q in (-1, 1): e_ = f * .55 + s * q * .85 + np.array([0, 0, -.22 + rng.normal(0, .06)]); e_ /= np.linalg.norm(e_); o = len(V); w = f * .017 * L; V += [C[i] - w, C[i] + w, C[i] + e_ * l]; T.append((o, o + 1, o + 2))
            self.add(np.array(V), T, g * rng.uniform(.85, 1.25))
    def object(self, name, mat, c):
        v = np.concatenate(self.V); me = mesh_np(name, v, np.concatenate(self.T)); q = np.concatenate(self.C); at = me.color_attributes.new('tint', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.column_stack([q, np.ones(len(q))]).astype(np.float32).ravel()); smooth(me); print(name, len(me.polygons), 'triangles'); return link(name, me, mat, c)


PALMS = [(-27, 34, 7.5), (69.5, 62, 6.2), (-46, 74, 9.0)]


def blades(M):
    c = coll('Blades', coll('Site')); rng = np.random.default_rng(12); b = Blades()
    for x, y, z, k, s in POTS: getattr(b, k)(x * F, y * F, z * F, s * F, rng)
    def bed(n, f, r0, r1, dmin):
        pts = []
        for _ in range(n * 30):
            if len(pts) >= n: break
            x, y = f()
            if any(math.hypot(x - p, y - q) < dmin for p, q in pts): continue
            pts.append((x, y)); s = rng.uniform(r0, r1); z = float(ground_h(x, y)); t = rng.uniform(.8, 1.25); b.agave(x * F, y * F, z * F - .02, s, rng, int(rng.integers(16, 30)), (tuple(np.array((.085, .130, .060)) * t), tuple(np.array((.200, .235, .105)) * t)) if rng.random() < .75 else ((.13, .15, .11), (.27, .30, .22)))
    bed(46, lambda: (rng.uniform(61.6, 64.4), rng.uniform(-8.5, 80)), .20, .48, 1.5); bed(16, lambda: (rng.uniform(51.5, 60), rng.uniform(-9, -1.6)), .22, .50, 1.7); bed(34, lambda: (rng.uniform(-6, 39), rng.uniform(11.6, 15.6)), .18, .42, 1.6); bed(22, lambda: (rng.uniform(-14, -2), rng.uniform(17, 41)), .20, .46, 1.9); bed(26, lambda: (rng.uniform(5, 63), rng.uniform(72, 81)), .22, .50, 2.2)
    for x, y, h in PALMS: b.palm(x * F, y * F, float(ground_h(x, y)) * F, h, rng)
    b.object('Blades', M['succulent'], c)
    f = Blades()                                                                                          # palms on the slope and down in the streets
    for _ in range(150):
        x, y = rng.uniform(-900, 1100), rng.uniform(-1300, 500)
        if math.hypot(x - C0[0], y - C0[1]) < 190: continue
        f.palm(x * F, y * F, float(ground_h(x, y)) * F, rng.uniform(8, 17), rng, 2.2, 18)
    f.object('Slope palms', M['succulent'], coll('Slope', coll('Site')))


# ---------------------------------------------------------------- shrubs and trees
TRUNKS = []


def species(M):
    lib = {}; rng = np.random.default_rng(1960)
    def tree(k, name, n, cz, rx, rz, low, hollow, h, D, di, dk, up, cap, br, lf, sz, tw=.3): p, a = colonise(rng, crown(rng, n, cz, rx, rz, low, hollow), trunk(rng, h, D, .08), D, di, dk, up, cap); lib[k] = tree_mesh(name, rng, p, a, br, lf, sz, OVAL, .005, tw)
    tree('sage_1', 'Sagebrush 1', 260, .55, .75, .52, -.95, .0, .08, .12, 1.0, .22, .05, 1800, .025, 6200, .050, .14); tree('sage_2', 'Sagebrush 2', 240, .75, .70, .75, -.95, .05, .1, .13, 1.0, .24, .10, 1800, .03, 6200, .060, .16)
    tree('olive', 'Toyon', 420, 1.9, 1.5, 1.5, -.95, .15, .5, .18, 1.8, .4, .10, 2600, .07, 12000, .085, .25); tree('oak', 'Live oak', 900, 5.6, 4.6, 3.6, -.85, .3, 1.8, .4, 3.6, .85, .08, 4200, .30, 52000, .15, .4)
    return lib


MAT = dict(sage='sage', olive='olive', oak='olive', cypress='cypress')


def keepout(x, y): d, _ = edge(np.array(float(x)), np.array(float(y))); return float(d) <= 1.5 or float(polydist(ROAD, np.array(float(x)), np.array(float(y)))[0]) < 13


def trees(M):
    c = coll('Trees', coll('Site')); lib = species(M); rng = np.random.default_rng(6); pts, i = [], 0
    def add(sp, x, y, s=1., tone=None):
        nonlocal i
        i += 1; w, l = lib[sp]; k = sp.split('_')[0]; z = float(ground_h(x, y)); tone = float(np.clip(rng.normal(.5, .2), 0, 1)) if tone is None else tone; rot = rng.uniform(0, 6.28)
        for me, mat, nm in ((w, M['bark'], 'wood'), (l, M[MAT[k]], 'leaves')): o = link(f'{sp} {i:04d} {nm}', me, mat, c, (x * F, y * F, (z - .15) * F)); o.scale = (s,) * 3; o.rotation_euler = (0, 0, rot); o.color = (tone,) * 3 + (1,)
        pts.append((x, y)); TRUNKS.append((x, y, s))
    def view(x, y): return y < 12 and -45 < x < 100                                                        # nothing tall between the living room and the city
    for sp, x, y, s in (('olive', -30, 46, .9), ('olive', -36, 60, 1.1), ('sage_2', -24.5, 41, 1.0), ('olive', 71, 86, 1.1), ('oak', 80, 92, .7), ('oak', -62, 60, .9), ('oak', 96, 70, .8), ('olive', 68, 40, .7), ('sage_1', 30, 76, .8), ('sage_2', 46, 77, .8), ('sage_1', 14, 77, .7), ('oak', -30, 128, .9), ('oak', 30, 134, 1.), ('olive', 58, 116, 1.3), ('oak', 90, 140, .8)): add(sp, x, y, s)
    def scatter(n, r0, r1, dmin, kinds, sc, test=lambda x, y: True):
        k = 0
        for _ in range(n * 40):
            if k >= n: break
            a, r = rng.uniform(0, 6.283), math.sqrt(rng.uniform(r0 ** 2, r1 ** 2)); x, y = C0[0] + r * math.cos(a), C0[1] + r * math.sin(a)
            if keepout(x, y) or not test(x, y) or min((x - p) ** 2 + (y - q) ** 2 for p, q in pts) < dmin ** 2: continue
            add(str(rng.choice(kinds)), x, y, rng.uniform(*sc)); k += 1
    dens = lambda x, y: vn(np.array(x * .03), np.array(y * .03)) > -.25
    scatter(210, 30, 140, 4.2, ['sage_1', 'sage_2'], (.6, 1.5), dens); scatter(34, 60, 150, 11, ['olive'], (.7, 1.2), lambda x, y: not view(x, y)); scatter(16, 80, 170, 24, ['oak'], (.7, 1.1), lambda x, y: not view(x, y) or y < -90)
    scatter(520, 140, 520, 9, ['sage_1', 'sage_2', 'olive'], (1., 2.6), dens); scatter(260, 170, 1500, 26, ['oak', 'olive', 'oak'], (.8, 1.7)); scatter(1500, 400, 1600, 20, ['oak', 'olive'], (1.2, 2.4), dens); print(i, 'trees and shrubs')


def cover(M):
    c = coll('Undergrowth', coll('Site')); rng = np.random.default_rng(3); k = np.arange(-43, 43, .40); g = np.stack(np.meshgrid(k, k), -1).reshape(-1, 2) + rng.uniform(-.2, .2, (len(k) ** 2, 2)) + [C0[0] * F, C0[1] * F]; x, y = g[:, 0] / F, g[:, 1] / F; a = attrs(x, y); d, _ = edge(x, y)
    s = a['straw'] > rng.uniform(.25, .9, len(g)); s &= d > 1.2; g = g[s]; n = carpet('Dry grass', g, rng.uniform(.5, 1.15, len(g)), [(grass_patch(f'Dry patch {j}', rng, 420, .30), M['dry']) for j in range(4)], c, rng, ground_h, 1.9); print(n, 'patches of dry grass')


# ---------------------------------------------------------------- houses on the slope
def slope_houses(M):
    c = coll('Slope', coll('Site')); rng = np.random.default_rng(31); W, R, D = [], [], []; pts = []
    def house(x, y, w, d, h, z=None):
        z = float(np.max(ground_h(np.array([x - w / 2, x + w / 2, x]), np.array([y + d / 2, y + d / 2, y])))) if z is None else z; W.append((x - w / 2, x + w / 2, y - d / 2, y + d / 2, z - 30, z + h)); R.append((x - w / 2 - 1.2, x + w / 2 + 1.2, y - d / 2 - 1.2, y + d / 2 + 1.2, z + h, z + h + .8))
        for k in range(int(h // 10)): D.append((x - w / 2 + 2, x + w / 2 - 2, y - d / 2 - .12, y - d / 2 - .02, z + 2 + k * 10, z + 8 + k * 10)); D.append((x - w / 2 - .12, x - w / 2 - .02, y - d / 2 + 3, y + d / 2 - 3, z + 3 + k * 10, z + 8 + k * 10))
        pts.append((x, y))
    house(104, 34, 46, 62, 13, -14.6); hs = coll('Hardscape', coll('Site')); boxes('Neighbour walls', W, M['slope1'], hs); boxes('Neighbour roof', R, M['sloperoof'], hs); boxes('Neighbour windows', D, M['slopeglass'], hs); W.clear(); R.clear(); D.clear(); house(-190, 250, 60, 34, 20); house(-330, 190, 50, 40, 22)
    for _ in range(9000):
        if len(pts) > 330: break
        x, y = rng.uniform(-1500, 1550), rng.uniform(-1250, 1100); r = math.hypot(x - C0[0], y - C0[1])
        if r < 230 or keepout(x, y) or -260 < x < 330 and -520 < y < 60 or min(math.hypot(x - p, y - q) for p, q in pts) < 62: continue
        house(x, y, rng.uniform(34, 64), rng.uniform(26, 44), rng.choice([11, 20, 21, 30], p=[.4, .35, .15, .1]))
    k = rng.random(len(W)) < .3; tone = rng.integers(0, 3, len(W)); [boxes(f'Slope walls {j}', [w for w, q in zip(W, tone) if q == j], M[f'slope{j}'], c) for j in range(3)]; boxes('Slope roofs', [r for r, t in zip(R, k) if not t], M['sloperoof'], c); boxes('Slope tiled roofs', [r for r, t in zip(R, k) if t], M['rooftile'], c); boxes('Slope windows', D, M['slopeglass'], c)


# ---------------------------------------------------------------- the city, in metres from the house
ZM = ZC * F
TOWERS = [(10600, -5700, 95, 700, 90, 300), (-4200, -4700, 34, 420, 60, 170), (2300, -4300, 30, 1500, 35, 110), (5200, -4600, 30, 1300, 30, 100), (-1100, -2900, 12, 500, 25, 60), (3300, -500, 22, 700, 25, 75), (-6500, -5200, 26, 900, 40, 95), (-9800, -8600, 24, 900, 25, 80), (-500, -700, 16, 1300, 20, 60), (-3000, -15800, 22, 1200, 25, 60)]       # downtown, Century City, Miracle Mile, Koreatown, Beverly Center, Hollywood, Westwood, Santa Monica, Sunset Strip, airport


def far_h(x, y):
    """Metres. The flat city slopes to the sea; Baldwin Hills, Palos Verdes, and the hills behind the house."""
    h = ZM - .0052 * np.clip(-y - 400, 0, 16000); blob = lambda cx, cy, rx, ry, z: z * np.exp(-((x - cx) / rx) ** 2 - ((y - cy) / ry) ** 2); h = h + blob(1000, -10200, 2600, 1100, 95) + blob(4500, -39000, 9000, 4200, 430)
    near = region(x / F, y / F) * F; rise = np.maximum(near, ZM) + sm(700, 4000, y) * 160 * (1 + .6 * vn(x / 900, y / 900)); return np.where(y > -430, np.maximum(rise, h), h) + sm(6000, 26000, x) * sm(-3000, 9000, y) * 700 * (1 + .5 * vn(x / 2500, y / 2500))


def sea(x, y): return sm(0, 500, -(x + 11200 + .38 * (y + 9000)) + 240 * vn(x / 1500, y / 1500)) * (y < -3000)


def np_boxes(name, x, y, w, d, z0, h, r, tall, mat, c):
    n = len(x); s = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)]) * .5; V = np.zeros((n, 8, 3))
    for k in range(4): V[:, k] = np.stack([x + s[k, 0] * w, y + s[k, 1] * d, z0], 1); V[:, k + 4] = np.stack([x + s[k, 0] * w, y + s[k, 1] * d, z0 + h], 1)
    q = [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]; t = np.array([u for a in q for u in ((a[0], a[1], a[2]), (a[0], a[2], a[3]))]); T = (np.arange(n)[:, None, None] * 8 + t[None]).reshape(-1, 3); me = mesh_np(name, V.reshape(-1, 3), T, np.repeat(r, 10)); me.attributes.new('tall', 'FLOAT', 'FACE').data.foreach_set('value', np.repeat(tall, 10).astype(np.float32)); smooth(me, False); return link(name, me, mat, c)


def city(M):
    c = coll('City', coll('Site')); rng = np.random.default_rng(90069); R = np.concatenate([np.geomspace(330, 3000, 90), np.geomspace(3100, 90000, 120)]); A = np.linspace(0, 2 * np.pi, 900, endpoint=False); X, Y = R[:, None] * np.cos(A) + 6.7, R[:, None] * np.sin(A) + 9.8; Z = far_h(X, Y) - 2.; V = np.stack([X, Y, Z], -1).reshape(-1, 3); n = len(A); I = np.arange(len(R) * n).reshape(len(R), n); J = np.roll(I, -1, 1); T = np.concatenate([np.stack([I[:-1], I[1:], J[1:]], -1).reshape(-1, 3), np.stack([I[:-1], J[1:], J[:-1]], -1).reshape(-1, 3)])
    me = mesh_np('City ground', V, T); x, y = V[:, 0], V[:, 1]; hill = np.clip((V[:, 2] - (ZM - .0052 * np.clip(-y - 400, 0, 16000)) + 2) / 14, 0, 1); me.attributes.new('hill', 'FLOAT', 'POINT').data.foreach_set('value', hill.astype(np.float32)); me.attributes.new('sea', 'FLOAT', 'POINT').data.foreach_set('value', sea(x, y).astype(np.float32)); smooth(me); link('City ground', me, M['cityground'], c)
    ok = lambda x, y: ((y < -430) | ((np.hypot(x, y) > 345) & (far_h(x, y) < ZM + 10))) & (sea(x, y) < .1) & (np.abs(np.arctan2(x, -y)) < math.radians(112))
    # houses, 7 to a side of each block; then larger and larger boxes with distance
    P = []
    def block(x0, x1, y0, y1, sx, sy, size, hmin, hmax, keep):
        gx, gy = np.meshgrid(np.arange(x0, x1, sx), np.arange(y0, y1, sy), indexing='ij'); gx, gy = gx.ravel(), gy.ravel(); gx = gx + rng.uniform(-.12, .12, len(gx)) * sx; gy = gy + rng.uniform(-.12, .12, len(gy)) * sy; ux, uy = (gx + 50) % 100 - 50, (gy + 100) % 200 - 100; s = (np.abs(ux) > size / 2 + 9) & (np.abs(uy) > size / 2 + 9) & ok(gx, gy) & (rng.random(len(gx)) < keep); gx, gy = gx[s], gy[s]; m = len(gx)
        P.append((gx, gy, size * rng.uniform(.7, 1.25, m), size * rng.uniform(.7, 1.3, m), rng.uniform(hmin, hmax, m) * np.where(rng.random(m) < .12, 2.1, 1)))
    block(-3000, 3000, -2700, 600, 23, 17.5, 12.5, 4, 8, .92); block(-8000, 8000, -6000, -2700, 33, 27, 18, 4, 9, .80); block(-14000, 16000, -13000, -6000, 70, 62, 34, 4, 10, .62); block(-14000, 26000, -30000, -13000, 190, 170, 80, 5, 12, .5)
    b = np.arange(-8000, 9000, 26.); BX, BY = [], []                                                       # shops and offices along the boulevards
    for k in range(-10, 12):
        for o in (-33, 33): BX.append(b); BY.append(np.full(len(b), -800. * k + o)); BX.append(np.full(len(b), 800. * k + o)); BY.append(b - 1500)
    bx, by = np.concatenate(BX), np.concatenate(BY); s = ok(bx, by) & (np.hypot(bx, by) < 9000) & (rng.random(len(bx)) < .8); bx, by = bx[s], by[s]; m = len(bx); P.append((bx, by, rng.uniform(17, 25, m), rng.uniform(17, 25, m), 4.5 + 18 * rng.random(m) ** 6))
    a = rng.uniform(0, 2 * np.pi, 9000); r = np.sqrt(rng.uniform(540 ** 2, 5200 ** 2, 9000)); hx, hy = r * np.cos(a), r * np.sin(a); hz = far_h(hx, hy); s = (hz > ZM + 12) & (hy > -900) & (rng.random(9000) < .45 * (.4 + .6 * (vn(hx / 160, hy / 160) > 0))); hx, hy = hx[s], hy[s]; m = len(hx); P.append((hx, hy, rng.uniform(11, 24, m), rng.uniform(9, 16, m), rng.uniform(3, 9, m)))        # houses on the hills
    tall = [np.zeros(sum(len(p[0]) for p in P))]
    for x0, y0, n_, sp, h0, h1 in TOWERS: a = rng.normal(0, 1, (n_, 2)) * [sp * (1.6 if sp > 1000 else .5), sp * (.16 if sp > 1000 else .45)]; h = h0 * .5 + (h1 - h0 * .5) * rng.random(n_) ** 1.8; P.append((x0 + a[:, 0], y0 + a[:, 1], rng.uniform(26, 52, n_), rng.uniform(26, 52, n_), h)); tall.append(np.ones(n_))
    x, y, w, d, h = (np.concatenate(q) for q in zip(*P)); np_boxes('City buildings', x, y, w, d, far_h(x, y) - 4, h + 4, rng.random(len(x)), np.concatenate(tall), M['city'], c); print(len(x), 'city buildings')
    # trees: low-poly balls
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1); iv = np.array([v.co[:] for v in bm.verts]); it = np.array([[v.index for v in f.verts] for f in bm.faces]); bm.free(); Q = []
    for n_, r0, r1, s0, s1 in ((26000, 430, 2600, 2.6, 6.), (30000, 2600, 6500, 4., 9.), (16000, 6500, 14000, 8., 18.)): a = rng.uniform(-1.9, 1.9, n_); r = np.sqrt(rng.uniform(r0 ** 2, r1 ** 2, n_)); px, py = r * np.sin(a), -r * np.cos(a); q = ok(px, py) & (np.abs((px + 50) % 100 - 50) > 9) & (np.abs((py + 100) % 200 - 100) > 9) & (np.abs((px + 400) % 800 - 400) > 20) & (np.abs((py + 400) % 800 - 400) > 20); Q.append(np.stack([px[q], py[q], rng.uniform(s0, s1, q.sum())], 1))
    a = rng.uniform(0, 2 * np.pi, 130000); r = np.sqrt(rng.uniform(520 ** 2, 5200 ** 2, 130000)); px, py = r * np.cos(a), r * np.sin(a); q = (far_h(px, py) > ZM + 8) & (py > -900) & (vn(px / 110, py / 110) + .5 * vn(px / 37, py / 37) > -.1); Q.append(np.stack([px[q], py[q], rng.uniform(1.8, 4.8, q.sum())], 1))
    Q = np.concatenate(Q); n_ = len(Q); v = iv[None] * (Q[:, 2:3, None] * rng.uniform(.75, 1.25, (n_, 1, 3))); v[..., 0] += Q[:, :1]; v[..., 1] += Q[:, 1:2]; v[..., 2] += (far_h(Q[:, 0], Q[:, 1]) + Q[:, 2] * .9)[:, None]; link('City trees', mesh_np('City trees', v.reshape(-1, 3), (np.arange(n_)[:, None, None] * len(iv) + it[None]).reshape(-1, 3), np.repeat(rng.random(n_), len(it))), M['citytrees'], c); print(n_, 'city trees')
    lights(M, c, rng, ok, (x, y, h))


def lights(M, c, rng, ok, B):
    """Night: one small square turned to the house per lamp, drawn about as wide as a pixel at any distance."""
    X, Y, E, K = [], [], [], []
    def row(x, y, e, kind, reach, keep=1.): r = np.hypot(x, y); s = ok(x, y) & (r < reach) & (rng.random(len(x)) < keep); n = int(s.sum()); X.append(x[s]); Y.append(y[s]); E.append(e * rng.lognormal(0, .45, n)); K.append(np.full(n, kind))
    for k in range(-45, 46):                                                                               # residential streets, then boulevards
        t = np.arange(-9000, -430, 58.); row(np.full(len(t), k * 100. + 7), t + rng.uniform(-6, 6, len(t)), .30, 0, 6200, .8)
        u = np.arange(-6000, 6000, 62.); row(u, np.full(len(u), k * 200. - 7), .28, 0, 6200, .75)
    for k in range(-32, 34):
        t = np.arange(-30000, -430, 34.)
        for o in (-13, 13): row(np.full(len(t), k * 800. + o), t + rng.uniform(-4, 4, len(t)), 1.15, 0, 9000); row(np.full(len(t), k * 800. + o), t, 1.7, 0, 24000, .16)
        u = np.arange(-24000, 26000, 34.)
        for o in (-13, 13): row(u, np.full(len(u), k * 800. + o), 1.05, 0, 9000); row(u, np.full(len(u), k * 800. + o), 1.6, 0, 24000, .14)
        row(np.full(len(t), k * 800. - 4), t + rng.uniform(-15, 15, len(t)), .9, 1, 9000, .35); row(np.full(len(t), k * 800. + 4), t + rng.uniform(-15, 15, len(t)), .55, 2, 9000, .30)      # headlamps and tail lamps
    x, y, h = B; s = rng.random(len(x)) < .55; row(x[s], y[s], .22, 1, 20000); s = h > 14; q = np.repeat(np.where(s)[0], 5); row(x[q] + rng.uniform(-12, 12, len(q)), y[q] + rng.uniform(-12, 12, len(q)), .6, 3, 20000)
    x, y, e, k = map(np.concatenate, (X, Y, E, K)); n = len(x); r = np.hypot(x, y); z = far_h(x, y) + np.where(np.abs(e) > .85, 11, 7); s = np.maximum(.00028 * r, .16); d = np.stack([x, y, z], 1); d /= np.linalg.norm(d, axis=1)[:, None]; a = np.cross(d, [0, 0, 1.]); a /= np.linalg.norm(a, axis=1)[:, None]; b = np.cross(a, d); P = np.stack([x, y, z], 1)
    V = np.stack([P + s[:, None] * (u * a + v * b) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 1).reshape(-1, 3); T = (np.arange(n)[:, None, None] * 4 + np.array([[(0, 1, 2), (0, 2, 3)]])).reshape(-1, 3); me = mesh_np('City lights', V, T)
    col = np.array([(1., .47, .15), (1., .82, .58), (1., .10, .05), (.90, .90, 1.)])[k.astype(int)]; j = (k == 0) & (rng.random(n) < .22); col[j] = (1., .86, .64); j = rng.random(n) < .012; col[j] = np.array([(.2, .5, 1.), (.2, 1., .5), (1., .2, .5)])[rng.integers(0, 3, int(j.sum()))]
    e = e * np.exp(-r / 12000) * np.clip(1200 / r, .02, 1.6) ** .6; at = me.color_attributes.new('tint', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.repeat(np.column_stack([col * e[:, None], np.ones(n)]), 4, 0).astype(np.float32).ravel()); link('City lights', me, M['citylights'], c); print(n, 'city lights')


def cameras():
    camera('1 Pool', (-7, 27.5, 5.2), (46, 17, 3.2), 21, .02); camera('2 Night corner', (32.3, 8.6, 5.0), (52, -7.5, 4.4), 22, .10); camera('3 Living room', (45.2, 13.6, 5.2), (54, -2, 4.2), 18, .03); camera('4 Kitchen', (43.6, 44.2, 5.2), (53, 34, 3.6), 17, .02)
    camera('5 Dusk', (-7, 27.5, 5.2), (46, 17, 3.2), 21, .02); camera('6 Street', (-30, 93, 5.5), (12, 66, 4.2), 24, .02); camera('7 Entry', (-6, 47, 5.2), (40, 40, 3.2), 19, .03); camera('8 Master', (22, 66.5, 5.0), (33, 45, 3.6), 17, .02)
    camera('9 Aerial', (-95, -75, 62), (34, 30, 0), 34); camera('10 Dusk living', (43.2, 27.5, 5.2), (52, 4, 4.6), 19, .03); camera('11 Hearth', (43.8, 4.0, 5.0), (52, 22, 4.4), 18, .03); camera('12 Plan', (20, 32, 400), (20, 32.1, 0), 110); camera('13 City', (50, -9, 5.4), (48, -400, -75), 24); camera('14 City night', (50, -9, 5.4), (150, -400, -50), 40)
    for o in bpy.data.objects:
        if o.type == 'CAMERA': o.data.clip_end = 150000.
    bpy.context.scene.camera = bpy.data.objects['1 Pool']


def light_viewport():
    for o in coll('Undergrowth', coll('Site')).objects: o.hide_viewport = True
    for o in coll('Trees', coll('Site')).objects: o.hide_viewport = math.hypot(o.location.x - 6.7, o.location.y - 9.8) > 40 or o.name.endswith('leaves')
