"""Garden of the Suteki House: two lawns held by a stone wall, planted banks, the dry stream, firs and maples around. Feet in, metres out."""
from common import *
from parts import plate
from terrain import *

CREEK = [(-420, 230), (-160, 178), (-60, 152), (0, 131), (38, 113), (74, 88), (104, 59), (134, 30), (190, -2), (300, -50), (520, -120)]       # middle of the stream, west to south-east
VIEW = (83, 121)                                                                                          # classic view from the far bank
WX, WY = 50.0, 37.6                                                                                       # stone wall between the two lawns


def stream(x, y):
    d, s, side = polydist(CREEK, x, y); w = 1.6 * vn(x * .06 + 3, y * .06) + .7 * vn(x * .19, y * .19 + 7); return (d + w * sm(2, 9, d)) * np.where(side == 0, 1, side), s       # + on the house side


def ground_h(x, y):
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); sd, s = stream(x, y)
    west = np.interp(y, [-260, 0, 30, 54, 90, 150, 300], [3.4, 2.5, 2.3, -.7, -1.5, -3, -5]); south = np.interp(x, [-300, 0, 20, 31, 35, 67, 73, 100, 200, 500], [3.4, 2.5, 1.5, -1.6, -3.15, -3.15, -4.5, -5.0, -8, -14])
    up = sm(WX + .5, WX - .3, x) * sm(WY - .5, WY + .3, y); gard = -5.0 + 2.6 * up; gard = gard + sm(100, 300, x) * -5
    k = sm(3, -5, x) * sm(24, 34, y) + sm(24, 34, y) * 0; h = gard * (1 - k) + west * k
    q = sm(26, 8, y); h = h * (1 - q) + south * q; r = sm(1.5, -2.5, x) * q; h = h * (1 - r) + west * r
    c = sm(-.1, -1.2, x) * sm(38, 31, y); h = h * (1 - c) + west * c                                          # the front lawn is level up to the wall of the entry court
    c = sm(0, .3, x) * sm(8.6, 8.2, x) * sm(12, 12.8, y) * sm(34, 33, y); h = h * (1 - c) + np.interp(y, [12.7, 20.5, 33], [1.7, -.45, -.45]) * c   # and the court is filled beside its steps
    # below the house, and the sunken entry court
    lo = np.where((x > 22) & (x < 95) & (y > .2) & (y < 31), -6.2, 99.); lo = np.minimum(lo, np.where((x > .2) & (x < 32.6) & (y > 32) & (y < 80), -3.4, 99.)); lo = np.minimum(lo, np.where((x > np.where(y > 12, 8.4, 6)) & (x < 22.5) & (y > .2) & (y < 33), -1.4, 99.)); lo = np.minimum(lo, np.where((x > -.55) & (x < 6.1) & (y > 12.6) & (y < 33), -.9, 99.))
    h = np.minimum(h, lo)
    bed = np.interp(s, [0, 420, 560, 700, 1000], [-6, -9.4, -11.2, -13.5, -22]); a = np.abs(sd)
    house = bed + .25 * vn(x * .3, y * .3) + np.maximum(a - 4.5, 0) * .46; h = np.where(sd > 0, h - np.maximum(h - house, 0), 0) + 0 * h
    wild = 1.5 * np.sin(x * .031 + 1.1) * np.cos(y * .027) + .5 * vn(x * .08, y * .08)
    far = bed + 5.2 * sm(3.5, 21, a) + np.maximum(a - 18, 0) * .035 + 34 * sm(120, 620, a) + wild * sm(12, 60, a) + .22 * vn(x * .35, y * .35)
    h = np.where(sd > 0, h, far); d = np.hypot(x - 45, y - 40)
    return h + (.10 * vn(x * .16, y * .16)) * sm(4, 14, a) + (wild + 18 * sm(260, 900, d)) * sm(130, 240, d) * (sd > 0) + 45 * sm(480, 900, d)


def footprint(x, y, m=0.0):
    B = lambda a, b, c, d: (x > a - m) & (x < b + m) & (y > c - m) & (y < d + m)
    return B(-.5, 41, 28, 81) | B(5, 95, -1, 32) | B(41, 97, 28, 36) | B(-25, 6, 6.5, 13) | B(-1, 9, 12, 33) | B(33, 68, -80, 1) | B(WX - 1, WX + 1.2, WY - 1, 82) | B(41, WX, WY - 1, WY + 1)


def lawn(x, y):
    """1 on the mown grass."""
    sd, _ = stream(x, y); e = .8 * vn(x * .25, y * .25)
    a = sm(41, 42, x) * sm(WX - .6, WX - 1.2, x) * sm(WY + .8, WY + 1.6, y) * sm(80, 76, y + e); b = sm(WX + 2.2, WX + 3.4, x) * sm(37.2, 38.2, y) * sm(17 + 3 * np.sin(x * .09), 19 + 3 * np.sin(x * .09), sd) * sm(93, 89, x + 2 * e); b = np.maximum(b, sm(45, 46, x) * sm(WY - .9, WY - 1.0, y) * sm(36, 36.6, y) * 0)
    w = sm(-7, -8.5, x + 2.2 * np.sin(y * .10) + e) * sm(14, 18, sd); s = sm(-5, -7, y + 1.5 * np.sin(x * .13) + e) * sm(97, 92, x) * (1 - sm(31.5, 33, x) * sm(69.5, 68, x)) * (sd > 14)
    return np.maximum(np.maximum(a, b), np.maximum(w, s)) * (1 - sm(5.6, 6.6, y) * sm(13.6, 13, y) * sm(-25, -24, x) * sm(8, 6, x))


def attrs(x, y):
    sd, _ = stream(x, y); d = np.hypot(x - 45, y - 40)
    g = np.maximum(sm(-3.2, -2.6, x) * sm(.6, 0, x) * sm(12, 13, y) * sm(82, 80, y), sm(-3.4, -2.8, y) * sm(.8, .2, y) * sm(-1, 0, x) * sm(33, 32, x)); g = np.maximum(g, sm(-.5, .5, x) * sm(6.4, 5.8, x) * sm(-1, 0, y) * sm(7.2, 6.8, y)); g = np.maximum(g, .8 * sm(7, 4.5, np.abs(sd)))
    return dict(lawn=lawn(x, y) * (1 - sm(150, 220, d)), gravel=g, wild=np.maximum(sm(-13, -30, sd + 4 * vn(x * .07, y * .07)), sm(120, 190, d)))


def ground(M):
    c = coll('Ground', coll('Site')); a = np.linspace(-1, 1, 900); g = np.sign(a) * (np.abs(a) * .16 + np.abs(a) ** 3.4 * .84); X, Y = np.meshgrid(47 + g * 1000, 45 + g * 1000, indexing='ij'); n = len(a)
    V = np.stack([X, Y, ground_h(X, Y)], -1).reshape(-1, 3); I = np.arange(n * n).reshape(n, n); q = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4)
    me = mesh_np('Ground', V * F, np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]))
    for k, v in attrs(V[:, 0], V[:, 1]).items(): me.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', v.astype(np.float32))
    smooth(me); link('Ground', me, M['ground'], c)
    h = coll('Hardscape', coll('Site')); w = M['wall']
    boxes('Garden wall', [(WX - .6, WX + .6, WY + .1, 47.0, -5.8, -2.0), (WX - .6, WX + .6, 50.6, 79, -5.8, -2.0), (42.0, WX + .6, WY - .6, WY + .6, -5.8, -2.02)], w, h, .05)
    boxes('Court wall', [(-1.2, -.5, 12.7, 33.4, -1.2, 2.75), (-.6, .1, 32.7, 33.4, -1.2, 1.6)], M['concrete'], h, .02); plate('Driveway', [(33.6, 67.6, -97, -.1)], [], -3.6, -3.08, M['concrete'], h, .01); plate('Driveway far', [(33.6, 67.6, -130, -97)], [], -3.6, -3.08, M['concrete'], h)
    boxes('Stepping stones', [(x - 1.1, x + 1.1, y - .8, y + .8, float(ground_h(x, y)) - .3, float(ground_h(x, y)) + .14) for x, y in ((16.5, -4.4), (20, -5), (23.5, -4.6), (27, -5.2), (19.2, 84.6), (20.6, 88), (23.6, 91), (27.5, 93.6), (32, 95), (99.8, 27.7), (102.6, 29.8), (104.6, 33))], w, h, .05)


ROCKS = []


def rocks(M):
    c = coll('Rocks', coll('Site')); lib = [rock_mesh(f'Rock {k+1}', k * 1.37 + .5, 4 if k < 6 else 3, .72 if k % 2 else .55) for k in range(10)]; rng = np.random.default_rng(39)
    def put(x, y, s, sink=.35, k=None):
        gz = float(ground_h(x, y)); me = lib[int(rng.integers(0, 6) if s > .8 else rng.integers(6, 10)) if k is None else k]; o = link(f'Boulder {len(ROCKS):04d}', me, M['rock'], c, (x * F, y * F, (gz + s * (.45 - sink)) * F))
        o.scale = (s * F * rng.uniform(.9, 1.4), s * F * rng.uniform(.75, 1.1), s * F * rng.uniform(.8, 1.15)); o.rotation_euler = (rng.normal(0, .16), rng.normal(0, .16), rng.uniform(0, 6.28)); ROCKS.append((x, y, gz, s))
    put(50.2, 48.8, 2.6, .30, 0); put(41.6, 37.4, 1.5, .4)
    P = np.array(CREEK, float); seg = np.hypot(*np.diff(P, axis=0).T); cum = np.r_[0, np.cumsum(seg)]; at = lambda s: np.array([np.interp(s, cum, P[:, 0]), np.interp(s, cum, P[:, 1])])
    s0, s1 = float(polydist(CREEK, np.array(-75.), np.array(150.))[1]), float(polydist(CREEK, np.array(175.), np.array(10.))[1])
    def across(s, d): t = at(s + 2) - at(s - 2); t /= np.hypot(*t); return at(s) + d * np.array([t[1], -t[0]])
    for _ in range(2100): p = across(rng.uniform(s0, s1), rng.normal(0, 2.6)); put(*p, float(np.clip(rng.lognormal(-.75, .45), .22, 1.5)), .30)          # pale stones of the bed
    for _ in range(120): p = across(rng.uniform(s0, s1), rng.choice([-1, 1]) * rng.uniform(5, 8.5)); put(*p, float(np.clip(rng.lognormal(.25, .4), .7, 2.6)), .38)      # edges
    for _ in range(46):                                                                                    # row of boulders that carries the planted bank
        p = across(rng.uniform(s0 + 55, s1 - 40), rng.uniform(12, 15))
        if not footprint(np.array(p[0]), np.array(p[1]), 1): put(*p, float(np.clip(rng.lognormal(.6, .35), 1, 3)), .36)
    for x, y, s in ((-4.6, 24, 1.3), (-5.6, 21, .9), (-5.2, 40, 1.5), (-7, 44, 1.0), (43, 84, 1.8), (46, 82, 1.2), (99, 38, 1.6), (101, 35, 1.1), (3, -5, 1.2), (6.5, -6, .8)): put(x, y, s, .4)
    print(len(ROCKS), 'rocks')


# ---------------------------------------------------------------- plants

TRUNKS = []


def species(M):
    lib = {}; rng = np.random.default_rng(2017)
    def tree(k, name, n, cz, rx, rz, low, hollow, h, D, di, dk, up, cap, br, lf, sz, tw=.3): p, a = colonise(rng, crown(rng, n, cz, rx, rz, low, hollow), trunk(rng, h, D, .08), D, di, dk, up, cap); lib[k] = tree_mesh(name, rng, p, a, br, lf, sz, OVAL, .005, tw)
    tree('maple_1', 'Vine maple 1', 380, 2.7, 1.9, 1.35, -.8, .15, .7, .2, 2.0, .42, .10, 2600, .055, 11000, .085); tree('maple_2', 'Vine maple 2', 300, 2.3, 1.45, 1.35, -.9, .1, .5, .2, 1.8, .4, .14, 2400, .045, 8500, .08)
    tree('young', 'Young maple', 200, 1.5, .62, 1.25, -.95, .0, .4, .16, 1.4, .32, .30, 1800, .022, 3600, .075, .22)
    tree('bush', 'Shrub', 240, .42, .5, .42, -.95, .0, .08, .10, .9, .19, .05, 1800, .02, 4200, .052, .12)
    tree('oak', 'White oak', 1300, 11.5, 7.2, 6.0, -.8, .3, 4.2, .5, 4.5, 1.0, .10, 5200, .42, 80000, .20, .5); tree('broad', 'Bigleaf maple', 1000, 9.5, 4.6, 6.2, -.9, .25, 3.0, .45, 4.0, .95, .15, 4200, .22, 62000, .22, .5)
    lib['fir_1'] = conifer('Douglas fir 1', rng, 26, 4.4); lib['fir_2'] = conifer('Douglas fir 2', rng, 21, 3.9); lib['sequoia'] = conifer('Giant sequoia', rng, 30, 4.8, .03, .42, .40, .72); return lib


MAT = dict(maple='maple', young='maple', bush='bush', oak='maple', broad='bush', fir='fir', sequoia='fir')


def seen(x, y):
    """Keep the classic view across the stream open."""
    dx, dy = x - VIEW[0], y - VIEW[1]; r = np.hypot(dx, dy); a = np.degrees(np.arctan2(dy, dx)) % 360; return (r < 120) & (a > 188) & (a < 292)


def trees(M):
    c = coll('Trees', coll('Site')); lib = species(M); rng = np.random.default_rng(11); pts = []; i = 0
    def add(sp, x, y, s=1.0, tone=None, red=False):
        nonlocal i
        i += 1; w, l = lib[sp]; k = sp.split('_')[0]; z = float(ground_h(x, y)); tone = float(np.clip(rng.normal(.46, .17), 0, .93)) if tone is None else tone; rot = rng.uniform(0, 6.28); lm = M['redmaple'] if red else M[MAT[k]]
        for me, mat, nm in ((w, M['bark'], 'wood'), (l, lm, 'red leaves' if red else 'leaves')): o = link(f'{sp} {i:03d} {nm}', me if not red or nm == 'wood' else redmesh(me, lm), mat, c, (x * F, y * F, (z - .08) * F)); o.scale = (s, s, s * (1 + .06 * math.sin(i * 2.3))); o.rotation_euler = (0, 0, rot); o.color = (tone,) * 3 + (1,)
        pts.append((x, y)); TRUNKS.append((x, y, dict(oak=1.6, broad=1.1, fir=1.3, sequoia=1.8, maple=.4).get(k, .2) * s))
    def redmesh(me, m):
        n = me.name + ' red'
        if n not in bpy.data.meshes: q = me.copy(); q.name = n; q.materials.clear(); q.materials.append(m)
        return bpy.data.meshes[n]
    for sp, x, y, s, red in [('maple_1', 60, 60, 1.05, 0), ('maple_2', 78, 41.5, .95, 1), ('maple_2', 96, 45, .9, 1), ('maple_1', 14, 91, 1.0, 1), ('maple_2', 24, 97, 1.0, 0), ('maple_1', -9, 88, 1.1, 0), ('maple_2', 45, 79.5, 1.1, 0), ('maple_1', 103, 24, 1.15, 0), ('maple_2', 101, 2, 1.1, 0), ('maple_1', 14, -9, 1.1, 0), ('maple_2', -9, 1, 1.0, 1), ('maple_2', -12, 39, .8, 0), ('maple_1', -14, 60, 1.2, 0),
                           ('oak', 112, 118, 1.0, 0), ('oak', 128, -28, 1.0, 0), ('sequoia', 62, -62, 1.0, 0), ('fir_1', -48, 96, 1.0, 0), ('broad', 152, 66, 1.0, 0), ('fir_2', 146, 92, 1.0, 0), ('broad', -30, 176, 1.0, 0), ('fir_1', 22, 178, 1.05, 0), ('broad', 60, 176, 1.0, 0), ('fir_2', 96, 168, 1.1, 0), ('fir_1', 178, 20, 1.1, 0)]: add(sp, x, y, s, None, bool(red))
    def scatter(n, box, dmin, kinds, sc, test=None):
        k = 0
        for _ in range(n * 40):
            if k >= n: break
            x, y = rng.uniform(*box[:2]), rng.uniform(*box[2:]); a = (np.array(x), np.array(y))
            big = kinds[0] not in ('bush', 'young')
            if footprint(*a, 9 if big else 1.3) or float(lawn(*a)) > .05 and np.hypot(x - 45, y - 40) < 160 or abs(float(stream(*a)[0])) < (16 if big else 7): continue
            if seen(*a) and (big or np.hypot(x - VIEW[0], y - VIEW[1]) < 62 or kinds[0] == 'young' or rng.random() < .55) or np.hypot(x - VIEW[0], y - VIEW[1]) < (16 if big else 6) or test and not test(x, y): continue
            if min((x - p) ** 2 + (y - q) ** 2 for p, q in pts) < dmin ** 2: continue
            add(str(rng.choice(kinds)), x, y, rng.uniform(*sc)); k += 1
        return k
    far = lambda r: lambda x, y: np.hypot(x - 45, y - 40) > r; FOREST = ['fir_1', 'fir_2', 'fir_1', 'broad', 'oak']; side = lambda x, y: float(stream(np.array(x), np.array(y))[0]) < -18
    n = scatter(120, (-260, 420, -120, 380), 15, FOREST, (.8, 1.25), lambda x, y: side(x, y) and far(118)(x, y)); n += scatter(150, (-560, 640, -500, 600), 24, FOREST, (.9, 1.3), far(250)); n += scatter(26, (-250, 300, -260, 60), 26, FOREST, (.8, 1.1), far(135)); n += scatter(170, (-900, 950, -880, 900), 46, FOREST, (1.3, 1.9), far(520))
    n += scatter(95, (-60, 150, -12, 150), 4.2, ['young'], (.75, 1.3), lambda x, y: abs(float(stream(np.array(x), np.array(y))[0])) < 30); n += scatter(430, (-60, 150, -14, 150), 2.4, ['bush'], (.55, 1.5))
    for x in np.arange(57, 96, 3.1): add('bush', x, 36.9 + .3 * math.sin(x), .62)                         # low hedge at the foot of the master veranda
    for y in np.arange(40, 79, 3.7): add('bush', 41.0 + .2 * math.sin(y), y, .55) if not 52 < y < 62 else None
    print(i, 'trees and shrubs')


def cover(M):
    c = coll('Undergrowth', coll('Site')); rng = np.random.default_rng(3)
    def pts(n, r): q = rng.uniform(-1, 1, (n, 2)) * r + [14.3, 13.7]; return q
    k = np.arange(-44, 44, .52); g = np.stack(np.meshgrid(k, k), -1).reshape(-1, 2) + rng.uniform(-.2, .2, (len(k) ** 2, 2)) + [14.3, 13.7]; L = lawn(g[:, 0] / F, g[:, 1] / F); g = g[(L > .6) & ~footprint(g[:, 0] / F, g[:, 1] / F, .25)]; a = carpet('Lawn', g, rng.uniform(.85, 1.25, len(g)), [(grass_patch(f'Lawn patch {k}', rng, 2300, .055), M['grass']) for k in range(3)], c, rng, ground_h)
    g = pts(5200, 42); x, y = g[:, 0] / F, g[:, 1] / F; sd = stream(x, y)[0]; d = np.sin(x * .13 + 1) * np.sin(y * .11) + rng.normal(0, .4, len(g)); k = (lawn(x, y) < .02) & ~footprint(x, y, 1) & (np.abs(sd) > 6.5) & (d > -.25) & (attrs(x, y)['gravel'] < .1); g = g[k]
    b = carpet('Perennials', g, rng.uniform(.6, 1.25, len(g)), [(fern_patch(f'Perennial patch {k}', rng, 4, .16, .38, .062), M['flower']) for k in range(4)], c, rng, ground_h)
    g = pts(30000, 44); x, y = g[:, 0] / F, g[:, 1] / F; g = g[(stream(x, y)[0] < -24)]; w = carpet('Meadow', g, rng.uniform(.9, 1.4, len(g)), [(grass_patch(f'Meadow patch {k}', rng, 900, .20), M['grass']) for k in range(2)], c, rng, ground_h)
    P = []                                                                                               # house plants in the sitting corner
    for x, y, z, r in ((68.6, 30.6, -1.1, .75), (69.6, 29.0, -1.9, .6)): q = rng.normal(0, 1, (220, 3)) * [r * .5, r * .5, .38] + [x, y, z + .7]; P.append(q)
    P = np.concatenate(P); link('House plants', leaf_cloud('House plants', rng, P * F, np.column_stack([rng.normal(0, 1, (len(P), 2)), rng.uniform(.1, 1.2, len(P))]), .13, OVAL, rng.uniform(0, 1, len(P))), M['flower'], c); print(a, 'lawn,', b, 'perennial,', w, 'meadow patches')


def cameras():
    camera('1 Stream', (*VIEW, float(ground_h(*VIEW)) + 6.4), (45, 45, .2), 25, .05); camera('2 Veranda', (38.4, 76, 5.2), (57, 34, 3.4), 22); camera('3 Living room', (12.5, 63.5, 5.2), (33, 58.5, 5.4), 17, .04)
    camera('4 Long hall', (30.5, 25.9, 5.3), (66, 26.6, 0.2), 17, .10); camera('5 Dusk', (*VIEW, float(ground_h(*VIEW)) + 6.4), (45, 45, .2), 25, .05); camera('6 Street', (-17, -14, 7.9), (12, 14, 6.6), 24, .02)
    camera('7 Entry', (20.6, 32.5, 5.2), (9, 26.6, 5.0), 17, .02); camera('8 Garden', (60, 37.2, 1.4), (38, 62, 2.6), 22, .03); camera('9 Aerial', (130, 150, 95), (42, 38, 0), 32); camera('10 Dusk veranda', (38.4, 76, 5.2), (52, 34, 3.8), 20); camera('11 Master', (72.5, 30.2, 1.2), (87, 20, 1.6), 17, .06); camera('12 Plan', (47, 39.9, 400), (47, 40, 0), 120)
    bpy.context.scene.camera = bpy.data.objects['1 Stream']


def light_viewport():
    for o in coll('Undergrowth', coll('Site')).objects: o.hide_viewport = True
    for o in coll('Trees', coll('Site')).objects: o.hide_viewport = math.hypot(o.location.x - 14, o.location.y - 13) > 36 or o.name.endswith('leaves')
