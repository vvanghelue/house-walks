"""Bear Run: gorge, two falls, boulders, forest. Feet in, metres out."""
from common import *
from plants import *
from mathutils import noise as mn, Vector

UP, LOW, DEEP = -10.35, -28.7, -38.4                # water levels: above the falls, middle pool, below the second fall
FALL = [(9.5, 24), (12.5, 13), (14.6, 6), (15.6, 0), (17.2, -2), (19.6, -5.1), (22.6, -6.6), (27, -6.0), (31, -7.0), (34.5, -9.2), (40, -14), (47, -22), (56, -34)]   # edge of the ledge, north to south
FALL2 = [(-44, 16), (-44.5, 8), (-42, 1), (-40.5, -5), (-37, -11), (-36.5, -17), (-32, -23), (-28, -31), (-20, -42)]
MID = [(26, -9), (8, -9), (-10, -7), (-25, -7), (-44, -14), (-66, -25), (-92, -40), (-128, -58), (-200, -80), (-340, -110), (-900, -190)]      # middle of the stream below the falls


def sm(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def polydist(P, x, y):
    """Distance to a polyline, arc length of the nearest point, side (+ = right of the path)."""
    P = np.array(P, float); best = np.full(x.shape, 1e9); arc = np.zeros(x.shape); side = np.zeros(x.shape); s = 0
    for a, b in zip(P, P[1:]):
        d = b - a; L = np.hypot(*d); u = np.clip(((x - a[0]) * d[0] + (y - a[1]) * d[1]) / L ** 2, 0, 1)
        px, py = x - a[0] - u * d[0], y - a[1] - u * d[1]; q = np.hypot(px, py)
        m = q < best - 1e-9; best = np.where(m, q, best); arc = np.where(m, s + u * L, arc); side = np.where(m, np.sign(d[1] * px - d[0] * py), side); s += L
    return best, arc, side


CLX, CLY = [-300, -80, -35, -28, 0, 8, 19, 33, 51, 63, 73.6, 81, 95, 117, 160, 300, 900], [10, 40, 54, 60, 62, 63, 67, 65, 61, 60, 57, 56, 48, 42, 36, 30, 20]
NBX, NBY = [0, 48, 53, 93, 113, 127, 160, 300, 900], [17, 17, 20, 20.5, 18, 9, 8, 4, -20]
SBX, SBY = [0, 34, 60, 80, 95, 130, 160, 300, 900], [-9, -9, -6.6, -5, -7.5, -8, -12, -26, -60]


_G = np.random.default_rng(8).uniform(-1, 1, (256, 256))


def vn(x, y):
    """Smooth value noise, -1 to 1."""
    i, j = np.floor(x).astype(int), np.floor(y).astype(int); u, v = x - i, y - j; u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    g = lambda a, b: _G[a & 255, b & 255]
    return (g(i, j) * (1 - u) + g(i + 1, j) * u) * (1 - v) + (g(i, j + 1) * (1 - u) + g(i + 1, j + 1) * u) * v


def ground_h(x, y):
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
    cl = np.interp(x, CLX, CLY); nb = np.interp(x, NBX, NBY); sb = np.interp(x, SBX, SBY)
    rough = .5 * np.sin(x * .31 + 1.3 * np.sin(y * .23)) * np.cos(y * .37 + .7) + .25 * np.sin(x * .83 + y * .61) + .15 * np.sin(y * 1.4 - x * .9)
    wild = 1.6 * np.sin(x * .061 + 1.1) * np.cos(y * .053) + 3.0 * np.sin(x * .017 + .4) * np.sin(y * .021 + 1)
    # north side: under the house, terrace behind it (drive), rock face, hillside
    west = sm(12, -2, x)
    drive = -1.45 + 0 * x
    lev = np.where(x < 12.5, (1 - west) * drive + west * (-8 + 16 * sm(34, 60, y) + rough), drive)
    under = np.where(x > 51.5, -12.2, -10.6 + 2.2 * sm(17, 45, y)) + .3 * rough
    k = np.where((x > 11) & (x < 51), sm(45.5, 47, y), np.where(x >= 51, np.where(x < 81, sm(33.4, 34.2, y), sm(26, 28 + 3 * sm(95, 115, x), y)), 1.0))
    k = np.where(x > 115, sm(0, 14, y - nb), k)
    north = under * (1 - k) + lev * k
    d = y - cl
    north = north + sm(0, 6, d) * (11 + 1.5 * rough) + np.maximum(d - 3, 0) * .30 + 22 * sm(20, 90, d) + (wild + rough) * sm(4, 40, d)
    # south bank and the road to the bridge
    q = sb - y
    south = -10.9 + 2.6 * sm(0, 5, q) + np.maximum(q, 0) * .055 + 26 * sm(60, 260, q) + 40 * sm(200, 600, q) + rough * sm(2, 12, q) + wild * sm(12, 60, q)
    rd = sm(24, 10.5, np.abs(x - 106 - .0009 * np.minimum(y + 10, 0) ** 2))
    south = south * (1 - rd) + (EN_ + np.maximum(q - 20, 0) * .03) * rd
    h = np.where(y > (nb + sb) / 2, north, south)
    bed = -11.6 - 1.1 * np.clip(1 - ((y - (nb + sb) / 2) / ((nb - sb) / 2 + 1e-6)) ** 2, 0, 1) + .35 * rough
    w = np.where(y > (nb + sb) / 2, nb - y, y - sb)
    h = np.where(w > -1, bed * sm(-1, 1.5, w) + h * (1 - sm(-1, 1.5, w)), h)
    # gorge below the falls
    df, sf, side = polydist(FALL, x, y)
    sd = df * side                                                             # + towards the gorge
    dg, s, _ = polydist(MID, x, y)
    fl = np.where(s < 56, -29.9, -39.6 - .075 * np.maximum(s - 68, 0)); fl = np.where(np.abs(s - 59) < 3, -29.9 + (s - 56) / 6 * -9.8, fl)
    hn = np.interp(s, [0, 20, 50, 70, 110, 300], [11, 14, 12, 12, 10, 11]); hs = np.interp(s, [0, 20, 54, 66, 100, 130], [11, 19, 27, 20, 14, 11])    # wide rock shelf on the south side of the pool
    ym = np.interp(x, [p[0] for p in MID][::-1], [p[1] for p in MID][::-1])
    e = np.maximum(dg - np.where(y > ym, hn, hs) + 2.4 * vn(x * .13 + 9, y * .13) + 1.0 * vn(x * .37, y * .37 + 5), 0)
    steep = np.interp(s, [0, 60, 110], [15.5, 11, 6])
    g = fl + .45 * rough + steep * sm(0, 13, e) + np.maximum(e - 3, 0) * np.interp(s, [0, 60, 120, 400], [.55, .55, .42, .32]) + (rough * 1.2 + .5 * wild) * sm(3, 14, e)
    st = 2.7; q = g / st + .5 * vn(x * .06, y * .06 + 3); fr = q - np.floor(q)                  # sandstone beds: treads and risers instead of a smooth slope
    g = g + (sm(.30, .58, fr) - fr) * st * (.75 + .25 * vn(x * .2, y * .2)) * sm(0, 2, e) * sm(44, 26, e) + (.45 * vn(x * .6, y * .6) + .22 * vn(x * 1.5, y * 1.5)) * sm(0, 2, e)
    m = sm(-7.5, -5.0, sd)
    rn = sm(14, 11, np.abs(x - 106)) * sm(22.2, 22.8, y) * sm(38, 31, y); h = np.maximum(h, h * (1 - rn) + -1.45 * rn)      # fill behind the north abutment of the road bridge
    return np.where(x < 70, np.minimum(h, h * (1 - m) + g * m), h)


EN_ = -1.0


def footprint(x, y, m=0.0):
    a = (x > 10.5 - m) & (x < 52 + m) & (y > -7 - m) & (y < 50.5 + m)
    b = (x > .5 - m) & (x < 17 + m) & (y > 37 - m) & (y < 61 + m)
    c = (x > 50 - m) & (x < 82 + m) & (y > 19 - m) & (y < 43 + m)
    d = (x > 26 - m) & (x < 116 + m) & (y > 40) & (y < np.interp(x, CLX, CLY) - .5)
    e = (x > 91 - m) & (x < 120 + m) & (y > -28 - m) & (y < 50)
    f = (x > -28 - m) & (x < 63.5 + m) & (y > -1 - m) & (y < 16.5 + m) & (x > -1 - m)
    g = (x > -28 - m) & (x < 2) & (y > 41 - m) & (y < 59.5 + m)
    return a | b | c | d | e | f | g


def wetness(x, y, z):
    """1 next to the water."""
    lev = np.where(z > -13, UP, np.where(z > -31, LOW, DEEP))
    dg, s, _ = polydist(MID, x, y); lev = np.where(z < -33, DEEP - .075 * np.maximum(s - 72, 0), lev)
    sb = np.interp(x, SBX, SBY); nb = np.interp(x, NBX, NBY)
    near = np.maximum(sm(24, 14, dg), sm(-6, 0, y - sb) * sm(4, -1, y - nb) * (x > 8))
    return near * sm(1.3, .15, z - lev)


def ground(M):
    c = coll('Ground', coll('Site'))
    a = np.linspace(-1, 1, 760)
    g = np.sign(a) * (np.abs(a) * .17 + np.abs(a) ** 3.4 * .83)
    X, Y = np.meshgrid(5 + g * 900, 8 + g * 900, indexing='ij')
    Z = ground_h(X, Y); n = len(a)
    V = np.stack([X, Y, Z], -1).reshape(-1, 3)
    I = np.arange(n * n).reshape(n, n)
    q = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4)
    me = mesh_np('Ground', V * F, np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]))
    me.attributes.new('wet', 'FLOAT', 'POINT').data.foreach_set('value', wetness(*V.T).astype(np.float32))
    smooth(me); link('Ground', me, M['ground'], c)
    # water surfaces
    w = coll('Water', coll('Site'))
    def flat(name, poly, z):
        me = bpy.data.meshes.new(name); me.from_pydata([(p[0] * F, p[1] * F, z * F) for p in poly], [], [tuple(range(len(poly)))])
        import bmesh
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=bm.faces); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        for f in bm.faces:
            if f.normal.z < 0: f.normal_flip()
        bm.to_mesh(me); bm.free(); link(name, me, M['water'], w)
    flat('Bear Run upper', [(x - .5, y) for x, y in FALL[1:-1]] + [(300, -70), (900, -100), (900, 60), (120, 24), (82, 24), (82, 33.6), (51, 33.6), (51, 19), (14, 19)], UP)
    flat('Bear Run pool', FALL2 + [(45, -42), (45, 26), (-20, 30)], LOW)
    P = np.array([(-34, -9)] + MID[4:], float); V, T = [], []
    for k, p in enumerate(P):
        d = P[min(k + 1, len(P) - 1)] - P[max(k - 1, 0)]; nrm = np.array([-d[1], d[0]]) / np.hypot(*d)
        s = np.hypot(*np.diff(np.array(MID[:4 + max(k, 1)], float), axis=0).T).sum(); z = DEEP - .075 * max(s - 72, 0)
        V += [(*(p + nrm * 26), z), (*(p - nrm * 26), z)]
        if k: b = 2 * k; T += [(b - 2, b - 1, b + 1), (b - 2, b + 1, b)]
    link('Bear Run lower', mesh_np('Bear Run lower', np.array(V) * F, np.array(T)), M['water'], w)


# ---------------------------------------------------------------- rocks

def resample(P, step):
    P = np.array(P, float); s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    u = np.linspace(0, s[-1], int(s[-1] / step) + 1)
    Q = np.stack([np.interp(u, s, P[:, 0]), np.interp(u, s, P[:, 1])], 1)
    for _ in range(3): Q[1:-1] = .25 * Q[:-2] + .5 * Q[1:-1] + .25 * Q[2:]
    return Q


def ledge(name, line, prof, M, c, amp=.7, step=.45, seed=0.0):
    """Stratified rock face: a profile (outward distance, z) swept along the edge of the fall, broken up by noise."""
    Q = resample(line, step); t = np.gradient(Q, axis=0); t /= np.hypot(*t.T)[:, None]; N = np.stack([t[:, 1], -t[:, 0]], 1)
    # densify the profile
    pr = np.array(prof, float); s = np.r_[0, np.cumsum(np.hypot(*np.diff(pr, axis=0).T))]; u = np.linspace(0, s[-1], int(s[-1] / step) + 1)
    pr = np.stack([np.interp(u, s, pr[:, 0]), np.interp(u, s, pr[:, 1])], 1)
    V = np.zeros((len(Q), len(pr), 3))
    for i, (q, n) in enumerate(zip(Q, N)):
        for j, (d, z) in enumerate(pr):
            back = min(1, max(0, (d + 9) / 6))
            p = Vector((q[0] * .23 + seed, q[1] * .23, z * 1.1))
            strata = mn.noise(Vector((q[0] * .07 + seed, q[1] * .07, math.floor(z * 1.3) * 7.7))) * 1.3
            big = mn.noise(p * .55) * 1.7
            e = (big + strata + .5 * mn.noise(p * 3)) * amp * (back if z > prof[3][1] - .4 else 1)
            zz = z + .22 * mn.noise(Vector((q[0] * .5, q[1] * .5, seed))) * (.4 if d < -1 else 1) + .10 * mn.noise(p * 6)
            V[i, j] = (*(q + n * (d + e)), zz)
    m, k = V.shape[:2]; I = np.arange(m * k).reshape(m, k)
    f = np.stack([I[:-1, :-1], I[:-1, 1:], I[1:, 1:], I[1:, :-1]], -1).reshape(-1, 4)
    v = V.reshape(-1, 3)
    me = mesh_np(name, v * F, np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]]))
    me.attributes.new('wet', 'FLOAT', 'POINT').data.foreach_set('value', np.maximum(wetness(*v.T), .75 * sm(.5, -2, v[:, 2] - pr[0, 1])).astype(np.float32))
    smooth(me); return link(name, me, M['rock'], c)


def rock_mesh(name, seed, sub=5, flat=.55):
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)
    for v in bm.verts:
        p = v.co.normalized(); s = Vector((seed * 3.1, seed * 1.7, seed * .9))
        q = Vector([math.copysign(abs(t) ** .62, t) for t in p]); q *= .80
        q *= 1 + .34 * mn.noise(p * 1.1 + s) + .13 * mn.noise(p * 2.7 + s)
        st = q.z * 5 + seed; q.x *= 1 + .10 * mn.noise(Vector((math.floor(st) * 3.3, seed, 0))); q.y *= 1 + .10 * mn.noise(Vector((math.floor(st) * 5.1, 0, seed)))
        q += p * (.035 * mn.noise(p * 7 + s) + .015 * mn.noise(p * 17 + s)); q.z *= flat
        v.co = q
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); smooth(me)
    return me


ROCKS = []


def rocks(M):
    c = coll('Rocks', coll('Site'))
    top = [(-13, UP - .55), (-7, UP - .35), (-3, UP - .2), (-.6, UP - .3), (.1, UP - .8), (.2, UP - 2.4), (-.3, UP - 3.2), (.3, UP - 3.6), (0, UP - 4.8), (-2.0, UP - 5.6), (-5.4, UP - 6.4), (-7.0, UP - 8.5), (-7.4, UP - 12), (-6.2, UP - 15.5), (-3.5, UP - 17.6), (-1.5, UP - 18.6), (2.5, UP - 20)]
    ledge('Falls ledge', FALL, top, M, c, .75, .45, 1.0)
    lo = [(-11, LOW - .5), (-6, LOW - .3), (-2, LOW - .2), (-.5, LOW - .3), (.1, LOW - .8), (.2, LOW - 1.9), (-.4, LOW - 2.4), (.2, LOW - 2.9), (-1.6, LOW - 4), (-4, LOW - 5.2), (-4.4, LOW - 8), (-2.5, LOW - 9.6), (2, LOW - 11)]
    ledge('Second falls ledge', FALL2, lo, M, c, .7, .45, 5.0)
    lib = [rock_mesh(f'Rock {k+1}', k * 1.37 + .5, 5 if k < 5 else 4, .62 if k % 2 else .45) for k in range(9)]
    rng = np.random.default_rng(39)
    def put(x, y, s, sink=.35, z=None, k=None, rot=None, st=(1, 1)):
        gz = float(ground_h(x, y)) if z is None else z
        me = lib[int(rng.integers(0, len(lib))) if k is None else k]
        o = link(f'Boulder {len(ROCKS):03d}', me, M['rock'], c, (x * F, y * F, (gz + s * (.45 - sink)) * F))
        o.scale = (s * F * rng.uniform(.9, 1.35) * st[0], s * F * rng.uniform(.8, 1.1) * st[1], s * F * rng.uniform(.8, 1.15))
        o.rotation_euler = (rng.normal(0, .10), rng.normal(0, .10), rng.uniform(0, 6.28) if rot is None else rot)
        ROCKS.append((x, y, gz + s * (.45 - sink), s))
    # the big boulders that carry the house, west of the piers and in front of the kitchen
    for x, y, s, z in [(-13, 9, 4.2, -27), (-27, 14, 5, -25), (-33, 20, 6, -21), (3, 14, 4, -22.5), (-3, 28, 3.6, -12), (14, 10, 3.2, -26), (5, 31, 7.2, -8.2), (9.5, 23, 6.0, -11.5), (-3.5, 35, 6.5, -8.5), (6.5, 14.5, 6.2, -15), (0, 23, 6.5, -14.5), (-9, 41, 7, -4.5), (-17, 47, 8.5, 0), (-26, 52, 9, 2.5), (-14, 30, 7.5, -13), (-24, 38, 8, -9), (-7, 15, 6, -22), (4, 7, 5.5, -24), (12, 4.5, 4.2, -26.5), (-19, 22, 7, -20), (8, 38, 5.5, -5.5)]:
        put(x, y, s, .4, z)
    put(17.2, 32.6, 2.6, .5, -.15, 1, .3, (1.35, 1)); put(20.4, 30.6, 1.7, .55, -.1, 3, 1.1, (1.3, 1))              # the hearth boulder inside the living room
    for x, y, s in [(33, -20, 5), (25, -25, 4.5), (15, -31, 5.5), (3, -34, 5), (-10, -37, 5.5), (12, -22, 2.4), (-2, -27, 2), (41, -21, 5), (-56, 3, 5), (-53, -8, 3.2), (-49, -26, 3.8), (-62, -14, 3.4), (-70, -8, 5), (-60, -32, 3), (-72, -34, 3.4), (-78, -24, 2.8), (-84, -40, 2.4), (-88, -22, 5), (-96, -34, 4), (-68, -46, 4), (-44, -42, 5), (-30, -46, 6), (-54, -48, 5)]:
        put(x, y, s, .42)
    for _ in range(520):                                                                                     # scattered along the stream and on the slopes
        x, y = rng.uniform(-190, 190), rng.uniform(-110, 130)
        if footprint(np.array(x), np.array(y), 2) or (x > 14 and -9 < y < 20 and rng.random() < .72) or (14 < x < 100 and 16 < y < 40) or np.hypot(x - VIEW[0], y - VIEW[1]) < 9: continue
        put(x, y, float(np.clip(rng.lognormal(.55, .6), .6, 6.5)), .42)
    print(len(ROCKS), 'rocks')


def falls(M):
    c = coll('Falls', coll('Site'))
    rng = np.random.default_rng(12)
    def curtain(name, line, a, b, z0, z1, seed):
        Q = resample(line, .2); t = np.gradient(Q, axis=0); t /= np.hypot(*t.T)[:, None]; N = np.stack([t[:, 1], -t[:, 0]], 1)
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(Q, axis=0).T))]; k = (s >= a) & (s <= b); Q, N, s = Q[k], N[k], s[k]
        H = z0 - z1; hs = np.r_[np.linspace(-3, 0, 6)[:-1], np.linspace(0, 1, 30) ** 1.6 * H]
        V, U, A = [], [], []
        for i, (q, n) in enumerate(zip(Q, N)):
            w = mn.noise(Vector((s[i] * .7 + seed, seed, 0)))
            for h in hs:
                d = .5 + .5 * w + h if h <= 0 else .5 + .5 * w + 2.3 * math.sqrt(h / 18) * (1 + .35 * w)
                z = z0 + .06 if h <= 0 else z0 + .06 - h
                V.append((*(q + n * d), z)); U.append((s[i] * F + seed, -(h) * F))
                e = min(1, (s[i] - s[0]) / .5, (s[-1] - s[i]) / .5); A.append(max(0, e) * (min(1, (h + 3) / 2.5) if h <= 0 else 1))
        m, k = len(Q), len(hs); I = np.arange(m * k).reshape(m, k)
        f = np.stack([I[:-1, :-1], I[:-1, 1:], I[1:, 1:], I[1:, :-1]], -1).reshape(-1, 4); tr = np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]])
        me = mesh_np(name, np.array(V) * F, tr); uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', np.array(U, np.float32)[tr.ravel()].ravel())
        me.attributes.new('fade', 'FLOAT', 'POINT').data.foreach_set('value', np.array(A, np.float32)); smooth(me); link(name, me, M['fall'], c)
        return Q + N * 2.6
    base = []
    # arc lengths along FALL: the ledge corner is near 19, the main lip runs from 24 to 42
    for k, (a, b) in enumerate(((25.6, 28.2), (29.3, 31.0), (32.0, 37.4), (38.3, 41.6), (42.6, 45.4))): base.append(curtain(f'Fall {k+1}', FALL, a, b, UP, LOW, k * 3.7))
    for k, (a, b) in enumerate(((9.5, 14.5), (15.6, 21), (22.5, 25.5), (28, 30.5))): base.append(curtain(f'Second fall {k+1}', FALL2, a, b, LOW, DEEP, 20 + k * 3.7))
    # foam where the water lands and on the lips
    for nm, sel, z in (('Foam upper', base[:5], LOW), ('Foam lower', base[5:], DEEP)):
        P = np.concatenate(sel); x0, y0 = P.min(0) - 14; x1, y1 = P.max(0) + 9
        xs, ys = np.arange(x0, x1, .6), np.arange(y0, y1, .6); X, Y = np.meshgrid(xs, ys, indexing='ij')
        d = np.min(np.hypot(X[..., None] - P[::4, 0], Y[..., None] - P[::4, 1]), -1); f = np.exp(-(d / 4.2) ** 1.4)
        I = np.arange(X.size).reshape(X.shape); q = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4)
        me = mesh_np(nm, np.stack([X, Y, np.full_like(X, z + .06)], -1).reshape(-1, 3) * F, np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]))
        me.attributes.new('fade', 'FLOAT', 'POINT').data.foreach_set('value', f.ravel().astype(np.float32)); link(nm, me, M['foam'], c)


# ---------------------------------------------------------------- forest

TRUNKS = []


def species(M):
    lib = {}
    rng = np.random.default_rng(1937)
    for k, (h, rx, rz, cz, br, lf) in enumerate([(8.0, 6.2, 7.6, 15.5, .28, 46000), (6.0, 6.9, 6.8, 12.8, .31, 50000), (10, 5.2, 7.2, 18.0, .25, 40000)]):
        p, a = colonise(rng, crown(rng, 1250, cz, rx, rz, -.85, .25), trunk(rng, h, .5, .06), .5, 4.5, 1.0, .16, 5000)
        lib[f'forest_{k+1}'] = tree_mesh(f'Forest tree {k+1}', rng, p, a, br, lf, .225, OVAL)
    p, a = colonise(rng, crown(rng, 420, 4.8, 2.3, 3.1, -.9, .1), trunk(rng, 1.7, .3, .08), .3, 2.6, .6, .15, 2500)
    lib['young'] = tree_mesh('Young beech', rng, p, a, .065, 10000, .13, OVAL, .005, .38)
    p, a = colonise(rng, crown(rng, 320, 1.0, 1.35, .95, -.95, .0), trunk(rng, .3, .16, .08), .16, 1.5, .33, .05, 2500)
    lib['rhodo'] = tree_mesh('Rhododendron bush', rng, p, a, .035, 6000, .135, OVAL, .005, .22)
    return lib


def seen(x, y):
    """Keep the classic view from the south-west path to the house free of trees."""
    ex, ey = VIEW[0], VIEW[1]; dx, dy = x - ex, y - ey; r = np.hypot(dx, dy); a = np.degrees(np.arctan2(dy, dx))
    return (r < 165) & (a > 12) & (a < 48) & (r > 5)


VIEW = (-90, -58)


def trees(M):
    c = coll('Trees', coll('Site'))
    lib = species(M); rng = np.random.default_rng(11); i = 0; pts = []
    def add(sp, x, y, s=1.0, tone=None):
        nonlocal i
        i += 1; w, l = lib[sp]; z = float(ground_h(x, y)); tone = float(np.clip(rng.normal(.46, .17), 0, .93)) if tone is None else tone; rot = rng.uniform(0, 6.28)
        for me, mat, nm in ((w, M['bark'], 'wood'), (l, M['rhodo' if sp == 'rhodo' else 'leaf'], 'leaves')):
            o = link(f'{sp} {i:03d} {nm}', me, mat, c, (x * F, y * F, (z - .1) * F)); o.scale = (s, s, s * (1 + .06 * math.sin(i * 2.3))); o.rotation_euler = (0, 0, rot); o.color = (tone,) * 3 + (1,)
        pts.append((x, y)); TRUNKS.append((x, y, (1.1 if sp.startswith('forest') else .35) * s))
    # two trees grow through the beams over the drive
    add('forest_3', 58.35, 44.0, .92, .5); add('forest_1', 71.5, 37.3, .95, .62)
    for sp, x, y, s, t in [('forest_2', -58, 40, 1.0, .5), ('forest_1', 128, 32, 1.05, .4), ('forest_3', 88, 62, 1.0, .6), ('forest_2', 40, 82, 1.0, .5), ('forest_1', 10, 78, 1.05, .35), ('forest_3', -22, 76, 1.1, .55), ('forest_2', 52, -36, 1.0, .55), ('forest_1', 78, -28, 1.0, .4), ('forest_3', 122, -26, 1.05, .6), ('young', 66, -17, 1.1, .7), ('young', 91, 33, .9, .75), ('forest_1', -118, -58, 1.0, .5), ('forest_2', -122, -34, 1.0, .6), ('young', -98, -62, 1.1, .72)]:
        add(sp, x, y, s, t)
    def scatter(n, x0, x1, y0, y1, dmin, kinds, sc=(.85, 1.2), test=None):
        k = 0
        for _ in range(n * 40):
            if k >= n: break
            x, y = rng.uniform(x0, x1), rng.uniform(y0, y1); a = (np.array(x), np.array(y))
            if footprint(*a, 7 if kinds[0] != 'rhodo' else 2.5): continue
            h = float(ground_h(x, y))
            if x > 8 and h < -9.6 or x <= 8 and h < (-27 if x > -40 else -36): continue                         # not in the water
            if seen(*a) and (kinds[0] != 'rhodo' or rng.random() < .5): continue
            if test and not test(x, y): continue
            if min((x - p) ** 2 + (y - q) ** 2 for p, q in pts) < dmin ** 2: continue
            add(str(rng.choice(kinds)), x, y, rng.uniform(*sc)); k += 1
    F3 = ['forest_1', 'forest_2', 'forest_3']
    scatter(130, -210, 240, -160, 190, 14.5, F3)
    scatter(210, -440, 480, -420, 440, 19, F3, (1.0, 1.35), lambda x, y: abs(x - 10) > 190 or abs(y - 15) > 150)
    scatter(170, -800, 800, -760, 760, 30, F3, (1.3, 1.8), lambda x, y: abs(x) > 420 or abs(y) > 400)
    scatter(60, -150, 190, -100, 120, 9, ['young'], (.7, 1.25))
    scatter(210, -150, 190, -100, 120, 5, ['rhodo'], (.8, 1.6))
    scatter(170, -360, 380, -330, 330, 12, ['rhodo'], (2.6, 4.8), lambda x, y: abs(x - 10) > 150 or abs(y - 15) > 110)
    print(i, 'trees and shrubs')


def fern_patch(name, rng, n=5):
    P, D, R = [], [], []
    for _ in range(n):
        c = rng.uniform(-.42, .42, 2); h = rng.uniform(.25, .5); tone = rng.uniform(0, 1)
        for a in np.linspace(0, 6.28, 9, endpoint=False) + rng.uniform(0, 1):
            d = np.array([math.cos(a), math.sin(a)])
            for t in np.linspace(.12, 1, 13):
                r = t * h; z = h * .85 * math.sin(t * 2.3) + .02
                for s in (-1, 1): P.append((*(c + d * r), z)); D.append((*(np.array([-d[1], d[0]]) * s + d * .4), -.15)); R.append(tone)
    return leaf_cloud(name, rng, np.array(P), np.array(D), .085, OVAL, np.clip(np.array(R) + rng.normal(0, .1, len(R)), 0, 1))


def carpet(name, g, sc, children, c, rng):
    """Patches laid on the slope: each instancer face follows the ground."""
    x, y = g[:, 0] / F, g[:, 1] / F; e = .7
    z = ground_h(x, y); gx = (ground_h(x + e, y) - ground_h(x - e, y)) / (2 * e); gy = (ground_h(x, y + e) - ground_h(x, y - e)) / (2 * e)
    k = (np.hypot(gx, gy) < .9) & (wetness(x, y, z) < .1)
    g, z, gx, gy, sc = g[k], z[k], gx[k], gy[k], sc[k]; r = rng.uniform(0, 6.28, len(g)); pick = rng.integers(0, len(children), len(g))
    for j, (me, mat) in enumerate(children):
        s = pick == j; q = sc[s] * .5; ca, sa = np.cos(r[s]) * q, np.sin(r[s]) * q; n = s.sum()
        cor = []
        for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            dx, dy = a * ca - b * sa, a * sa + b * ca
            cor.append(np.stack([g[s, 0] + dx, g[s, 1] + dy, z[s] * F + .012 + dx * gx[s] + dy * gy[s]], 1))
        V = np.stack(cor, 1).reshape(-1, 3)
        em = bpy.data.meshes.new(f'{name} emitter {j+1}'); em.vertices.add(n * 4); em.loops.add(n * 4); em.polygons.add(n)
        em.vertices.foreach_set('co', V.astype(np.float32).ravel()); em.loops.foreach_set('vertex_index', np.arange(n * 4, dtype=np.int32)); em.polygons.foreach_set('loop_start', np.arange(0, n * 4, 4, dtype=np.int32)); em.update(calc_edges=True)
        eo = link(f'{name} emitter {j+1}', em, None, c); ch = link(f'{name} patch {j+1}', me, mat, c); ch.parent = eo
        eo.instance_type, eo.use_instance_faces_scale = 'FACES', True; eo.show_instancer_for_render = eo.show_instancer_for_viewport = False
    return len(g)


def cover(M):
    c = coll('Undergrowth', coll('Site')); rng = np.random.default_rng(3)
    pat = []
    for k in range(4):
        n = 190; q = np.column_stack([rng.uniform(-.55, .55, (n, 2)), rng.uniform(.008, .05, n)]); a = rng.uniform(0, 6.28, n)
        pat.append((leaf_cloud(f'Litter patch {k}', rng, q, np.column_stack([np.cos(a), np.sin(a), rng.normal(0, .2, n)]), .085, OVAL, rng.uniform(0, 1, n)), M['litter']))
    def pts(n, ex, m): 
        q = rng.uniform(-1, 1, (n, 2)) * ex + [2, 2]; return q[~footprint(q[:, 0] / F, q[:, 1] / F, m)]
    g = pts(17000, 44, .5); a = carpet('Leaf litter', g, rng.uniform(.8, 1.3, len(g)), pat, c, rng)
    g = pts(9000, 42, 1.2); d = np.sin(g[:, 0] * .31 + 1) * np.sin(g[:, 1] * .27) + rng.normal(0, .35, len(g)); g = g[d > .15]
    b = carpet('Ferns', g, rng.uniform(.8, 1.7, len(g)), [(fern_patch(f'Fern patch {k}', rng), M['fern']) for k in range(4)], c, rng)
    # potted greenery of the hatch planter and of the roof planter
    P = np.concatenate([np.column_stack([rng.uniform(47.9, 50.3, 900), rng.uniform(8.5, 14, 900), .95 + rng.uniform(0, 1, 900) ** 2 * .9]), np.column_stack([rng.uniform(34.4, 38.9, 1500), rng.uniform(33.5, 40, 1500), 18.85 + rng.uniform(0, 1, 1500) ** 2 * 1.1])])
    link('Planters', leaf_cloud('Planters', rng, P * F, np.column_stack([rng.normal(0, 1, (len(P), 2)), rng.uniform(.2, 1.4, len(P))]), .10, OVAL, rng.uniform(0, 1, len(P))), M['fern'], c)
    print(a, 'litter patches,', b, 'fern patches')


def cameras():
    camera('1 Falls', (VIEW[0], VIEW[1], -17.5), (6, -1, -14.5), 27, .0)
    camera('2 Stream', (-31, -26, -23.5), (17, 4, -9), 24, .0)
    camera('3 Bridge', (103, -4, 4.3), (45, 18, 4.3), 24, .03)
    camera('4 Living room', (45.0, 33.5, 5.0), (19, 9.5, 3.6), 18, .0)
    camera('5 Dusk', (-56, -36, -19.0), (14, 4, -6.0), 32, .0)
    camera('6 Master terrace', (31, -2.5, F2_ + 5.2), (30, 40, F2_ + 6), 21, .0)
    camera('7 Hearth', (33, 21, 4.9), (14, 34, 3.2), 24, .0)
    camera('8 Drive', (88, 47, 4.0), (40, 45, 5), 22, .0)
    camera('9 Aerial', (-60, -110, 95), (28, 20, 0), 28, .0)
    bpy.context.scene.camera = bpy.data.objects['1 Falls']


F2_ = 9.2


def light_viewport():
    for o in coll('Undergrowth', coll('Site')).objects: o.hide_viewport = True
    for o in coll('Trees', coll('Site')).objects:
        o.hide_viewport = math.hypot(o.location.x - 10, o.location.y - 5) > 34 or o.name.endswith('leaves')
