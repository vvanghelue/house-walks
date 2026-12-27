"""Edith Farnsworth House (Mies van der Rohe, 1951), modelled from the HABS IL-1105 measured drawings (2009).
x = east, y = north, z = up, feet. x=0: west fascia, y=0: south fascia, z=0: grade at the house (EL. -2'-11")."""
from common import *

FL, LT, CEIL, FTOP, CORN = 5.25, 2.9167, 14.667, 15.917, 16.417   # main floor, lower terrace, ceiling, fascia top, cornice top
L, W = 77.30, 28.667                                               # house length (77'-4"), width (28'-8")
COLS = [5.635, 27.64, 49.66, 71.67]                                # column centre lines, 22'-0" bays
GX = 22.02                                                         # west glass wall of the enclosed part
TX0, TX1, TY0, TY1 = -21.98, 33.27, -23.354, -0.708                # lower terrace 55'-3" x 22'-8"
SX0, SX1 = 10.64, 22.66                                            # both stairs, 12'-0 1/4" wide
CW, CE, CS, CN = 40.04, 64.665, 12.05, 24.57                       # core 24'-7 1/2" x 12'-6 1/4"
GS, GN, GE = 0.24, W - 0.24, L - 0.24                              # glass planes


def h_column(name, x, y0, y1, z0, z1, M, c):
    """W8 wide-flange column: flanges parallel to the facade."""
    b, tf, tw = 0.337, 0.058, 0.018
    p = [(x - b, y0), (x + b, y0), (x + b, y0 + tf), (x + tw, y0 + tf), (x + tw, y1 - tf), (x + b, y1 - tf), (x + b, y1), (x - b, y1), (x - b, y1 - tf), (x - tw, y1 - tf), (x - tw, y0 + tf), (x - b, y0 + tf)]
    return prism(name, p, 'z', z0, z1, M['steel'], c, 0.002)


def slabs(name, xj, y0, y1, rows, z, mat, c, th=0.104, gap=0.008):
    """2'-0" x 2'-9" travertine slabs with open joints."""
    d = (y1 - y0) / rows
    boxes(name, [(a + gap, b - gap, y0 + r * d + gap, y0 + (r + 1) * d - gap, z - th, z) for a, b in zip(xj, xj[1:]) for r in range(rows)], mat, c)


def joints(x0, x1, ref):
    k = math.ceil((x0 + 0.3 - ref) / 2.75)
    out = [x0]
    while ref + 2.75 * k < x1 - 0.3:
        out.append(ref + 2.75 * k); k += 1
    return out + [x1]


def structure(M):
    c = coll('Structure', coll('House'))
    for i, x in enumerate(COLS):
        h_column(f'Column S{i+1}', x, -0.708, 0, -1.5, 15.82, M, c)
        h_column(f'Column N{i+1}', x, W, W + 0.708, -1.5, 15.82, M, c)
    for i, x in enumerate([-16.36, 5.635, 27.64]):
        h_column(f'Terrace post S{i+1}', x, TY0 - 0.708, TY0, -1.5, LT - 0.25, M, c)
    h_column('Terrace post N1', -16.36, TY1, TY1 + 0.708, -1.5, LT - 0.25, M, c)
    t = 0.33
    ring('Floor fascia', 0, L, 0, W, FL - 1.27, FL, t, M['steel'], c)
    ring('Roof fascia', 0, L, 0, W, CEIL, FTOP, t, M['steel'], c)
    ring('Cornice lower', -0.06, L + 0.06, -0.06, W + 0.06, FTOP + 0.02, FTOP + 0.27, 0.5, M['steel'], c)
    ring('Cornice upper', -0.16, L + 0.16, -0.16, W + 0.16, FTOP + 0.27, CORN, 0.6, M['steel'], c)
    ring('Terrace fascia', TX0, TX1, TY0, TY1, LT - 1.27, LT, 0.30, M['steel'], c)
    box('Floor deck', t, L - t, t, W - t, FL - 0.75, FL - 0.16, M['concrete'], c, 0)
    box('Roof deck', t, L - t, t, W - t, CEIL + 0.7, CORN - 0.25, M['gravel'], c, 0)
    box('Terrace deck', TX0 + .3, TX1 - .3, TY0 + .3, TY1 - .3, LT - 0.70, LT - 0.16, M['concrete'], c, 0)
    box('Floor joint bed', t, L - t, t, W - t, FL - 0.16, FL - 0.09, M['joint'], c, 0)
    box('Terrace joint bed', TX0 + .3, TX1 - .3, TY0 + .3, TY1 - .3, LT - 0.16, LT - 0.09, M['joint'], c, 0)
    it = []
    for k in range(1, 14):
        x = COLS[0] + (k - 1) * 5.503
        if x < L - 1:
            it += [(x - .25, x + .25, t, W - t, FL - 1.24, FL - 1.19), (x - .02, x + .02, t, W - t, FL - 1.19, FL - .75)]
    for k in range(9):
        x = TX0 + 5.62 + k * 5.5
        it += [(x - .25, x + .25, TY0 + .3, TY1 - .3, LT - 1.2, LT - 1.15), (x - .02, x + .02, TY0 + .3, TY1 - .3, LT - 1.15, LT - .7)]
    boxes('Cross girders', it, M['steel'], c)
    slabs('Travertine house', joints(t, L - t, COLS[0]), t, W - t, 14, FL, M['trav'], c)
    slabs('Travertine terrace', joints(TX0 + .3, TX1 - .3, COLS[0]), TY0 + .3, TY1 - .3, 11, LT, M['trav_ext'], c)
    box('Plaster ceiling', t + .02, L - t - .02, t + .02, W - t - .02, CEIL + 0.02, CEIL + 0.08, M['plaster'], c, 0)
    cyl('Utility shaft', 52.2, 18.35, -1, FL - .75, 1.2, M['black'], c, 48)
    # roof equipment
    box('Roof ventilation housing', 45.8, 58.7, 17.75, 19.5, CORN + .32, CORN + 1.1, M['steel'], c)
    boxes('Roof housing legs', [(x, x + .15, y, y + .15, CORN - .3, CORN + .33) for x in (46.5, 49.5, 52, 55, 57.8) for y in (18, 19.1)], M['dark'], c)
    box('Chimney cap', 50.9, 53.5, 14.5, 16.1, CORN + .55, CORN + 1.25, M['steel'], c)
    box('Chimney flue', 51.3, 53.1, 14.7, 15.9, CORN - .3, CORN + .55, M['dark'], c)


def stairs(M):
    c = coll('Stairs', coll('House'))
    th, w3 = 0.21, (SX1 - SX0) / 3
    def tread(name, y1, y0, z):
        boxes(name, [(SX0 + k * w3 + .006, SX0 + (k + 1) * w3 - .006, y0 + .012, y1 - .012, z - th, z) for k in range(3)], M['trav_ext'], c, 0.003)
    y, bra = -0.02, []
    for k in range(5):
        d = 2.53 if k == 0 else 1.16
        z = FL - 0.4667 * k
        tread(f'Upper tread {k+1}', y, y - d, z)
        bra.append((y - d + .15, y - .15, z - th - .05, z - th)); y -= d
    up = [(0, 4.99), (-1.95, 4.99), (-7.0, 2.957), (-7.0, LT), (-5.50, LT), (0, 4.30)]
    y, brl = TY0 - 0.01, []
    for k in range(4):
        z = LT - 0.4334 * (k + 1)
        tread(f'Lower tread {k+1}', y, y - 1.18, z)
        brl.append((y - 1.05, y - .13, z - th - .05, z - th)); y -= 1.18
    lo = [(TY0, 2.40), (TY0 - 4.45, 0.73), (TY0 - 4.45, 0.2), (TY0 - 2.9, 0.2), (TY0, 1.67)]
    for i, x in enumerate((SX0 + 1.0, SX1 - 1.25)):
        prism(f'Upper stringer {i+1}', up, 'x', x, x + .25, M['steel'], c)
        prism(f'Lower stringer {i+1}', lo, 'x', x, x + .25, M['steel'], c)
        boxes(f'Tread brackets {i+1}', [(x - .08, x + .33, a, b, z0 - .14, z1) for a, b, z0, z1 in bra + brl], M['steel'], c)


def glazing(M):
    c = coll('Glazing', coll('House'))
    z0, z1, S = FL, CEIL, M['steel']
    b = []
    # south and north: sill, head, mullions at mid-bays, wider posts behind the columns
    mull = [GX + .08, 27.64, 38.65, 49.66, 60.66, 71.67, GE]
    for y in (GS, GN):
        b += [(GX, GE, y - .13, y + .13, z0, z0 + .10), (GX, GE, y - .13, y + .13, z1 - .12, z1)]
        for i, x in enumerate(mull):
            w = .24 if x in COLS else .075
            b.append((x - w, x + w, y - .15, y + .15, z0, z1))
        for i, (p, q) in enumerate(zip(mull, mull[1:])):
            quad(f'Pane {"S" if y < 5 else "N"}{i+1}', [(p, y, z0), (q, y, z0), (q, y, z1), (p, y, z1)], M['glass'], c)
    # east wall with the two hopper windows of the sleeping area
    ey = [GS, 9.625, 19.08, GN]
    b += [(GE - .13, GE + .13, GS, GN, z0, z0 + .10), (GE - .13, GE + .13, GS, GN, z1 - .12, z1)]
    b += [(GE - .15, GE + .15, y - .075, y + .075, z0, z1) for y in ey]
    hz, hm = z0 + 2.53, (ey[1] + ey[2]) / 2
    b += [(GE - .15, GE + .15, ey[1], ey[2], hz, hz + .15), (GE - .15, GE + .15, hm - .09, hm + .09, z0, hz)]
    for p, q in ((ey[1], hm), (hm, ey[2])):
        b += [(GE - .10, GE + .18, p + .1, q - .1, z0 + .12, z0 + .24), (GE - .10, GE + .18, p + .1, q - .1, hz - .14, hz - .02),
              (GE - .10, GE + .18, p + .1, p + .22, z0 + .12, hz - .02), (GE - .10, GE + .18, q - .22, q - .1, z0 + .12, hz - .02)]
    for i, (p, q) in enumerate(zip(ey, ey[1:])):
        quad(f'Pane E{i+1}', [(GE, p, z0), (GE, q, z0), (GE, q, z1), (GE, p, z1)], M['glass'], c)
    # west wall with the double entrance door
    d0, d1 = 10.30, 17.40
    dm = (d0 + d1) / 2
    b += [(GX - .13, GX + .13, GS, d0, z0, z0 + .10), (GX - .13, GX + .13, d1, GN, z0, z0 + .10), (GX - .13, GX + .13, GS, GN, z1 - .12, z1)]
    b += [(GX - .15, GX + .15, y - .08, y + .08, z0, z1) for y in (d0, d1)]
    boxes('Steel glazing bars', b, S, c, 0.002)
    door = []
    for p, q in ((d0 + .1, dm - .015), (dm + .015, d1 - .1)):
        door += [(GX - .07, GX + .07, p, p + .15, z0 + .03, z1 - .14), (GX - .07, GX + .07, q - .15, q, z0 + .03, z1 - .14),
                 (GX - .07, GX + .07, p, q, z0 + .03, z0 + .20), (GX - .07, GX + .07, p, q, z1 - .30, z1 - .14)]
    boxes('Entrance doors', door, S, c, 0.002)
    boxes('Door handles', [(GX - .22, GX + .22, dm + s * .10 - .03, dm + s * .10 + .03, z0 + 3.3, z0 + 3.36) for s in (-1, 1)] + [(GX - .24, GX - .20, dm + s * .22 - .15, dm + s * .22 + .15, z0 + 3.3, z0 + 3.36) for s in (-1, 1)], M['chrome'], c)
    for i, (p, q) in enumerate(((GS, d0), (d0, dm), (dm, d1), (d1, GN))):
        quad(f'Pane W{i+1}', [(GX, p, z0), (GX, q, z0), (GX, q, z1), (GX, p, z1)], M['glass'], c)


def core(M):
    c = coll('Core', coll('House'))
    P, top = M['prima'], FL + 8.0
    T = 0.27
    for n, a in (('West', CW), ('East', CE - T)):
        box(f'{n} end wall', a, a + T, CS, CN, FL, top, P, c)
        s = -1 if n == 'West' else 1
        xf = a if s < 0 else a + T
        ys = [CS + 1.23, 15.84, 18.26, 20.80, 23.32]
        for k, (p, q) in enumerate(zip(ys, ys[1:])):
            nm = f'{n} bathroom door' if k == 1 else f'{n} wall panel {k+1}'
            box(nm, xf, xf + s * .045, p + .02, q - .02, FL + .03, FL + 7.68, P, c, .001)
        k = prism(f'{n} door knob', [(16.12 + .07 * math.cos(a_ * math.pi / 8), FL + 3.25 + .07 * math.sin(a_ * math.pi / 8)) for a_ in range(16)], 'x', xf + s * .04, xf + s * .22, M['chrome'], c, .004)
    x0, x1 = CW + T, CE - T
    box('Core body', x0, x1, 15.37, 22.1, FL, top - .02, P, c, 0)
    box('South cupboards', x0, x1, 13.33, 15.45, FL + 2.72, top - .02, P, c, 0)
    box('South top rail', x0, x1, 13.25, 13.34, FL + 7.70, top, P, c)
    w = (x1 - x0) / 8
    for k in range(8):
        box(f'South panel {k+1}', x0 + k * w + .03, x0 + (k + 1) * w - .03, 13.25, 13.32, FL + 2.70, FL + 7.66, P, c, .0015)
    boxes('Panel shadow gaps', [(x0, x1, 13.325, 13.33, FL + 2.72, FL + 7.7)], M['dark'], c)
    box('Raised centre', CW + 5.85, CE - 5.80, 14.27, 22.3, top - .02, CEIL + .02, P, c)
    box('Low housing W', CW + 2.9, CW + 5.85, 16.8, 20.2, top - .02, top + .55, P, c)
    box('Low housing E', CE - 5.8, CE - 2.8, 16.8, 20.2, top - .02, top + .55, P, c)
    # fireplace: travertine back panels, hearth, stainless fire back and hood
    fx0, fx1 = CW + 9.57, CW + 15.1
    for k, (p, q) in enumerate(((x0, CW + 4.1), (CW + 4.1, fx0), (fx1, CW + 20.5), (CW + 20.5, x1))):
        box(f'Travertine back {k+1}', p + .01, q - .01, 15.27, 15.40, FL, FL + 2.72, M['trav_wall'], c, .001)
    box('Travertine soffit', x0, x1, 13.36, 15.3, FL + 2.66, FL + 2.72, M['trav_wall'], c, 0)
    box('Hearth', fx0, fx1, 12.75, 15.3, FL, FL + .30, M['trav_wall'], c)
    box('Stainless fire back', fx0, fx1, 15.20, 15.30, FL + .3, FL + 2.7, M['stainless'], c)
    box('Stainless hood', fx0, fx1, 13.42, 15.2, FL + 2.30, FL + 2.66, M['stainless'], c)
    for i in range(6):
        z = FL + .58 + (.2 if i > 3 else 0)
        ob = tube(f'Log {i+1}', [((fx0 + 1.6 + .08 * i) * F, (14.0 + (i % 4) * .22 + (.1 if i > 3 else 0)) * F, z * F), ((fx1 - 1.6 - .05 * i) * F, (14.03 + (i % 4) * .22) * F, (z + .02) * F)], .032, M['birch'], c, bez=False)
    boxes('Andirons', [(x, x + .06, 13.75, 14.95, FL + .42, FL + .47) for x in (fx0 + 1.9, fx1 - 1.95)] + [(x, x + .06, y, y + .06, FL + .3, FL + (.9 if y < 14 else .45)) for x in (fx0 + 1.9, fx1 - 1.95) for y in (13.72, 14.9)], M['dark'], c)
    # north: kitchen between two storage closets
    kx0, kx1 = CW + 4.40, CE - 4.32
    for n, p, q in (('W', x0, kx0), ('E', kx1, x1)):
        box(f'Closet {n}', p, q, 22.0, 23.24, FL, top, P, c, 0)
        m = (p + q) / 2
        for k, (a, b) in enumerate(((p, m), (m, q))):
            box(f'Closet {n} door {k+1}', a + .02, b - .02, 23.24, 23.31, FL + .05, FL + 4.98, P, c, .001)
            box(f'Closet {n} top {k+1}', a + .02, b - .02, 23.24, 23.31, FL + 5.03, FL + 7.66, P, c, .001)
    box('Upper cabinets', kx0, kx1, 22.0, 23.24, FL + 5.03, top, P, c, 0)
    w = (kx1 - kx0) / 8
    for k in range(8):
        box(f'Upper cabinet {k+1}', kx0 + k * w + .02, kx0 + (k + 1) * w - .02, 23.24, 23.31, FL + 5.03, FL + 7.66, P, c, .001)
    box('Light strip', kx0 + 2.4, kx1 - 2.4, 22.9, 23.2, FL + 4.9, FL + 5.03, M['stainless'], c)
    box('Counter', kx0, kx1, 22.05, 24.20, FL + 2.83, FL + 2.95, M['stainless'], c)
    box('Splashback', kx0, kx1, 22.05, 22.12, FL + 2.95, FL + 3.35, M['stainless'], c)
    box('Base cabinets', kx0, kx1, 22.1, 24.05, FL + .33, FL + 2.83, M['steel'], c)
    fr = [0, 2.0, 4.0, 5.45, 7.6, 9.2, 11.0, 12.9, 14.4, kx1 - kx0]
    boxes('Base cabinet fronts', [(kx0 + a + .02, kx0 + b - .02, 24.05, 24.10, FL + .36, FL + 2.78) for a, b in zip(fr, fr[1:])], M['steel'], c, .001)
    box('Sink', 53.0, 54.8, 22.6, 23.9, FL + 2.951, FL + 2.96, M['dark'], c)
    tube('Tap', [(53.9 * F, 22.4 * F, (FL + 2.95) * F), (53.9 * F, 22.42 * F, (FL + 3.9) * F), (53.9 * F, 22.95 * F, (FL + 4.05) * F), (53.9 * F, 23.2 * F, (FL + 3.75) * F)], .010, M['chrome'], c)
    for x in (47.8, 48.7):
        for y in (22.75, 23.6):
            cyl('Burner', x, y, FL + 2.95, FL + 2.975, .33, M['dark'], c)
    box('Teak wardrobe', 67.83, 70.03, 2.34, 14.36, FL + .22, FL + 5.8, M['teak'], c)
    box('Wardrobe plinth', 67.98, 69.88, 2.5, 14.2, FL, FL + .22, M['dark'], c)
    for s, x in ((-1, 67.83), (1, 70.03)):
        for k in range(5):
            a = 2.34 + k * 2.404
            box(f'Wardrobe door {"W" if s < 0 else "E"}{k+1}', x, x + s * .05, a + .02, a + 2.384, FL + .26, FL + 5.76, M['teak'], c, .001)


# ---------------------------------------------------------------- furniture (metres, local axes, front = +y)

def cushion(name, w, d, h, nx, ny, mat, c, tuft=True):
    """Upholstered cushion centred on the origin, buttoned squares nx x ny."""
    m = 10 if tuft else 6
    X, Y = np.meshgrid(np.linspace(0, nx, nx * m + 1), np.linspace(0, ny, ny * m + 1), indexing='ij')
    u, v = X / nx, Y / ny
    edge = np.clip(1 - np.maximum(np.abs(2 * u - 1), np.abs(2 * v - 1)) ** 14, 0, 1) ** .5
    seam = (np.abs(np.sin(np.pi * X)) * np.abs(np.sin(np.pi * Y))) ** .32 if tuft else np.ones_like(X)
    z = h * edge * (.5 + (.5 * (.55 + .45 * seam)) - .0)
    zt, zb = z - h / 2, np.full_like(z, -h / 2) + (1 - edge) * h * .25
    n0, n1 = X.shape
    sx, sy = (u - .5) * w, (v - .5) * d
    V = np.concatenate([np.stack([sx, sy, zt], -1).reshape(-1, 3), np.stack([sx, sy, zb], -1).reshape(-1, 3)])
    N, f = n0 * n1, []
    I = lambda i, j: i * n1 + j
    for i in range(n0 - 1):
        for j in range(n1 - 1):
            f.append((I(i, j), I(i + 1, j), I(i + 1, j + 1), I(i, j + 1)))
            f.append((N + I(i, j + 1), N + I(i + 1, j + 1), N + I(i + 1, j), N + I(i, j)))
    per = [I(i, 0) for i in range(n0)] + [I(n0 - 1, j) for j in range(1, n1)] + [I(i, n1 - 1) for i in range(n0 - 2, -1, -1)] + [I(0, j) for j in range(n1 - 2, 0, -1)]
    for a, b in zip(per, per[1:] + per[:1]):
        f.append((N + a, N + b, b, a))
    me = bpy.data.meshes.new(name)
    me.from_pydata(V.tolist(), [], f)
    smooth(me)
    ob = link(name, me, mat, c)
    s = ob.modifiers.new('Subdivision', 'SUBSURF'); s.levels, s.render_levels = 0, 1
    return ob


def group(name, parts, x, y, rot, c, z=FL):
    """Parent parts to an empty placed in the house (feet, degrees)."""
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = .2
    c.objects.link(e)
    for p in parts:
        p.parent = e
    e.location, e.rotation_euler = (x * F, y * F, z * F), (0, 0, math.radians(rot))
    return e


def put(ob, loc, rx=0):
    ob.location, ob.rotation_euler = loc, (math.radians(rx), 0, 0)
    return ob


def barcelona_chair(name, x, y, rot, M, c, col='leather'):
    p = []
    for s in (-1, 1):
        X = s * .345
        p.append(tube('Chair bar A', [(X, -.43, .77), (X, -.30, .45), (X, -.04, .20), (X, .36, .012)], 0, M['chrome'], c, (.017, .005)))
        p.append(tube('Chair bar B', [(X, .37, .385), (X, .12, .30), (X, -.12, .17), (X, -.34, .012)], 0, M['chrome'], c, (.017, .005)))
    for (py, pz) in ((-.41, .73), (-.25, .36), (.34, .375)):
        p.append(tube('Chair cross bar', [(-.345, py, pz), (.345, py, pz)], .008, M['chrome'], c, bez=False))
    p.append(put(cushion('Chair seat', .74, .60, .10, 5, 4, M[col], c), (0, .09, .405), 9))
    p.append(put(cushion('Chair back', .74, .56, .10, 5, 4, M[col], c), (0, -.335, .63), -67))
    return group(name, p, x, y, rot, c)


def brno_chair(name, x, y, rot, M, c):
    p = []
    for s in (-1, 1):
        X = s * .27
        p.append(tube('Brno bar', [(X, -.26, .78), (X, -.22, .62), (X, .02, .655), (X, .21, .62), (X, .25, .45), (X, .16, .18), (X, .06, .03), (X, -.10, .012), (X, -.28, .012)], 0, M['chrome'], c, (.015, .005)))
    p.append(tube('Brno foot', [(-.27, -.27, .012), (.27, -.27, .012)], .008, M['chrome'], c, bez=False))
    p.append(put(cushion('Brno seat', .50, .47, .065, 1, 1, M['black_leather'], c, False), (0, .0, .455), 3))
    b = put(cushion('Brno back', .50, .40, .05, 1, 1, M['black_leather'], c, False), (0, -.255, .64), -78)
    p.append(b)
    return group(name, p, x, y, rot, c)


def furniture(M):
    c = coll('Furniture', coll('House'))
    box('Living rug', 44.3, 63.6, 2.3, 11.9, FL, FL + .035, M['rug'], c, .004)
    # daybed
    w, d = 1.98, .97
    p = [put(cushion('Daybed mattress', w, d, .125, 10, 5, M['leather'], c), (0, 0, .345))]
    fr = [(-w / 2, w / 2, s * d / 2 - .02, s * d / 2 + .02, .215, .275) for s in (-1, 1)] + [(s * w / 2 - .02, s * w / 2 + .02, -d / 2, d / 2, .215, .275) for s in (-1, 1)]
    p.append(boxes('Daybed frame', [tuple(q / F for q in f) for f in fr], M['walnut'], c, .003))
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.append(cyl('Daybed leg', sx * .80 / F, sy * .40 / F, 0, .22 / F, .019 / F, M['chrome'], c))
    bol = tube('Daybed bolster', [(-.82, -.42, .50), (-.82, .42, .50)], .095, M['leather'], c, bez=False)
    p.append(bol)
    group('Barcelona daybed', p, 47.6, 9.9, 0, c, FL + .035)
    barcelona_chair('Barcelona chair 1', 61.2, 8.9, 90, M, c)
    barcelona_chair('Barcelona chair 2', 61.2, 5.2, 90, M, c)
    barcelona_chair('Barcelona chair 3', 55.6, 3.2, 0, M, c)
    # coffee table
    g = [box('Table glass', -1.67, 1.67, -1.67, 1.67, 1.38, 1.44, M['glass'], c, .002)]
    for a in (45, 135):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        g.append(tube('Table leg', [(-.40 * ca, -.40 * sa, .0), (-.40 * ca, -.40 * sa, .39), (.40 * ca, .40 * sa, .39), (.40 * ca, .40 * sa, .0)], 0, M['chrome'], c, (.017, .006), bez=False))
    group('Barcelona table', g, 56.0, 7.2, 0, c, FL + .035)
    b = [cyl('Bowl', 0, 0, 0, .28, .42, M['ceramic'], c, 48, .01)]
    group('Table bowl', b, 56.3, 7.5, 0, c, FL + 1.48)
    # dining, west end
    t = [box('Dining top', -3.0, 3.0, -1.5, 1.5, 2.28, 2.40, M['walnut'], c, .003)]
    t += [cyl('Dining leg', sx * 2.6, sy * 1.15, 0, 2.28, .055, M['chrome'], c) for sx in (-1, 1) for sy in (-1, 1)]
    group('Dining table', t, 31.5, 20.8, 90, c)
    for i, (x, y, r) in enumerate(((29.2, 19.4, -90), (29.2, 22.2, -90), (33.8, 19.4, 90), (33.8, 22.2, 90))):
        brno_chair(f'Brno chair {i+1}', x, y, r, M, c)
    # desk, south-west corner
    t = [box('Desk top', -3.2, 3.2, -1.4, 1.4, 2.25, 2.38, M['walnut'], c, .003)]
    t += [cyl('Desk leg', sx * 2.8, sy * 1.1, 0, 2.25, .05, M['chrome'], c) for sx in (-1, 1) for sy in (-1, 1)]
    group('Desk', t, 30.8, 4.4, 90, c)
    brno_chair('Desk chair', 33.3, 4.4, 90, M, c)
    # bed against the east end of the core
    box('Bed base', 65.3, 71.9, 19.4, 23.9, FL + .45, FL + .85, M['walnut'], c, .004)
    boxes('Bed plinth', [(65.8, 71.4, 19.9, 23.4, FL, FL + .45)], M['dark'], c)
    o = cushion('Bed mattress', 6.5 * F, 4.4 * F, .20, 1, 1, M['linen'], c, False); o.location = (68.6 * F, 21.65 * F, (FL + 1.17) * F)
    for y in (20.5, 22.8):
        o = cushion('Pillow', 1.4 * F, 2.0 * F, .13, 1, 1, M['linen'], c, False); o.location = (66.2 * F, y * F, (FL + 1.68) * F)
    # floor lamp
    cyl('Lamp base', 43.2, 11.0, FL, FL + .06, .42, M['chrome'], c, 48)
    cyl('Lamp stem', 43.2, 11.0, FL, FL + 5.2, .028, M['chrome'], c, 16)
    cyl('Lamp disc', 43.2, 11.0, FL + 5.2, FL + 5.24, .55, M['chrome'], c, 48)
    # curtains gathered between the panes
    def curtain(name, a, b, fixed, axis, n):
        s = np.linspace(0, 1, n * 12 + 1)
        t_ = a + (b - a) * s
        off = .13 * np.sin(s * n * 2 * np.pi) + .04 * np.sin(s * n * 5.1 + 1)
        v, f = [], []
        zs = (FL + .05, FL + 3.5, CEIL - .02)
        for z, k in zip(zs, (1.15, 1.0, .75)):
            for q, o_ in zip(t_, off):
                v.append(((q, fixed + o_ * k, z) if axis == 'x' else (fixed + o_ * k, q, z)))
        m = len(s)
        for r in range(2):
            f += [(r * m + i, r * m + i + 1, (r + 1) * m + i + 1, (r + 1) * m + i) for i in range(m - 1)]
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(q * F for q in p_) for p_ in v], [], f)
        smooth(me)
        link(name, me, M['curtain'], c)
    curtain('Curtain SE south', 72.6, 76.5, .85, 'x', 13)
    curtain('Curtain SE east', 1.0, 4.4, L - .95, 'y', 12)
    curtain('Curtain NE east', 24.6, 27.7, L - .95, 'y', 11)
    curtain('Curtain NE north', 73.2, 76.4, W - .85, 'x', 11)
    curtain('Curtain SW', 22.7, 25.6, .85, 'x', 10)
    curtain('Curtain NW', 22.7, 25.6, W - .85, 'x', 10)


def build(M):
    structure(M); stairs(M); glazing(M); core(M); furniture(M)
