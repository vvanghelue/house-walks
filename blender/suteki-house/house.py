"""Suteki House (Kengo Kuma, Happy Valley, Oregon, 2017). Feet: x along the long wing (plan right = +x), y towards the living room end (plan up = +y), z = 0 on the living room floor.
Plan, levels and roof slopes were read from the plans and sections published by the architect; joinery, furniture and colours were set by eye from photographs."""
from common import *
from parts import *
import random

E, RT = 12.5, 17.75                      # flat underside of the eaves, ridge
MF, UF, GF = -4.0, 6.5, 2.0              # floors: master wing, upper floor, guest room
UC = 5.4                                 # ceiling under the upper floor
EAVE = [(-4.45, 84.4), (41, 84.4), (41, 36.5), (99.1, 36.5), (99.1, -4.4), (-4.45, -4.4)]
R1, R2, R3 = (18.27, 61.7), (18.27, 16.05), (78.65, 16.05)
SKY = (22.0, 31.2, 31.0, 50.6)           # skylight over the outdoor living room

cx = (lambda x: float(np.interp(x, [12.1, 17.1, 21.6], [E, 16.5, 15.4])), (12.1, 17.1))                   # folded ceiling of the foyer, along x
cy = (lambda y: float(np.interp(y, [.3, 16, 20, 28.5], [12.65, 16.3, 16.3, E])), (16, 20))                # ceiling of the long wing, along y
cs = (lambda y: float(np.interp(y, [.3, 16, 20, 32], [12.65, 16.3, 16.3, E])), (16, 20))                  # the same over the study
gab = (lambda x: float(np.interp(x, [.3, 17.5, 32.5], [E, 16.5, E])), (17.5,))                            # end wall of the living room


def rz(p):
    """Top of the roof at (x, y)."""
    x, y = p; e = E + .2; s, t = (RT - e) / 22.73, (RT - e) / 20.45
    a = min((x + 4.45) * s, (41 - x) * s, (84.4 - y) * s); b = min((y + 4.4) * t, (36.5 - y) * t, (99.1 - x) * t, (x + 4.45) * s)
    return e + max(a, b)


def roof(M):
    c = coll('Roof'); up = lambda P: [(*p, rz(p)) for p in P]; P0, P1, P2, P3, P4, P5 = EAVE; x0, x1, y0, y1 = SKY
    v = lambda y: 18.27 + (y - 16.05) * 22.73 / 20.45                                                    # valley between the two wings
    F_ = [[P0, P1, R1], [P1, R1, (18.27, y1), (41, y1)], [(18.27, y1), (18.27, y0), (x0, y0), (x0, y1)], [(41, y1), (x1, y1), (x1, y0), (v(y0), y0), P2], [(18.27, y0), (v(y0), y0), R2], [P2, P3, R3, R2], [P3, P4, R3], [P4, P5, R2, R3], [P5, P0, R1, R2]]
    sheet('Roof', [up(p) for p in F_], M['shingle'], c, 1)
    sheet('Fascia', [[(*a, E - .02), (*b, E - .02), (*b, E + .2), (*a, E + .2)][::-1] for a, b in zip(EAVE, EAVE[1:] + EAVE[:1])], M['frame'], c)
    z = lambda P: [(*p, E) for p in P]
    # boards run along each eave and meet on a mitre
    sheet('Soffit X', [z(p) for p in ([(-4.45, 84.4), (0, 80), (16.6, 80), (16.6, 74.2), (32.5, 74.2), (32.5, 75.9), (41, 84.4)], [(41, 36.5), (33, 28.5), (59.6, 28.5), (59.6, 32), (88.3, 32), (88.3, 24), (94.75, 24), (94.75, 32.15), (99.1, 36.5)], [(99.1, -4.4), (94.75, 0), (0, 0), (-4.45, -4.4)])], M['cedarX'], c, -1)
    sheet('Soffit Y', [z(p) for p in ([(41, 84.4), (32.5, 75.9), (32.5, 51), (31.4, 51), (31.4, 30.2), (33, 30.2), (33, 28.5), (41, 36.5)], [(99.1, 36.5), (94.75, 32.15), (94.75, 0), (99.1, -4.4)], [(-4.45, -4.4), (0, 0), (6, 0), (6, 12.4), (9, 12.4), (9, 32.7), (0, 32.7), (0, 80), (-4.45, 84.4)])], M['cedarY'], c, -1)
    # skylight: glass in the roof plane, cedar slats below it that follow the slope
    sheet('Skylight glass', [up([(x0 - .2, y0 - .2), (x1 + .2, y0 - .2), (x1 + .2, y1 + .2), (x0 - .2, y1 + .2)])], M['glass'], c).location.z = .04
    zs = lambda x: E + (31.4 - x) * .296; it = []
    for y in np.arange(30.5, 50.9, .44): it.append(('y', y - .065, y + .065, [(21.8, zs(21.8)), (31.4, zs(31.4)), (31.4, zs(31.4) + .42), (21.8, zs(21.8) + .42)]))
    solid('Skylight slats', it, M['slat'], c)
    solid('Skylight beams', [('y', 30.2, 51, [(x, zs(x) + .45), (x + .3, zs(x) + .36), (x + .3, zs(x) + 1.0), (x, zs(x) + 1.1)]) for x in (24.8, 28.1)], M['frame'], c)
    solid('Skylight sides', [('y', a, b, [(21.8, zs(21.8) + .4), (31.5, E + .3), (31.5, rz((31.5, 40)) - .03), (21.8, rz((21.8, 40)) - .03)]) for a, b in ((30.2, 31.0), (50.6, 51.1))] + [('y', 31, 50.6, [(31.2, E + .02), (31.6, E + .02), (31.6, rz((31.6, 40)) - .03), (31.2, rz((31.2, 40)) - .03)])], M['ceiling'], c)
    boxes('Flues', [(20.9, 21.9, 71.7, 72.7, 14, 18.6), (73.2, 74.1, 30.3, 31.1, 13.2, 17.4)], M['frame'], c)


def ceilings(M):
    c = coll('Ceilings'); m = M['ceiling']
    A, B, C, D, E_, G, H, K = (.3, 51.5, E), (.3, 80, E), (16.6, 80, E), (16.6, 74.2, E), (32.5, 74.2, E), (32.5, 51.2, E), (17.5, 51.2, 16.5), (17.5, 62, 16.5)
    sheet('Folded ceiling', [[A, H, K], [A, K, B], [B, K, C], [C, K, D], [D, K, E_], [E_, K, H, G]], m, c, -1)
    ex = lambda f, ks, a0, a1, b0, b1: [[(p, b0, f(p)), (q, b0, f(q)), (q, b1, f(q)), (p, b1, f(p))] for p, q in zip([a0, *ks], [*ks, a1])]
    ey = lambda f, ks, a0, a1, b0, b1: [[(b0, p, f(p)), (b1, p, f(p)), (b1, q, f(q)), (b0, q, f(q))] for p, q in zip([a0, *ks], [*ks, a1])]
    sheet('Foyer ceiling', ex(cx[0], cx[1], 9, 21.6, 23, 51.4), m, c, -1)
    sheet('Wing ceiling', ey(cy[0], cy[1], .3, 28.6, 21.6, 59.6) + ey(cs[0], cs[1], .3, 32, 59.6, 70.9) + [[(70.9, .3, 12.65), (74.8, .3, 12.65), (74.8, 16, 16.3), (70.9, 16, 16.3)]], m, c, -1)
    a, b, d, e, f, g = (71.3, 16, 15.9), (71.3, 32, E), (88.3, 32, E), (88.3, 16, E), (74.8, .3, 12.6), (94.6, .3, E)
    sheet('Master ceiling', [[a, b, d], [a, d, e]], m, c, -1); sheet('Family ceiling', [[f, (74.8, 15.7, 16.2), g], [g, (74.8, 15.7, 16.2), (94.6, 15.7, E)], [(88.3, 15.7, E), (94.6, 15.7, E), (94.6, 24, E), (88.3, 24, E)]], m, c, -1)
    sheet('Guest ceiling', [[(6, .2, E - .1), (21.4, .2, E - .1), (21.4, 12.4, E - .1), (6, 12.4, E - .1)]], m, c, -1)
    # light lines along the folds
    def line(P, Q, w=.13):
        P, Q = np.array(P, float), np.array(Q, float); d = Q - P; n = np.array([-d[1], d[0], 0]) / np.hypot(d[0], d[1]) * w; o = np.array([0, 0, -.05]); return [tuple(v) for v in (P + n + o, Q + n + o, Q - n + o, P - n + o)]
    sheet('Light lines', [line((17.5, 51.6, 16.5), K), line(K, (25.8, 68.7, 14.3)), line(K, (8.9, 71.0, 14.5)), line((17.1, 24, 16.5), (17.1, 51, 16.5))], M['led'], c, -1)


def walls(M):
    c = coll('Walls'); W = []; w = lambda *a, **k: W.extend(wall(*a, **k))
    # street side: pantry, cloak room, kitchen, dining
    w('x', .05, .5, 32.7, 80.2, -.6, E, ops=[(53.8, 64.6, 3.25, 5.2)]); w('y', 79.7, 80.15, 8.4, 16.7, -.4, E)
    w('y', 51.2, 51.7, .3, 16.2, 0, gab, ops=[(12.4, 15.6, 0, 7.6)]); w('y', 51.2, 51.7, 16.2, 21.6, 15.35, gab); w('y', 51.2, 51.7, 21.6, 32.5, E, gab)
    w('x', 11.95, 12.4, 32.7, 51.3, 0, 12.55, ops=[(47.0, 49.6, 0, 7.2), (34.4, 37.2, 0, 7.2)]); w('y', 32.55, 33.0, 0, 12.4, -.5, 12.55); w('x', 16.0, 16.45, 41.5, 51.3, 0, cx[0](16.2))
    # foyer
    w('y', 22.6, 23.05, 9, 21.7, 0, cx, ops=[(17.2, 20.8, 0, 8)]); w('x', 21.3, 21.75, 0, 23.05, -.5, cy); w('x', 8.9, 9.3, 12.3, 23, 0, E)
    w('y', 12.2, 12.6, 6, 16.1, GF - .8, E); w('x', 16.0, 16.4, 12.3, 23, 0, E); w('y', 0, .4, 16.2, 21.7, GF - 1.5, E)
    W.append(('x', 21.6, 21.75, [(23, 15.0), (28.6, E), (28.6, 15.4), (23, 15.4)]))
    # long wing, lower level: closed garage and service rooms behind the slat screen
    w('y', 22.55, 23.0, 26.4, 66.9, -4.6, UF - .1); w('x', 26.4, 26.85, 5.8, 23, 0, UF - .1, ops=[(18.2, 21, 0, 7.0)]); w('x', 66.5, 66.95, 15.4, 23, MF, UC + .1); w('y', 15.2, 15.6, 66.5, 74.2, MF, UC + .1, ops=[(71.4, 74.1, MF, 3.4)])
    w('y', 0, .45, 26.4, 94.75, -5.4, cy[0](.3), ops=[(37.6, 45.2, UF + .4, 11.8), (50, 52.4, UF + 2.6, 11.4), (58.4, 65.6, UF + .4, 11.8), (70, 72.4, UF + 2.6, 11.4), (90.6, 92.8, UF + 1.0, 11.6), (85.5, 88.5, 1.6, 4.6)])
    w('y', 0, .45, 21.6, 26.4, -3.6, 5.9)
    w('x', 94.35, 94.8, 0, 15.7, -5.4, E, ops=[(10.6, 14.2, -.6, 4.4)]); w('x', 94.35, 94.8, 15.7, 24.1, -5.4, UF - .1); w('y', 23.7, 24.15, 88.0, 94.8, -5.4, UF - .1); w('x', 88.0, 88.45, 15.9, 24.1, MF, E, ops=[(23.6, 24.0, 9, 9.1)])
    # master bedroom
    w('x', 70.85, 71.3, 16, 32.1, MF, cs, ops=[(23.2, 31.0, MF, 4.5)]); w('y', 15.65, 16.1, 71.2, 88.3, MF, (lambda x: 16.2 - (x - 71.2) * .158, ()), ops=[(71.4, 74.1, MF, 3.4), (85.0, 87.8, MF, 3.4)]); w('y', 31.6, 32.05, 71.2, 80.6, -5.0, E + .02)
    w('x', 81.5, 81.9, .4, 15.7, MF, UC + .1)
    # upper floor
    w('x', 34.0, 34.4, .4, 16, UF, cy, ops=[(1.2, 5.2, UF, UF)]); w('y', 15.6, 16.0, 34.0, 51.0, UF, 16.25); w('y', 15.6, 16.0, 54.8, 67.4, UF, 16.25); w('x', 47.2, 47.6, .4, 15.7, UF, cy, ops=[(11.0, 13.8, UF, 13.6)]); w('x', 54.7, 55.1, .4, 15.7, UF, cy)
    w('y', 10.1, 10.5, 47.4, 54.9, UF, cy[0](10.3)); w('x', 67.1, 67.5, .4, 15.7, UF, cy, ops=[(11.0, 13.8, UF, 13.6)]); w('y', 10.1, 10.5, 67.3, 75.0, UF, cy[0](10.3)); w('x', 74.7, 75.1, .4, 10.5, UF, cy)
    W.append(('x', 59.5, 59.7, [(28.6, E), (32, E), (20, 16.3)]))
    solid('Plaster walls', W, M['plaster'], c)
    solid('Black wall', wall('y', 28.4, 30.2, 21.6, 33.1, -.3, (lambda x: float(np.interp(x, [21.6, 31.4, 33.1], [15.4, E + .02, E + .02])), (31.4,)), ops=[(27.0, 31.6, 1.0, 3.4)]), M['black'], c)
    # carved cedar around the pivot door
    solid('Entry wall', wall('x', 8.95, 9.35, 23, 32.6, -.1, E, ops=[(24.0, 25.4, .1, 9.2), (25.4, 30.4, 0, 9.2), (31.2, 32.4, .1, E - .2)]), M['carved'], c)
    d = box('Pivot door', 0, 4.9, -.14, .14, .06, 9.15, M['carved'], c, .004); d.location = (9.15 * F, 26.6 * F, 4.6 * F); d.rotation_euler = (0, 0, math.radians(118)); me = d.data
    for v in me.vertices: v.co.x += 1.25 * F
    b = box('Door handle', 0, .1, .2, .34, 1.2, 8.2, M['frame'], c, .003); b.location = (9.15 * F, 26.6 * F, 4.6 * F); b.rotation_euler = d.rotation_euler
    for v in b.data.vertices: v.co.x += 3.3 * F; v.co.y += .24 * F
    # outside: vertical cedar boards over every solid wall
    B = [*wall('x', -.1, .08, 32.6, 80.2, -1.2, E, ops=[(53.8, 64.6, 3.25, 5.2)]), *wall('y', 80.1, 80.3, 8.4, 16.75, -.6, E), *wall('y', 32.35, 32.6, -.1, 9, -.3, E), *wall('x', 8.8, 8.95, 12.3, 23, -.2, E), *wall('y', 12.2, 12.3, 6, 9, 0, E),
         *wall('y', -.12, .05, 16.2, 94.9, -5.6, E, ops=[(21.7, 26.4, 5.9, 11.9), (35.0, 54.4, -3.1, 4.8), (55.2, 66.6, -3.1, 4.8), (37.6, 45.2, UF + .4, 11.8), (50, 52.4, UF + 2.6, 11.4), (58.4, 65.6, UF + .4, 11.8), (70, 72.4, UF + 2.6, 11.4), (90.6, 92.8, UF + 1.0, 11.6), (85.5, 88.5, 1.6, 4.6)]),
         *wall('x', 94.75, 94.9, -.1, 24.2, -5.6, E, ops=[(10.6, 14.2, -.6, 4.4), (15.7, 24.1, UF, E)]), *wall('y', 24.1, 24.25, 88.3, 94.9, -5.4, UF), *wall('y', 32.0, 32.2, 71.2, 80.6, -4.6, E)]
    solid('Cedar cladding', B, M['cedarZ'], c)
    boxes('Garage doors', [(35, 54.4, .02, .1, -3.1, 4.8), (55.2, 66.6, .02, .1, -3.1, 4.8)], M['cedarX'], c)
    boxes('Foundations', [(.3, 32.4, 32.8, 79.8, -3.6, -.55), (9, 34, .4, 32.5, -3.4, -.9), (6.3, 21.6, .4, 12.2, -1.5, 1.2), (26.8, 94.4, .5, 23, -6.5, -5), (59.8, 88.2, 22, 31.8, -6.5, -4.6)], M['concrete'], c)


def slats(M):
    """Cedar slats, 1.5 x 3.5 in, in front of walls and windows."""
    c = coll('Slats'); it = []
    def row(ax, at, a0, a1, z0, z1, d=.29, w=.125, p=.32):
        n = int(round((a1 - a0) / p))
        for k in range(n + 1):
            a = a0 + (a1 - a0) * k / n; lo = z0(a) if callable(z0) else z0
            it.append((at, at + d, a - w / 2, a + w / 2, lo, z1) if ax == 'x' else (a - w / 2, a + w / 2, at, at + d, lo, z1))
    row('x', -.5, 32.6, 80.3, -.5, E - .03); row('y', 80.4, 0, 16.6, -.4, E - .03)                       # street side and end of the living wing
    row('x', 5.55, .0, 12.2, GF - .6, E - .03); row('y', -.5, 16.4, 34.4, 0, E - .03); row('y', 32.3, 71.3, 80.5, MF - .3, E - .03); row('y', -.5, 67.2, 94.8, -4.6, E - .03); row('x', 94.95, .2, 24.1, -4.8, UF - .2)
    row('y', 30.3, 24.0, 26.6, 0, 13.6, p=.30)                                                            # strip on the black wall
    step = lambda x: float(-np.ceil(np.clip((x - 41.3) / 13.5, 0, 1) * 8 - 1e-6) * .5) + .12
    row('y', 23.1, 26.6, 59.6, step, UF + 3.1, p=.34); row('y', 23.1, 59.9, 66.7, MF + .12, UC - .02, p=.34)    # the long screen between the hall and the stairs
    boxes('Slats', it, M['slat'], c); print(len(it), 'slats')
    boxes('Slat rails', [(26.5, 59.7, 23.05, 23.1, UF + 2.7, UF + 2.95), (26.5, 59.7, 22.95, 23.1, UF - .95, UF - .05)], M['oak'], c)
    r = random.Random(17); nb = []                                                                         # raised battens on the panel beside the foyer
    for k in range(31):
        z = r.uniform(0, 1.6)
        while z < 15.2:
            h = r.uniform(.7, 1.3); nb.append((16.45, 16.45 + r.uniform(.05, .20), 41.7 + k * .315, 41.7 + k * .315 + .24, z, z + h)); z += h + r.uniform(.5, 2.6)
    boxes('Raised battens', nb, M['slat'], c); boxes('Batten panel', [(16.4, 16.47, 41.5, 51.3, 0, cx[0](16.4))], M['cedarZ'], c)
    boxes('Slat light', [(a, b, 23.36, 23.44, z + .02, z + .07) for a, b, z in [(26.6, 41.3, 0)] + [(41.3 + 1.6875 * k, 41.3 + 1.6875 * (k + 1), -.5 * (k + 1)) for k in range(8)] + [(54.8, 66.7, MF)]], M['led'], c)


def floors(M):
    c = coll('Floors'); o, d = M['oakY'], M['deckY']
    plate('Floor living', [(.4, 16.6, 51, 79.8), (16.4, 32.4, 51, 74.1), (9.2, 21.6, 23, 51.2), (21.4, 41.3, 23.0, 28.5), (21.6, 26.5, 15.9, 23.1)], [(16.0, 16.4, 41.5, 51.2)], 0, 0, o, c)
    plate('Floor master', [(54.8, 59.7, 23, 28.5), (59.6, 88.3, 23, 32), (66.9, 88.2, 15.6, 23.1), (69, 81.6, .4, 15.7)], [], MF, MF, o, c)
    plate('Floor bath', [(81.8, 94.4, .4, 15.8), (88.3, 94.4, 15.6, 23.8)], [(89.1, 93.9, 17.0, 23.2)], MF, MF, M['tile'], c)
    plate('Floor guest', [(6.1, 21.4, .3, 12.3)], [], GF, GF, o, c); plate('Floor guest lobby', [(16.3, 21.4, 12.3, 22.7)], [], 0, 0, o, c)
    plate('Floor upper', [(26.6, 71, 5.8, 23.0), (34.2, 74.9, .4, 16), (59.7, 70.9, 22.9, 31.9), (74.6, 94.4, .4, 15.7), (88.4, 94.4, 15.6, 23.8)], [], UF, UF, o, c)
    plate('Landing floor', [(21.6, 26.5, .4, 5.8)], [], 5.5, 5.5, o, c); plate('Landing floor 2', [(26.5, 34.1, .4, 5.8)], [], 6.0, 6.0, o, c)
    # veranda: the engawa along the garden side
    plate('Deck living', [(32.7, 40, 28.6, 80.4), (16.75, 40, 74.35, 80.4), (21.75, 33, 30.2, 51.0), (33, 41.3, 28.6, 35.4)], [], -.13, 0, d, c)
    plate('Deck master', [(54.8, 59.5, 28.6, 35.4), (54.8, 96.2, 32.15, 35.4), (88.5, 96.2, 24.2, 32.4)], [], MF - .13, MF, d, c)
    plate('Porch', [(-.4, 8.95, 20.5, 32.5)], [], -.5, 0, M['concrete'], c, .01); plate('Path', [(-24, 5.2, 7.0, 12.7)], [], 2.1, 2.5, M['concrete'], c, .01)


def slabs(M):
    c = coll('Structure')
    plate('Upper slab', [(26.5, 71, 5.8, 23.0), (34.2, 75, .4, 16), (59.7, 71, 22.8, 31.95), (74.6, 94.4, .4, 15.7), (88.4, 94.4, 15.6, 23.8)], [], UC, UF - .03, M['ceiling'], c)
    plate('Landing slabs', [(21.7, 26.5, .4, 5.8)], [], 4.6, 5.47, M['ceiling'], c); plate('Landing slab 2', [(26.5, 34.2, .4, 5.8)], [], 5.0, 5.97, M['ceiling'], c); plate('Hall ceiling', [(26.8, 34.2, 5.8, 23)], [], UC - .02, UC, M['ceiling'], c)
    k = M['frame']                                                                                       # dark base of the deck, set back so that the deck floats
    J = [(33.2, 38.9, y, y + .16, -1.0, -.14) for y in np.arange(36, 80, 1.33)]
    boxes('Deck base', [(38.6, 38.9, 35.6, 79.6, -2.2, -.14), (17.5, 38.9, 79.3, 79.6, -2.2, -.14), (33, 38.9, 35.3, 35.6, -2.2, -.14), (55, 95.4, 34.4, 34.7, -5.4, MF - .14), (95.1, 95.4, 24.3, 34.7, -5.4, MF - .14), (41.3, 55, 34.4, 34.7, -5.4, -4.2)], k, c)
    boxes('Deck joists', [(a + 5.4, a + 6.4, y0, y1, z0, z1) for a, _, y0, y1, z0, z1 in J], k, c)
    boxes('Posts', [(x - .17, x + .17, y - .17, y + .17, z, E) for x, y, z in ((36.5, 38.2, -.1), (36.5, 58.6, -.1), (36.5, 79.2, -.1), (94.75, 35.0, MF - .1), (55, 35.0, MF - .1), (75, 35.0, MF - .1), (0, 16, 1), (0, 0, 1))], k, c, .004)
    # stairs
    s = coll('Stairs'); o = M['oakY']
    stair('Hall steps', 'x', 41.3, 54.8, 23.05, 28.45, 0, MF, 8, o, s, solid=True); stair('Deck steps', 'x', 41.3, 54.8, 28.65, 35.2, 0, MF, 8, M['deckY'], s, .2)
    boxes('Deck last step', [(53.05, 54.8, 28.65, 35.2, MF - .2, MF)], M['deckY'], s, .006)                       # level with the lower deck, or the visitor cannot get on the steps
    boxes('Deck step ends', [(41.3 + 1.6875 * k - .06, 41.3 + 1.6875 * (k + 1) + .06, 35.2, 35.2 + (.9 if k % 2 else .25), -.5 * (k + 1) - .2, -.5 * (k + 1)) for k in range(7)], M['deckY'], s)
    stair('Main stair', 'y', 15.95, 5.8, 21.75, 26.4, 0, 5.5, 10, o, s, .3, 'thick'); stair('Stair turn', 'x', 25.5, 26.5, .45, 5.8, 5.5, 6.0, 1, o, s, .3, 'thick'); stair('Stair top', 'y', 5.0, 5.8, 26.6, 34.0, 6.0, UF, 1, o, s, .3, 'thick')
    stair('Guest steps', 'y', 15.8, 12.4, 16.4, 21.3, 0, GF, 4, o, s, .3, 'thick'); stair('Entry steps', 'y', 12.7, 20.5, .1, 5.1, 2.5, 0, 5, M['concrete'], s, solid=True)
    boxes('Garden steps', [(17.2, 21.4, 80.6, 82.6, -1.5, -.75), (17.2, 21.4, 82.5, 84.5, -2.6, -1.55), (96.3, 98.2, 25.5, 30, -5.6, -4.6)], M['wall'], s, .03)
    for x, y in ((40.2, 83.6), (-3.7, 83.6), (-3.7, -3.6), (98.4, 35.7), (98.4, -3.6), (41.4, 37)):       # rain chains
        z0 = {40.2: -2, 98.4: -5, 41.4: -2}.get(x, 1.5); boxes(f'Rain chain {x} {y}', [(x - (.09 if k % 2 else .03), x + (.09 if k % 2 else .03), y - (.03 if k % 2 else .09), y + (.03 if k % 2 else .09), z, z + .28) for k, z in enumerate(np.arange(z0, E - .1, .33))], k_(M), s)


k_ = lambda M: M['frame']


def windows(M):
    c = coll('Glazing'); T = (8.3, .30); Q = (UF - .05, .42)                                             # rails: living room, long wing
    glz('x', 32.55, 51.0, 74.25, 0, E, [56.8, 62.6, 68.4], [T]); glz('y', 74.2, 16.6, 32.6, 0, E, [21.0, 26.8], [T]); glz('x', 16.65, 74.2, 80.1, 0, E, [], [T]); glz('y', 80.0, .4, 8.4, .1, E, [4.4])
    # the south side slides open towards the outdoor living room
    glz('y', 51.0, 27.0, 32.6, 0, E, [], [T]); glz('y', 51.0, 21.6, 27.0, T[0], E); glz('x', 21.65, 30.2, 51.1, 0, 15.35, [35.4, 40.6, 45.8], [T])
    FRAMES.extend([(21.6, 27, 50.85, 51.15, 0, .05), (26.9, 27.1, 50.8, 51.2, 0, T[0]), (21.55, 21.75, 50.8, 51.2, 0, 15.3)])
    glz('x', 0.28, 53.8, 64.6, 3.25, 5.2, [57.4, 61.0])
    # hall, sitting corner, master bedroom, reading nook
    for a, b in ((33.0, 37.2), (37.2, 41.4), (41.4, 45.9), (45.9, 50.4), (50.4, 54.9), (54.9, 59.6)):
        z = max(MF, -.5 * math.ceil(max(0, b - 41.5) / 1.6875)); glz('y', 28.5, a, b, z, E, [], [Q])
    glz('x', 59.6, 28.5, 32.0, MF, E, [], [Q]); glz('y', 32.0, 59.6, 71.1, MF, E, [65.3], [Q]); glz('y', 32.0, 80.6, 88.4, MF, E, [84.5], [Q]); glz('x', 88.35, 24.1, 32.1, MF, E, [28.1], [Q])
    glz('y', 23.95, 88.3, 94.8, UF, E, [91.5]); glz('x', 94.55, 15.7, 24.0, UF, E, [19.8])
    # guest room, entry, landing, bedrooms, bath
    glz('x', 6.05, .1, 12.3, GF, E - .05, [4.2, 8.2]); glz('y', .15, 6.0, 16.2, GF, E - .05, [11.1]); glz('x', 9.15, 31.2, 32.4, .1, E - .2); glz('y', .15, 21.7, 26.4, 5.9, 11.9)
    for a, b, u, v in ((37.6, 45.2, UF + .4, 11.8), (58.4, 65.6, UF + .4, 11.8)): glz('y', .15, a, b, u, v, [(a + b) / 2])
    for a, b, u, v in ((50, 52.4, UF + 2.6, 11.4), (70, 72.4, UF + 2.6, 11.4), (90.6, 92.8, UF + 1, 11.6), (85.5, 88.5, 1.6, 4.6)): glz('y', .15, a, b, u, v)
    glz('x', 94.6, 10.6, 14.2, -.6, 4.4)
    # glass guards: study above the hall, master veranda
    PANES.extend([[(59.75, 23.1, UF), (59.75, 28.4, UF), (59.75, 28.4, UF + 3.3), (59.75, 23.1, UF + 3.3)]] + [[(a + .1, 35.2, MF + .2), (a + 5.2, 35.2, MF + .2), (a + 5.2, 35.2, MF + 3.3), (a + .1, 35.2, MF + 3.3)] for a in np.arange(63.6, 95, 5.4)])
    FRAMES.extend([(a - .05, a + .05, 35.12, 35.28, MF, MF + 3.4) for a in np.arange(63.6, 97, 5.4)]); PANES.append([(82.2, 4.8, MF), (87.4, 4.8, MF), (87.4, 4.8, 3), (82.2, 4.8, 3)])
    window_meshes('Window frames', M['frame'], M['glass'], c)


def furniture(M):
    c = coll('Furniture'); B = lambda n, *a, m='oak', b=.010: box(n, *a, M[m], c, b); soft = lambda n, *a, m='linen', r=.13: round_edges(B(n, *a, m=m, b=0), r, 3); S = lambda n, it, m, b=.005: boxes(n, it, M[m], c, b)
    def turned(name, x, y, prof, m, n=36):
        V = [((x + r * math.cos(2 * math.pi * k / n)) * F, (y + r * math.sin(2 * math.pi * k / n)) * F, z * F) for r, z in prof for k in range(n)]; f = [(j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k) for j in range(len(prof) - 1) for k in range(n)]
        me = bpy.data.meshes.new(name); me.from_pydata(V, [], f + [tuple(range((len(prof) - 1) * n, len(prof) * n))]); smooth(me); return link(name, me, M[m], c)
    def armchair(n, x, y, z, rot, m='white', leg='oak'):
        P = [(-1.25, 1.25, -1.2, 1.1, .75, 1.45), (-1.25, 1.25, .8, 1.25, 1.2, 2.9), (-1.3, -.95, -1.1, 1.1, 1.2, 2.1), (.95, 1.3, -1.1, 1.1, 1.2, 2.1)]; r = math.radians(rot)
        obs = [round_edges(box(f'{n} {i}', *p, M[m], c, 0), .13, 3) for i, p in enumerate(P)] + [boxes(f'{n} legs', [(a - .07, a + .07, b - .07, b + .07, 0, .8) for a in (-1.05, 1.05) for b in (-1, .95)], M[leg], c)]
        for o in obs:
            q = o.location.copy(); o.location = (x * F + q.x * math.cos(r) - q.y * math.sin(r), y * F + q.x * math.sin(r) + q.y * math.cos(r), z * F + q.z); o.rotation_euler = (0, 0, r)
    def seat(n, x0, x1, y0, y1, z, back, m='linen', k=3, h=1.35, d=.75):
        """Sofa block with loose cushions; back: side of the backrest."""
        soft(f'{n} base', x0, x1, y0, y1, z + .35, z + h - .35, m=m); ax = 'x' if back in 'NS' else 'y'
        bb = dict(N=(x0, x1, y1 - d, y1), S=(x0, x1, y0, y0 + d), W=(x0, x0 + d, y0, y1), E=(x1 - d, x1, y0, y1))[back]; soft(f'{n} back', *bb, z + .4, z + 2.6, m=m)
        cu = dict(N=(x0, x1, y0, y1 - d), S=(x0, x1, y0 + d, y1), W=(x0 + d, x1, y0, y1), E=(x0, x1 - d, y0, y1))[back]
        for i in range(k):
            p = lambda a, b, t: a + (b - a) * t; q = (p(cu[0], cu[1], i / k) + .02, p(cu[0], cu[1], (i + 1) / k) - .02, cu[2], cu[3]) if ax == 'x' else (cu[0], cu[1], p(cu[2], cu[3], i / k) + .02, p(cu[2], cu[3], (i + 1) / k) - .02); soft(f'{n} cushion {i}', *q, z + h - .4, z + h, m=m)
    def bed(n, x0, x1, y0, y1, z, m='white'):
        B(f'{n} base', x0 + .3, x1 - .3, y0, y1 - .3, z + .35, z + .95); S(f'{n} light', [(x0 + .45, x1 - .45, y0 + .3, y1 - .45, z + .3, z + .34)], 'led', 0); soft(f'{n} mattress', x0, x1, y0 + .2, y1, z + .95, z + 1.85, m=m); soft(f'{n} cover', x0 - .08, x1 + .08, y0 + 2.4, y1 + .08, z + .85, z + 1.98, m=m, r=.18)
        for i in range(2): w = (x1 - x0) / 2; soft(f'{n} pillow {i}', x0 + w * i + .2, x0 + w * (i + 1) - .2, y0 + .35, y0 + 1.8, z + 1.85, z + 2.4, m='linen', r=.2)
        B(f'{n} headboard', x0 - 1.6, x1 + 1.6, y0 - .12, y0 + .1, z, z + 3.4); S(f'{n} night tables', [(x0 - 1.7, x0 - .2, y0 + .1, y0 + 1.5, z + .9, z + 1.6), (x1 + .2, x1 + 1.7, y0 + .1, y0 + 1.5, z + .9, z + 1.6)], 'oak')
    # living room: glass fireplace, sofas on a rug
    S('Fire base', [(18.4, 25.0, 71.0, 73.3, .25, .95), (18.9, 24.5, 71.3, 73.0, 0, .25), (18.4, 25.0, 71.0, 73.3, 2.75, 3.4)], 'black', .02); cyl('Fire flue', 21.4, 72.2, 3.4, 14.6, .42, M['frame'], c, 28); B('Fire gravel', 18.7, 24.7, 71.3, 73.0, .95, 1.08, m='gravel', b=0)
    PANE = [[(18.5, y, .95), (24.9, y, .95), (24.9, y, 2.75), (18.5, y, 2.75)] for y in (71.1, 73.2)] + [[(x, 71.1, .95), (x, 73.2, .95), (x, 73.2, 2.75), (x, 71.1, 2.75)] for x in (18.5, 24.9)]; sheet('Fire glass', PANE, M['glass'], c)
    B('Living rug', 19.8, 31.4, 54.6, 69.0, .01, .05, m='rug', b=0); seat('Sofa', 19.9, 23.2, 56.0, 67.4, 0, 'W'); seat('Sofa 2', 23.6, 30.6, 53.6, 56.8, 0, 'S', k=2); armchair('Armchair 1', 29.2, 68.6, 0, -35); armchair('Armchair 2', 30.0, 59.8, 0, -90)
    solid('Coffee table', [('z', 1.25, 1.42, [(25.0, 59.2), (26.4, 58.8), (27.8, 59.3), (28.2, 61.2), (27.9, 63.4), (28.1, 65.3), (26.8, 66.0), (25.3, 65.6), (24.9, 63.0), (25.2, 61.0)])], M['oak'], c); S('Coffee table legs', [(x, x + .12, y, y + .12, .05, 1.25) for x in (25.6, 27.4) for y in (60, 64.8)], 'frame')
    turned('Side table', 26.6, 69.7, [(0, .02), (.62, .02), (.70, .2), (.66, .6), (.3, .85), (.66, 1.1), (.74, 1.55), (.72, 1.75), (0, 1.75)], 'clay'); turned('Vase', 26.5, 62.0, [(0, 1.42), (.22, 1.42), (.32, 1.6), (.26, 1.9), (.1, 2.2), (.09, 2.35)], 'ceramic', 24); turned('Bowl', 26.7, 63.6, [(0, 1.42), (.2, 1.43), (.45, 1.65), (.5, 1.75), (.44, 1.72), (0, 1.5)], 'clay', 28)
    # dining and kitchen
    B('Dining table', 7.4, 11.0, 66.2, 75.6, 2.3, 2.46); S('Dining legs', [(8.0, 10.4, y, y + .3, 0, 2.3) for y in (67.6, 73.9)], 'frame')
    for i, (x, y, s) in enumerate([(x, y, s) for y in (67.4, 69.7, 72.0, 74.3) for x, s in ((6.8, -1), (11.6, 1))]):
        soft(f'Chair seat {i}', x - .75, x + .75, y - .75, y + .75, 1.3, 1.55, m='linen', r=.08); soft(f'Chair back {i}', *( (x + .6, x + .78) if s > 0 else (x - .78, x - .6)), y - .7, y + .7, 1.55, 2.8, m='linen', r=.06); S(f'Chair legs {i}', [(x + a, x + a + .1, y + b, y + b + .1, 0, 1.32) for a in (-.65, .55) for b in (-.65, .55)], 'oak')
    B('Island top', 5.6, 16.2, 56.2, 60.4, 2.85, 3.05, m='quartz'); B('Island body', 6.0, 15.8, 56.5, 59.0, 0, 2.85, m='clay'); S('Island slats', [(x, x + .12, 59.0, 59.25, .1, 2.85) for x in np.arange(6.0, 15.8, .32)] + [(15.8, 16.05, y, y + .12, .1, 2.85) for y in np.arange(56.5, 59.1, .32)] + [(5.75, 6.0, y, y + .12, .1, 2.85) for y in np.arange(56.5, 59.1, .32)], 'slat', 0)
    for i, x in enumerate(np.linspace(6.9, 14.9, 5)): soft(f'Stool {i}', x - .65, x + .65, 60.6, 61.9, 2.0, 2.25, m='leather', r=.07); soft(f'Stool back {i}', x - .65, x + .65, 61.75, 61.95, 2.2, 3.3, m='leather', r=.06); S(f'Stool frame {i}', [(x + a, x + a + .07, y, y + .07, 0, 2.05) for a in (-.6, .53) for y in (60.65, 61.8)] + [(x - .6, x + .6, 61.8, 61.87, .5, .57)], 'steel')
    for i, x in enumerate((8.0, 10.9, 13.8)): cyl(f'Pendant {i}', x, 58.4, 5.6, 7.0, .11, M['lamp'], c, 16); cyl(f'Pendant wire {i}', x, 58.4, 7.0, gab[0](x) - .3, .015, M['frame'], c, 6)
    S('Kitchen units', [(.5, 3.1, 51.7, 54.0, 0, 8.2), (3.1, 12.0, 51.7, 53.8, .3, 2.85), (3.1, 12.0, 51.7, 52.9, 4.9, 8.2), (.5, 2.6, 54.0, 64.8, .3, 2.85), (.5, .62, 53.8, 79.6, 5.2, 8.2), (.5, 2.2, 65.4, 79.6, .3, 2.6)], 'oak', .006); S('Kitchen tops', [(3.1, 12.1, 51.7, 53.9, 2.85, 3.0), (.5, 2.7, 54.0, 65.0, 2.85, 3.0), (3.1, 12, 51.68, 51.74, 3.0, 4.9), (.5, 2.3, 65.4, 79.6, 2.6, 2.72)], 'quartz')
    S('Hob and ovens', [(6.2, 9.0, 52.1, 53.6, 3.0, 3.04), (.9, 2.8, 54.0, 54.04, 2.6, 4.6), (.9, 2.8, 54.0, 54.04, 4.8, 6.6)], 'screen')
    S('Closed doors', [(12.36, 12.46, 47.05, 49.55, .02, 7.15), (12.36, 12.46, 34.45, 37.15, .02, 7.15), (26.32, 26.42, 18.25, 20.95, .02, 6.95), (16.38, 16.46, 17.2, 19.8, .02, 7.0), (49.0, 51.8, 10.48, 10.58, UF + .02, 13.4), (69.0, 71.8, 10.48, 10.58, UF + .02, 13.4), (47.15, 47.25, 8.3, 11.0, UF + .02, 13.5), (67.05, 67.15, 8.3, 11.0, UF + .02, 13.5)], 'oak', .004)
    # outdoor living room
    seat('Outdoor sofa', 23.2, 26.2, 36.8, 43.8, 0, 'W', 'white', 3); S('Outdoor sofa frame', [(23.1, 26.3, 36.6, 36.8, 0, 2.0), (23.1, 26.3, 43.8, 44.0, 0, 2.0)], 'oak', .01); armchair('Outdoor chair 1', 30.6, 42.8, 0, -90); armchair('Outdoor chair 2', 30.6, 38.6, 0, -90)
    B('Outdoor table', 27.3, 29.0, 39.0, 42.2, 1.1, 1.25); S('Outdoor table legs', [(27.5, 28.8, y, y + .15, 0, 1.1) for y in (39.3, 41.8)], 'oak'); S('Outdoor fire', [(27.0, 31.6, 28.9, 30.15, 1.0, 1.12), (27.0, 27.12, 28.9, 30.15, 1.0, 3.4), (31.48, 31.6, 28.9, 30.15, 1.0, 3.4), (27, 31.6, 28.9, 30.15, 3.28, 3.4), (27, 31.6, 28.75, 28.9, 1, 3.4)], 'steel'); B('Fire bed', 27.4, 31.2, 29.2, 29.9, 1.12, 1.3, m='gravel', b=0)
    for i, (x, y, z, r) in enumerate(((37.6, 60.6, .02, 8), (37.8, 60.4, .62, -14), (37.4, 71.5, .02, 30), (24.5, 77.4, .02, 12))): o = round_edges(box(f'Floor cushion {i}', -1.5, 1.5, -1.5, 1.5, 0, .62, M['linen'], c, 0), .27, 5); o.location = (x * F, y * F, (z + .31) * F); o.rotation_euler = (0, 0, math.radians(r))
    # sitting corner and master bedroom
    for i, (x, y, r, h) in enumerate(((68.6, 30.6, .75, 2.9), (69.6, 29.0, .55, 2.1))): turned(f'Planter {i}', x, y, [(0, MF + .01), (r * .6, MF + .01), (r, MF + h * .55), (r * .85, MF + h), (r * .72, MF + h), (r * .7, MF + h - .15), (0, MF + h - .15)], 'ceramic')
    bpy.ops.mesh.primitive_torus_add(major_segments=48, minor_segments=20, major_radius=.62 * F, minor_radius=.32 * F, location=(70.0 * F, 26.4 * F, (MF + .94) * F), rotation=(0, math.pi / 2, .5)); o = bpy.context.object; o.name = 'Ring sculpture'; smooth(o.data); o.data.materials.append(M['ceramic'])
    for q in list(o.users_collection): q.objects.unlink(o)
    c.objects.link(o)
    S('Sliding shade', [(70.7, 70.78, 27.8, 31.1, MF + .1, 4.4), (59.75, 59.8, 28.7, 31.8, 11.4, 12.3)], 'shade', 0)
    bed('Master bed', 76.3, 82.7, 16.35, 23.4, MF); B('Master rug', 74.4, 84.6, 20.6, 28.6, MF + .01, MF + .05, m='rug', b=0); armchair('Master chair', 85.9, 29.3, MF, -40, 'art'); soft('Ottoman', 82.6, 84.4, 26.0, 27.8, MF + .6, MF + 1.4, m='art'); S('Ottoman legs', [(a, a + .1, b, b + .1, MF, MF + .65) for a in (82.8, 84.1) for b in (26.2, 27.5)], 'oak')
    S('Master fire', [(72.6, 78.6, 31.25, 31.62, MF + 1.2, MF + 3.0)], 'black', .01); S('Pictures', [(71.32, 71.4, 18.6, 21.4, -.8, 2.4), (74, 79.0, 15.52, 15.6, UF + 3, UF + 5.4), (37, 39.6, 16.02, 16.08, UF + 3.6, UF + 6.2), (41.2, 43.8, 16.02, 16.08, UF + 3.6, UF + 6.2), (56.8, 59.4, 16.02, 16.08, UF + 3.6, UF + 6.2), (62, 64.6, 16.02, 16.08, UF + 3.6, UF + 6.2)], 'art'); S('Master shades', [(80.8, 88.2, 31.72, 31.78, 8.8, 12.3), (88.08, 88.14, 24.3, 31.9, 8.8, 12.3)], 'shade', 0)
    # dressing room and bath
    sh = [(69.4, 71.3, .5, 12.5), (71.3, 81.3, .5, 2.4)]; S('Wardrobes', [(a, b, p, q, z, z + .1) for a, b, p, q in sh for z in (MF + .3, MF + 1.7, MF + 3.1, MF + 6.4, MF + 8)] + [(69.4, 71.3, y, y + .1, MF, MF + 8) for y in (.5, 4.4, 8.4, 12.4)] + [(x, x + .1, .5, 2.4, MF, MF + 8) for x in (71.3, 74.6, 77.9, 81.2)], 'oak', 0); B('Dressing island', 74.6, 77.0, 5.6, 10.6, MF, MF + 3); S('Hanging clothes', [(69.6, 71.1, y, y + .22, MF + 3.6, MF + 6.2) for y in np.arange(4.8, 8.2, .38)], 'art', 0); S('Hanging shirts', [(x, x + .22, .7, 2.2, MF + 3.6, MF + 6.2) for x in np.arange(75, 77.6, .38)], 'white', 0)
    S('Sunken bath', [(89.0, 94.0, 16.9, 23.3, MF - 1.9, MF - 1.7), (89.0, 89.15, 16.9, 23.3, MF - 1.8, MF + .05), (93.85, 94.0, 16.9, 23.3, MF - 1.8, MF + .05), (89, 94, 16.9, 17.05, MF - 1.8, MF + .05), (89, 94, 23.15, 23.3, MF - 1.8, MF + .05)], 'ceramic', .01)
    S('Vanity', [(92.3, 94.3, 1.4, 9.8, MF + 1.2, MF + 2.7)], 'oak'); S('Vanity top', [(92.2, 94.35, 1.3, 9.9, MF + 2.7, MF + 2.85)], 'quartz'); S('Bath mirrors', [(94.28, 94.34, 1.8, 5.2, MF + 3.7, MF + 6.9), (94.28, 94.34, 6.0, 9.4, MF + 3.7, MF + 6.9)], 'steel', 0); S('Shower walls', [(87.4, 87.8, .4, 9.6, MF, UC), (81.9, 87.4, 9.4, 9.7, MF, UC)], 'tile'); B('Shower bench', 82, 87.4, .5, 1.8, MF, MF + 1.5, m='tile')
    # guest room
    B('Guest desk', 16.6, 21.0, .6, 2.8, GF + 2.2, GF + 2.36); S('Guest desk legs', [(x, x + .15, .8, 2.6, GF, GF + 2.2) for x in (16.8, 20.7)], 'frame'); S('Guest shelf', [(6.6, 15.9, 11.0, 12.15, GF + .4, GF + 1.9)], 'oak'); S('Guest screen', [(9.2, 13.6, 12.05, 12.16, GF + 3.2, GF + 5.6)], 'screen'); armchair('Guest chair 1', 9.0, 5.2, GF, 150); armchair('Guest chair 2', 13.4, 5.6, GF, 205); B('Guest rug', 7.4, 15.2, 2.6, 9.4, GF + .01, GF + .05, m='rug', b=0)
    # upper floor
    S('Long shelf', [(34.4, 50.9, 16.0, 16.85, UF, UF + 2.4), (55.0, 67.2, 16.0, 16.85, UF, UF + 2.4)], 'oak'); S('Shelf books', [(x, x + .13, 16.15, 16.7, UF + 2.4, UF + 3.1 + .22 * math.sin(x * 9.1)) for x in [*np.arange(45.5, 49.5, .17), *np.arange(56, 58.6, .17)]], 'clay', 0); soft('Bench', 27.0, 29.6, 16.4, 22.6, UF + .2, UF + 1.4, m='linen'); B('Study desk', 62.4, 68.4, 25.2, 28.0, UF + 2.25, UF + 2.42); S('Study desk legs', [(x, x + .15, 25.5, 27.7, UF, UF + 2.25) for x in (62.8, 67.9)], 'frame'); armchair('Study chair', 65.4, 23.8, UF, 180, 'leather', 'steel'); S('Study shelves', [(70.1, 70.8, 17.0, 31.6, UF + z, UF + z + .1) for z in (.3, 1.6, 2.9)], 'oak')
    bed('Bed 1', 38.8, 43.9, .75, 7.6, UF); bed('Bed 2', 59.4, 64.6, .75, 7.6, UF); B('Rug 1', 37.2, 45.6, 4.6, 11.4, UF + .01, UF + .05, m='rug', b=0); B('Rug 2', 57.8, 66.2, 4.6, 11.4, UF + .01, UF + .05, m='rug', b=0); S('Room 1 shelves', [(34.4, 35.4, 5.8, 15.4, UF, UF + 5.5)], 'oak'); S('Closets', [(36, 46.6, 14.0, 15.6, UF, UF + 7.2), (55.4, 66.6, 14.0, 15.6, UF, UF + 7.2)], 'oak')
    B('Family rug', 77.6, 90.6, 3.0, 12.6, UF + .01, UF + .05, m='rug', b=0); seat('Family sofa', 78.6, 88.4, 3.0, 6.2, UF, 'S', k=4); seat('Family sofa 2', 78.6, 81.8, 6.3, 10.6, UF, 'W', k=2); soft('Pouf', 84.0, 86.4, 8.0, 10.4, UF + .1, UF + 1.3); S('Family media', [(76.5, 88.0, 14.4, 15.6, UF + .4, UF + 1.7)], 'oak'); S('Family screen', [(80.4, 86.0, 15.5, 15.62, UF + 2.6, UF + 5.8)], 'screen'); armchair('Nook chair', 91.6, 20.4, UF, 160)


def build(M):
    FRAMES.clear(); PANES.clear(); roof(M); ceilings(M); walls(M); slats(M); floors(M); slabs(M); windows(M); furniture(M)
