"""Site: ground, river, procedural trees (space colonisation), grass, leaf litter, sky, cameras. Metres unless noted."""
from common import *
from house import L, W, TX0, TX1, TY0, FL


def ground_h(x, y):
    """Ground height (feet in, feet out), numpy friendly."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    h = .72 * np.exp(-((x - 16.6) / 15) ** 2 - ((y + 28) / 9) ** 2)                       # mound at the lower stair
    s = np.clip((-y - 60) / 130, 0, 1); h = h - 8.5 * s * s * (3 - 2 * s)                  # down to the river (south)
    n = np.clip((y - 70) / 300, 0, 1); h = h + 9 * n * n                                   # gentle rise to the north
    d = np.clip(np.hypot(x - 35, y - 5) / 90 - .55, 0, 1)
    return h + d * (.8 * np.sin(x * .043 + 1.3) * np.cos(y * .037) + .35 * np.sin(x * .11 + y * .09)) + .05 * np.sin(x * .7) * np.sin(y * .6 + 1)


def under(x, y, m=0.0):
    """Inside the footprint of the house or of the terrace (feet, margin m)."""
    a = (x > -m) & (x < L + m) & (y > -m) & (y < W + m)
    return a | ((x > TX0 - m) & (x < TX1 + m) & (y > TY0 - m) & (y < m))


def ground(M):
    c = coll('Ground', coll('Site'))
    a = np.linspace(-1, 1, 420)
    g = np.sign(a) * (np.abs(a) * .25 + np.abs(a) ** 3 * .75)
    X, Y = np.meshgrid(35 + g * 900, g * 900, indexing='ij')
    Z = ground_h(X, Y)
    n = len(a)
    V = np.stack([X, Y, Z], -1).reshape(-1, 3) * F
    I = np.arange(n * n).reshape(n, n)
    q = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4)
    me = mesh_np('Ground', V, np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]))
    x, y = X.ravel(), Y.ravel()
    dx = np.maximum(np.maximum(-x, x - L), 0); dy = np.maximum(np.maximum(-y, y - W), 0)
    d1 = np.hypot(dx, dy)
    d2 = np.hypot(np.maximum(np.maximum(TX0 - x, x - TX1), 0), np.maximum(np.maximum(TY0 - y, y), 0))
    dirt = np.clip(1 - np.minimum(d1, d2) / 2.0, 0, 1) * .9
    for tx, ty, r in TRUNKS:
        dirt = np.maximum(dirt, .8 * np.exp(-((x - tx) ** 2 + (y - ty) ** 2) / r ** 2))
    dirt = np.maximum(dirt, np.clip((-y - 95) / 60, 0, .85)); dirt = np.maximum(dirt, np.clip((y - 95) / 60, 0, .7))
    me.attributes.new('dirt', 'FLOAT', 'POINT').data.foreach_set('value', dirt.astype(np.float32))
    smooth(me)
    link('Ground', me, M['ground'], c)
    quad('Fox River', [(-900, -480, -6.6), (900, -480, -6.6), (900, -165, -6.6), (-900, -165, -6.6)], M['water'], c)


# ---------------------------------------------------------------- trees

def colonise(rng, att, trunk, D, di, dk, up=.12, cap=9000):
    pos = np.zeros((cap + 4000, 3)); par = np.full(cap + 4000, -1); kids = np.zeros(cap + 4000, int)
    n = len(trunk); pos[:n] = trunk; par[1:n] = np.arange(n - 1); kids[:n - 1] = 1
    def near(P):
        d = ((att[:, None] - P[None]) ** 2).sum(-1); i = d.argmin(1)
        return i, d[np.arange(len(att)), i]
    ni, nd = near(pos[:n])
    for _ in range(400):
        act = nd < di * di
        if not len(att) or n > cap: break
        if not act.any():
            act = nd <= nd.min() + 1e-9
        idx = ni[act]
        v = att[act] - pos[idx]; v /= np.linalg.norm(v, axis=1)[:, None] + 1e-9
        s = np.zeros((n, 3)); np.add.at(s, idx, v)
        src = np.unique(idx); src = src[kids[src] < 4]
        if not len(src): break
        d = s[src]; d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9
        d += rng.normal(0, .17, d.shape) + [0, 0, up]
        new = pos[src] + D * d / np.linalg.norm(d, axis=1)[:, None]
        keep = np.array([((pos[:n] - p) ** 2).sum(1).min() > (.45 * D) ** 2 for p in new])
        if not keep.any():
            kids[src] = 9
            continue
        kids[src[~keep]] += 2
        new, src = new[keep], src[keep]
        m = len(new); pos[n:n + m] = new; par[n:n + m] = src; kids[src] += 1
        i2, d2 = near(new)
        b = d2 < nd; ni = np.where(b, i2 + n, ni); nd = np.where(b, d2, nd)
        n += m
        k = nd > dk * dk; att, ni, nd = att[k], ni[k], nd[k]
    return pos[:n], par[:n]


def tree_mesh(name, rng, pos, par, base_r, leaves, leaf_size, tmpl, tip=.007, twig=.45, expo=2.35):
    n = len(pos)
    ch = [[] for _ in range(n)]
    for i in range(1, n): ch[par[i]].append(i)
    r = np.full(n, tip)
    for i in range(n - 1, -1, -1):
        if ch[i]: r[i] = sum(r[k] ** expo for k in ch[i]) ** (1 / expo)
    r = tip + (r - tip) * (base_r - tip) / (r[0] - tip)
    r = np.maximum(r, tip)
    for _ in range(2):                                              # soften the kinks
        q = pos.copy()
        for i in range(1, n):
            if ch[i]: q[i] = .5 * pos[i] + .25 * pos[par[i]] + .25 * pos[max(ch[i], key=lambda k: r[k])]
        pos = q
    r = r * (1 + .75 * np.exp(-(pos[:, 2] - pos[0, 2]) / .45))      # root flare
    V, T, o = [], [], 0
    def sweep(P, R, ns):
        nonlocal o
        m = len(P)
        t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1)[:, None] + 1e-9
        a = np.cross(t[0], [.3, .9, .2]); a /= np.linalg.norm(a)
        ang = np.arange(ns) * 2 * np.pi / ns; ca, sa = np.cos(ang)[:, None], np.sin(ang)[:, None]
        rows = []
        for k in range(m):
            a = a - t[k] * a.dot(t[k]); a /= np.linalg.norm(a) + 1e-9
            rows.append(P[k] + R[k] * (ca * a + sa * np.cross(t[k], a)))
        V.append(np.concatenate(rows))
        i = np.arange(ns); j = (i + 1) % ns
        for k in range(m - 1):
            A, B = o + k * ns, o + (k + 1) * ns
            T.append(np.stack([A + i, A + j, B + j], 1)); T.append(np.stack([A + i, B + j, B + i], 1))
        o += m * ns
    stack = [(0, [])]
    while stack:
        i, pre = stack.pop()
        chain = pre + [i]
        while ch[i]:
            k = max(ch[i], key=lambda z: r[z])
            stack += [(z, [i]) for z in ch[i] if z != k]
            i = k; chain.append(i)
        R = r[chain].copy()
        if pre: R[0] = min(R[0], R[1] * 1.15)
        sweep(pos[chain], R, 18 if R.max() > .18 else 9 if R.max() > .06 else 5 if R.max() > .02 else 4)
    # twigs with leaves on the thin branches
    thin = np.where(r < tip * 3.2)[0]; thin = thin[par[thin] >= 0]
    per = 7
    nt = max(1, leaves // per)
    at = rng.choice(thin, nt)
    d = pos[at] - pos[par[at]]; d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9
    d = d * .5 + rng.normal(0, .62, d.shape) + [0, 0, .10]; d /= np.linalg.norm(d, axis=1)[:, None]
    ln = twig * rng.uniform(.5, 1.25, nt)
    e = pos[at] + d * ln[:, None] - np.array([0, 0, .12]) * ln[:, None]
    s1 = np.cross(d, [.21, .33, .92]); s1 /= np.linalg.norm(s1, axis=1)[:, None]; s2 = np.cross(d, s1)
    w = .0035
    V.append(np.stack([pos[at] + s1 * w, pos[at] - .5 * s1 * w + .87 * s2 * w, pos[at] - .5 * s1 * w - .87 * s2 * w, e], 1).reshape(-1, 3))
    b = o + np.arange(nt)[:, None] * 4
    T.append(np.concatenate([b + [0, 1, 3], b + [1, 2, 3], b + [2, 0, 3]]))
    wood_me = mesh_np(name + ' wood', np.concatenate(V), np.concatenate(T)); smooth(wood_me)
    u = np.tile((np.arange(per) + .6) / per, nt)[:, None]
    k = np.repeat(np.arange(nt), per)
    lp = pos[at][k] * (1 - u) + e[k] * u
    out = d[k] * .45 + rng.normal(0, .55, (len(k), 3))
    clus = rng.uniform(0, 1, nt)[k]                                  # leaves of one twig share a tone
    lv = leaf_cloud(name + ' leaves', rng, lp, out, leaf_size, tmpl, .55 * clus + .45 * rng.uniform(0, 1, len(k)))
    return wood_me, lv


MAPLE = (np.array([(0, 0, 0), (.16, .10, .02), (.50, .16, -.06), (.27, .36, .03), (.44, .66, -.05), (.14, .60, .03), (0, 1.0, -.09), (-.14, .60, .03), (-.44, .66, -.05), (-.27, .36, .03), (-.50, .16, -.06), (-.16, .10, .02), (0, .36, .05)]),
         np.array([(12, k, (k + 1) % 12) for k in range(12)]))
OVAL = (np.array([(0, 0, 0), (.27, .42, -.05), (0, 1, -.10), (-.27, .42, -.05), (0, .45, .05)]), np.array([(4, 0, 1), (4, 1, 2), (4, 2, 3), (4, 3, 0)]))


def leaf_cloud(name, rng, p, dirs, size, tmpl, rnd, flat=0.0):
    tv, tt = tmpl
    n = len(p)
    y = dirs / (np.linalg.norm(dirs, axis=1)[:, None] + 1e-9)
    up = rng.normal(0, .55, (n, 3)) + [0, 0, 1.0]
    x = np.cross(y, up); x /= np.linalg.norm(x, axis=1)[:, None] + 1e-9
    z = np.cross(x, y)
    s = size * rng.uniform(.6, 1.2, n)[:, None, None]
    V = p[:, None] + s * (tv[None, :, 0:1] * x[:, None] + tv[None, :, 1:2] * y[:, None] + tv[None, :, 2:3] * z[:, None])
    T = (np.arange(n)[:, None, None] * len(tv) + tt[None]).reshape(-1, 3)
    return mesh_np(name, V.reshape(-1, 3), T, np.repeat(rnd, len(tt)))


def crown(rng, n, cz, rx, rz, low=-.55, hollow=.35):
    """Attraction points in an ellipsoid, denser near the surface."""
    out = []
    while len(out) < n:
        v = rng.normal(0, 1, 3); v /= np.linalg.norm(v)
        q = v * rng.uniform(hollow ** 3, 1) ** (1 / 3)
        lump = 1 + .16 * math.sin(3 * math.atan2(v[1], v[0]) + 1.7) + .10 * math.sin(5 * v[2] + 2 * v[0])
        if q[2] > low: out.append((q[0] * rx * lump, q[1] * rx * lump, cz + q[2] * rz))
    return np.array(out)


def trunk(rng, h, D, lean=.05):
    k = int(h / D) + 1
    w = np.cumsum(rng.normal(0, lean * D, (k, 2)), 0)
    return np.column_stack([w, np.linspace(-.25, h, k)])


HERO = (44.0, -16.5)                                                # black maple next to the terrace (feet)
TRUNKS = [(HERO[0], HERO[1], 6.0)]


def species(M):
    """Tree library; every tree of the site is an instance of one of these meshes."""
    lib = {}
    rng = np.random.default_rng(1951)
    # wide-spreading old maple with low limbs
    p, a = colonise(rng, crown(rng, 2600, 9.6, 9.4, 7.4, -.75, .30), trunk(rng, 2.6, .42, .04), .42, 4.2, .85, .05)
    lib['maple_old'] = tree_mesh('Old maple', rng, p, a, .50, 76000, .135, MAPLE)
    for k, (h, rx, rz, cz, br, lf) in enumerate([(7.0, 4.6, 7.5, 14.5, .27, 34000), (5.0, 5.4, 6.4, 11.5, .30, 38000), (8.5, 3.8, 7.0, 16.5, .23, 26000)]):
        p, a = colonise(rng, crown(rng, 1250, cz, rx, rz, -.85, .25), trunk(rng, h, .5, .07), .5, 4.5, 1.0, .16, 5000)
        lib[f'forest_{k+1}'] = tree_mesh(f'Forest tree {k+1}', rng, p, a, br, lf, .19, OVAL)
    p, a = colonise(rng, crown(rng, 420, 4.6, 1.9, 2.9, -.9, .1), trunk(rng, 1.7, .3, .06), .3, 2.6, .6, .2, 2500)
    lib['young'] = tree_mesh('Young maple', rng, p, a, .065, 9000, .125, MAPLE, .005, .35)
    p, a = colonise(rng, crown(rng, 300, 1.05, 1.15, 1.0, -.95, .0), trunk(rng, .3, .16, .05), .16, 1.5, .33, .15, 2500)
    lib['shrub'] = tree_mesh('Shrub', rng, p, a, .03, 6500, .085, OVAL, .004, .25)
    return lib


def plant(lib, M, sp, x, y, s, rot, tone, c, idx):
    w, l = lib[sp]
    z = float(ground_h(x, y)) * F
    for me, mat, nm in ((w, M['bark'], 'wood'), (l, M['leaf'], 'leaves')):
        o = link(f'{sp} {idx:03d} {nm}', me, mat, c, (x * F, y * F, z))
        o.scale = (s, s, s * (1 + .06 * math.sin(idx * 2.3)))
        o.rotation_euler = (0, 0, rot)
        o.color = (tone, tone, tone, 1)


def trees(M):
    c = coll('Trees', coll('Site'))
    lib = species(M)
    rng = np.random.default_rng(7)
    i = 0
    def add(sp, x, y, s=1.0, tone=None, rot=None):
        nonlocal i
        i += 1
        plant(lib, M, sp, x, y, s, rng.uniform(0, 6.28) if rot is None else rot, float(np.clip(rng.normal(.52, .2), 0, 1)) if tone is None else tone, c, i)
        TRUNKS.append((x, y, 5.0 * s))
    add('maple_old', *HERO, 1.0, .60, 0.6)
    # individually placed neighbours of the house
    for sp, x, y, s, t in [('forest_2', -34, 22, .95, .50), ('young', -30, -14, 1.1, .82), ('forest_1', 122, 34, 1.0, .40), ('forest_2', 102, -12, 1.0, .72),
                           ('young', 86, 6, 1.15, .30), ('forest_3', -50, -48, 1.0, .46), ('maple_old', 112, 88, .85, .35), ('young', 47, 60, 1.2, .75), ('forest_1', 14, 74, 1.0, .62), ('forest_3', 47, 82, 1.05, .34)]:
        add(sp, x, y, s, t)
    pts = [(t[0], t[1]) for t in TRUNKS]
    def scatter(n, x0, x1, y0, y1, dmin, kinds, sc=(.8, 1.2), ok=lambda x, y: True):
        k = 0
        for _ in range(n * 40):
            if k >= n: break
            x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
            if not ok(x, y) or min((x - a) ** 2 + (y - b) ** 2 for a, b in pts) < dmin ** 2: continue
            pts.append((x, y)); k += 1
            add(rng.choice(kinds), x, y, rng.uniform(*sc))
    F3 = ['forest_1', 'forest_2', 'forest_3']
    scatter(70, -230, 330, 95, 250, 15, F3 + ['forest_2'])                                      # woods to the north
    scatter(60, -420, 480, 250, 420, 22, F3, (1.0, 1.4))
    scatter(26, 125, 330, -120, 95, 17, F3)                                                     # east
    scatter(24, -330, -150, -140, 95, 20, F3)                                                   # west, beyond the meadow
    scatter(26, -60, 330, -160, -100, 17, F3 + ['young'])                                       # river bank
    scatter(80, -500, 560, -640, -490, 18, F3, (1.0, 1.4))                                      # far bank
    scatter(80, -220, 300, 84, 150, 6, ['shrub', 'shrub', 'young'], (.8, 1.7))
    scatter(26, 105, 200, -70, 84, 7, ['shrub'], (.8, 1.6))
    scatter(30, -200, -110, -110, 84, 8, ['shrub'], (.8, 1.8))
    # tall thickets close the view under the crowns
    T = ['shrub']
    scatter(150, -330, 420, 170, 330, 9, T, (3.2, 5.5))
    scatter(60, 190, 340, -110, 170, 10, T, (2.8, 5.0))
    scatter(60, -340, -215, -150, 170, 11, T, (2.8, 5.0))
    scatter(140, -560, 620, -590, -485, 9, T, (3.5, 6.5))
    scatter(60, -500, 560, -900, -640, 20, F3, (1.3, 1.8))
    print(i, 'trees and shrubs')


# ---------------------------------------------------------------- grass and litter: patches instanced on small faces

def emitter(name, pts, rot, sc, children, c, rng):
    """One instancer per patch variant: faces carry position, rotation and scale."""
    pick = rng.integers(0, len(children), len(pts))
    for k, (me, mat) in enumerate(children):
        s = pick == k
        p, r, q = pts[s], rot[s], sc[s] * .5
        ca, sa = np.cos(r) * q, np.sin(r) * q
        cor = [np.stack([a * ca - b * sa, a * sa + b * ca, np.zeros_like(ca)], 1) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        V = np.stack([p + o for o in cor], 1).reshape(-1, 3)
        em = bpy.data.meshes.new(f'{name} emitter {k+1}')
        n = len(p)
        em.vertices.add(n * 4); em.loops.add(n * 4); em.polygons.add(n)
        em.vertices.foreach_set('co', V.astype(np.float32).ravel())
        em.loops.foreach_set('vertex_index', np.arange(n * 4, dtype=np.int32))
        em.polygons.foreach_set('loop_start', np.arange(0, n * 4, 4, dtype=np.int32))
        em.update(calc_edges=True)
        e = link(f'{name} emitter {k+1}', em, None, c)
        ch = link(f'{name} patch {k+1}', me, mat, c)
        ch.parent = e
        e.instance_type, e.use_instance_faces_scale = 'FACES', True
        e.show_instancer_for_render = e.show_instancer_for_viewport = False


def grass_patch(name, rng, n, h):
    p = rng.uniform(-.56, .56, (n, 2)); a = rng.uniform(0, 6.28, n)
    H = h * rng.uniform(.45, 1.25, n); b = H * rng.uniform(.1, .75, n); w = rng.uniform(.0018, .0034, n)
    dx, dy = np.cos(a), np.sin(a)
    P = lambda t, s, z: np.stack([p[:, 0] + dx * b * t - dy * w * s, p[:, 1] + dy * b * t + dx * w * s, H * z], 1)
    V = np.stack([P(0, -1, -.1), P(0, 1, -.1), P(.35, -.8, .6), P(.35, .8, .6), P(1, 0, 1)], 1).reshape(-1, 3)
    o = np.arange(n)[:, None, None] * 5
    T = (o + np.array([[(0, 1, 3), (0, 3, 2), (2, 3, 4)]])).reshape(-1, 3)
    return mesh_np(name, V, T, np.repeat(rng.uniform(0, 1, n) ** 1.3, 3))


def cover(M):
    c = coll('Grass and leaves', coll('Site'))
    rng = np.random.default_rng(3)
    g = np.stack(np.meshgrid(np.arange(-31, 47, .92), np.arange(-31, 32, .92), indexing='ij'), -1).reshape(-1, 2)
    g = g + rng.uniform(-.2, .2, g.shape)
    x, y = g[:, 0] / F, g[:, 1] / F
    keep = ~under(x, y, .4)
    for tx, ty, r in TRUNKS: keep &= (x - tx) ** 2 + (y - ty) ** 2 > (r * .35) ** 2
    g, x, y = g[keep], x[keep], y[keep]
    P = np.column_stack([g, ground_h(x, y) * F])
    emitter('Grass', P, rng.uniform(0, 6.28, len(g)), rng.uniform(.85, 1.25, len(g)), [(grass_patch(f'Grass patch {k}', rng, 2300, .085), M['grass']) for k in range(3)], c, rng)
    # fallen leaves: dense under the crowns, thin elsewhere
    pat = []
    for k in range(4):
        n = 230
        q = np.column_stack([rng.uniform(-.55, .55, (n, 2)), rng.uniform(.012, .06, n)])
        a = rng.uniform(0, 6.28, n)
        pat.append((leaf_cloud(f'Litter patch {k}', rng, q, np.column_stack([np.cos(a), np.sin(a), rng.normal(0, .22, n)]), .082, MAPLE, rng.uniform(0, 1, n)), M['litter']))
    q = np.column_stack([rng.uniform(-34, 50, 24000), rng.uniform(-34, 36, 24000)])
    x, y = q[:, 0] / F, q[:, 1] / F
    den = np.full(len(q), .10)
    for tx, ty, r in TRUNKS:
        R = 34 if (tx, ty) == HERO else 4.2 * r
        den = np.maximum(den, .62 * np.exp(-((x - tx) ** 2 + (y - ty) ** 2) / R ** 2))
    k = (rng.uniform(0, 1, len(q)) < den) & ~under(x, y, .3)
    q, x, y = q[k], x[k], y[k]
    emitter('Leaf litter', np.column_stack([q, ground_h(x, y) * F + .01]), rng.uniform(0, 6.28, len(q)), rng.uniform(.8, 1.3, len(q)), pat, c, rng)
    # a few leaves blown onto the terrace and the stairs
    n = 130
    x = TX0 + 1 + (TX1 - TX0 - 2) * rng.uniform(0, 1, n) ** .6; y = TY0 + 1 + (-TY0 - 2.5) * rng.uniform(0, 1, n)
    ok = ~((x > 10) & (x < 23.3) & (y > -8))
    p = np.column_stack([x, y, np.full(n, 2.9167 + .03)])[ok] * F
    a = rng.uniform(0, 6.28, len(p))
    link('Leaves on the terrace', leaf_cloud('Leaves on the terrace', rng, p, np.column_stack([np.cos(a), np.sin(a), np.zeros(len(p))]), .085, MAPLE, rng.uniform(0, 1, len(p))), M['litter'], c)
    print(len(P), 'grass patches,', len(q), 'litter patches')


# ---------------------------------------------------------------- light and cameras

def sun_sky(az, el, sun=5.0, sky=.16, turb=1.0):
    """az: degrees clockwise from north; el: elevation."""
    s = bpy.context.scene
    w = s.world or bpy.data.worlds.new('World'); s.world = w; w.name = 'Sky'
    w.use_nodes = True
    t = w.node_tree; t.nodes.clear()
    k = t.nodes.new('ShaderNodeTexSky'); k.sky_type = 'MULTIPLE_SCATTERING'; k.sun_disc = False
    k.sun_elevation, k.sun_rotation, k.aerosol_density = math.radians(max(el, -4)), math.radians(az), turb
    b = t.nodes.new('ShaderNodeBackground'); b.inputs[1].default_value = sky
    o = t.nodes.new('ShaderNodeOutputWorld')
    t.links.new(k.outputs[0], b.inputs[0]); t.links.new(b.outputs[0], o.inputs[0])
    c = coll('Light and cameras')
    ob = bpy.data.objects.get('Sun')
    if not ob:
        ob = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN')); c.objects.link(ob)
    ob.data.energy, ob.data.angle, ob.data.color = sun, math.radians(.55), (1.0, .90, .76)
    a, e = math.radians(az), math.radians(el)
    from mathutils import Vector
    d = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
    ob.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    ob.location = d * 40


def camera(name, eye, aim, lens, shift_y=0.0, fstop=None):
    """eye / aim in feet. Horizontal camera + vertical shift keeps verticals straight, as in architectural photography."""
    from mathutils import Vector
    c = coll('Light and cameras')
    ob = bpy.data.objects.get(name)
    if not ob:
        ob = bpy.data.objects.new(name, bpy.data.cameras.new(name)); c.objects.link(ob)
    e, t = Vector(eye) * F, Vector(aim) * F
    ob.location = e
    ob.rotation_euler = (t - e).to_track_quat('-Z', 'Y').to_euler()
    ob.data.lens, ob.data.shift_y, ob.data.clip_end = lens, shift_y, 2000
    if fstop:
        ob.data.dof.use_dof, ob.data.dof.aperture_fstop, ob.data.dof.focus_distance = True, fstop, (t - e).length
    return ob


def cameras():
    camera('1 South-west', (-52, -66, 5.6), (22, 6, 5.6), 34, .055)
    camera('2 South front', (30, -92, 6.0), (30, 0, 6.0), 31, .055)
    camera('3 Terrace', (-15.5, -20.5, 2.92 + 5.0), (24, 5.5, 2.92 + 5.0), 24, .015)
    camera('4 Living room', (38.8, 4.6, FL + 5.0), (64, 9.7, FL + 5.0), 21, -.035)
    camera('6 North-east', (108, 74, 5.8), (42, 14, 5.8), 33, .05)
    camera('5 Dusk', (-30, -58, 5.4), (30, 6, 5.4), 32, .05)
    bpy.context.scene.camera = bpy.data.objects['1 South-west']


def light_viewport():
    """Keep the interactive viewport fast: grass, litter and distant trees are hidden there, never in renders."""
    for o in coll('Grass and leaves', coll('Site')).objects:
        o.hide_viewport = True
    for o in coll('Trees', coll('Site')).objects:
        far = math.hypot(o.location.x - 11, o.location.y - 4) > 38
        o.hide_viewport = far or (o.name.endswith('leaves') and 'maple_old' not in o.name)
