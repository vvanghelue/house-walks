"""Plants, instancing, sky and cameras shared by the houses."""
from common import *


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
