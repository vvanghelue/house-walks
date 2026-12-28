"""Step 1 of the web version: join the scene into bakeable groups.
blender -b stahl-house.blend -P web_prepare.py -- bake/web.blend
web_A structure, walls, ceilings and terraces around, web_B furniture and window frames, web_C floors and pool, web_S folded steel decks (their own light map: full detail across, a quarter along), web_glass;
web_olive, web_oak, web_bush (a thinned set of leaves), web_straw (dry grass), web_wood, web_rock (rough stones), web_blade (agaves, cacti, palms): lit per vertex."""
import bpy, sys, os, math, time
import numpy as np
sys.dont_write_bytecode = True
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(H, '..', 'shared')]
from common import *
import site_model
from plants import OVAL
from mathutils import Vector
from mathutils.bvhtree import BVHTree
out = os.path.abspath(sys.argv[sys.argv.index('--') + 1]); os.makedirs(os.path.dirname(out), exist_ok=True); CX, CY, RN = 6.7, 9.8, 44.0
t0 = time.time(); D = bpy.data.objects; rng = np.random.default_rng(5)
for o in D: o.hide_viewport = False
web = coll('Web')
near = lambda o: math.sqrt((o.location.x - CX) ** 2 + (o.location.y - CY) ** 2 + (o.location.z - 2.6) ** 2) < RN - 1        # beyond: part of the panorama

# ---------------------------------------------------------------- house
GROUP = {'Roof': 'A', 'Steel': 'A', 'Ceilings': 'A', 'Walls': 'A', 'Structure': 'A', 'Hardscape': 'A', 'Floors': 'C', 'Pool': 'C', 'Glazing': 'B', 'Furniture': 'B'}; STONES = ('Hearth stones', 'Retaining wall'); APART = ('Water', *STONES)
groups = {g: [] for g in ('A', 'B', 'C', 'S', 'glass')}
for cn, g in GROUP.items():
    for o in bpy.data.collections[cn].objects:
        if o.name in APART: continue
        for m in list(o.modifiers):
            if m.type == 'BEVEL' and m.width < .025: o.modifiers.remove(m)
            else: m.segments = min(m.segments, 2)
        mat = o.data.materials[0].name; groups[{'Plate glass': 'glass', 'Roof deck': 'S', 'Wall deck': 'S'}.get(mat, g)].append(o)
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
WEIGHT = {'Roofing': .04, 'Roof edge': .15, 'Flue': .1, 'Fascia': .5, 'Foundation beams': .15, 'Edge beams': .15, 'Pool shell': .4, 'Neighbour walls': .10, 'Neighbour roof': .10, 'Neighbour windows': .08, 'Street kerb': .15, 'Carport wall': .5, 'Closures': .3, 'Wall base': .3, 'Floor carport': .6, 'Pool steps': .4}
CLOSED = []
closed = lambda p: any(a < p[0] / F < b and c < p[1] / F < d and e < p[2] / F < f for a, b, c, d, e, f in CLOSED)
for g, obs in groups.items():
    co, faces, mi, wt, tuv, nor, mats, base = [], [], [], [], [], [], [], 0
    for o in obs:
        ev = o.evaluated_get(dg); me = ev.to_mesh(); mw = o.matrix_world; R = mw.to_3x3(); mat = o.data.materials[0]; turned = any(abs(a) > 1e-4 for a in o.rotation_euler)
        if mat not in mats: mats.append(mat)
        k = mats.index(mat); V = [mw @ v.co for v in me.vertices]; Q = [v.co.copy() for v in me.vertices] if turned else V; cn_ = [R @ c.vector for c in me.corner_normals]; off = rng.uniform(0, 3, 2); w = WEIGHT.get(o.name, 1.0)
        grain = 'XYZ'.find(mat.name[-1]) if mat.name[-2] == ' ' else -1
        for p in me.polygons:
            vs = list(p.vertices); n = p.normal if turned else R @ p.normal; a = max(range(3), key=lambda i: abs(n[i])); c3 = sum((V[v] for v in vs), Vector()) / len(vs); nw = R @ p.normal
            faces.append([base + v for v in vs]); mi.append(k); wt.append(w * (.13 if closed(c3 + nw * .02) else 1)); nor.append([tuple(cn_[l]) for l in p.loop_indices])
            i, j = [q for q in range(3) if q != a]; dx, dy = off                               # u across the boards, v along them (or up)
            if mat.name in ('Pool tiles', 'Blue mosaic', 'Concrete floor', 'Concrete terrace', 'Pool plaster'): dx = dy = 0                 # one pattern across all parts
            if grain >= 0: dx = dy = 0; i, j = (j, i) if grain == i else (i, j)
            elif mat.name == 'Mahogany':
                e = [max(Q[v][q] for v in vs) - min(Q[v][q] for v in vs) for q in (i, j)]; i, j = (j, i) if e[0] > e[1] else (i, j)
            tuv.append([(Q[v][i] + dx, Q[v][j] + dy) for v in vs])
        co += V; base += len(V); ev.to_mesh_clear()
    keep = range(len(faces))
    if g in 'ABS' and g != 'S':                                                                           # drop the faces nothing can see
        bvh = BVHTree.FromPolygons(co, faces); dirs = rng.normal(0, 1, (30, 3)); dirs /= np.linalg.norm(dirs, axis=1)[:, None]; dirs = [Vector(d) for d in dirs]; keep = []
        for i, f in enumerate(faces):
            P = [co[v] for v in f]; ctr = sum(P, Vector()) / len(P); nrm = Vector()
            for a, b in zip(P, P[1:] + P[:1]): nrm += a.cross(b)
            if nrm.length < 1e-10: continue
            nrm.normalize()
            for q in [ctr] + [ctr.lerp(p, .93) for p in P[:8]]:
                o_ = q + nrm * .0025
                if any(bvh.ray_cast(o_, d if d.dot(nrm) > 0 else -d, .5 if g == 'A' else .16)[0] is None for d in dirs if abs(d.dot(nrm)) > .08): keep.append(i); break
    keep = list(keep)
    me = bpy.data.meshes.new('web_' + g); me.from_pydata(co, [], [faces[i] for i in keep])
    for m in mats: me.materials.append(m)
    me.polygons.foreach_set('material_index', [mi[i] for i in keep])
    lt = me.uv_layers.new(name='light'); tx = me.uv_layers.new(name='tex'); tx.data.foreach_set('uv', np.array([q for i in keep for q in tuv[i]], np.float32).ravel())
    ob = bpy.data.objects.new('web_' + g, me); web.objects.link(ob)
    print(g, len(obs), 'objects', len(faces), '->', len(keep), 'faces', f'{time.time()-t0:.0f}s', flush=True)
    if g == 'S':                                                                             # slats: one rectangle per face on shelves
        N, pad = 3072, 2; R_ = []
        for i in keep:
            P = [co[v] for v in faces[i]]; a, b = (P[1] - P[0]).length, (P[2] - P[1]).length; R_.append((min(a, b), max(a, b), a > b))
        def pack(d):
            q = [(max(4, l * d / 4), max(4, s * d), t, k) for k, (s, l, t) in enumerate(R_)]; q.sort(reverse=True); x = y = sh = pad; pos = {}
            for h, w, t, k in q:
                if x + w + pad > N: x = pad; y += sh + 2 * pad; sh = 0
                if y + h + pad > N: return None
                pos[k] = (x, y, w, h, t); x += w + 2 * pad; sh = max(sh, h)
            return pos
        lo, hi = 10, 600
        for _ in range(14): m = (lo + hi) / 2; lo, hi = (m, hi) if pack(m) else (lo, m)
        pos, uv = pack(lo), []
        for k in range(len(R_)): x, y, w, h, t = pos[k]; c = [(x, y), (x, y + h), (x + w, y + h), (x + w, y)] if t else [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]; uv += [(a / N, b / N) for a, b in c]
        lt.data.foreach_set('uv', np.array(uv, np.float32).ravel()); print(f'  atlas S: {lo:.0f} px/m across, {lo/4:.0f} along')
    elif g != 'glass':
        bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = ob; ob.select_set(True)
        me.uv_layers.active = lt; bpy.context.tool_settings.mesh_select_mode = (False, False, True)
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=.001, area_weight=0, correct_aspect=False, scale_to_bounds=False)
        bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT')
        lt = me.uv_layers['light']
        for i, p in enumerate(me.polygons):
            if wt[keep[i]] != 1:
                for l in p.loop_indices: lt.data[l].uv = lt.data[l].uv * wt[keep[i]]
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
        bpy.ops.uv.pack_islands(rotate=True, rotate_method='AXIS_ALIGNED', scale=True, margin_method='FRACTION', margin=.0010, shape_method='AABB' if g == 'B' else 'CONCAVE')
        bpy.ops.object.mode_set(mode='OBJECT'); lt = me.uv_layers['light']; AU = A3 = 0
        A1 = U1 = 0
        for p in me.polygons:
            q = [lt.data[l].uv for l in p.loop_indices]; k = abs(sum(a.x * b.y - b.x * a.y for a, b in zip(q, q[1:] + q[:1]))) / 2; A1 += p.area * (wt[keep[p.index]] == 1); U1 += k * (wt[keep[p.index]] == 1); AU += abs(sum(a.x * b.y - b.x * a.y for a, b in zip(q, q[1:] + q[:1]))) / 2; A3 += p.area
        print(f'  atlas {g}: {A3:.0f} m2, fill {AU*100:.0f} %, {math.sqrt(AU/A3)*4096:.0f} px/m at 4096 (full weight: {math.sqrt(U1/A1)*4096:.0f}), {time.time()-t0:.0f}s', flush=True)
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.normals_split_custom_set([n for i in keep for n in nor[i]])
for cn in GROUP:
    for o in [o for o in bpy.data.collections[cn].objects if o.name not in APART]: bpy.data.collections[cn].objects.unlink(o)

# ---------------------------------------------------------------- plants near the house: thinned leaves, each one a little larger
house_d = lambda x, y: math.hypot(max(-2 - x, 0, x - 18.5), max(4 - y, 0, y - 22))
def arr(a, n, d, f, t=np.float32):
    v = np.empty(n * d, t); a.foreach_get(f, v); return v.reshape(-1, d) if d > 1 else v
trees = [o for o in bpy.data.collections['Trees'].objects if near(o)]; L, W = {k: [] for k in ('olive', 'oak', 'bush')}, []
for o in trees:
    me = o.data; M = np.array(o.matrix_basis); sp = o.name.split(' ')[0].split('_')[0]; d = house_d(o.location.x, o.location.y); v = arr(me.vertices, len(me.vertices), 3, 'co') @ M[:3, :3].T + M[:3, 3]
    if o.name.endswith('leaves'):
        v = v.reshape(-1, 5, 3); r = arr(me.attributes['rnd'].data, len(me.polygons), 1, 'value')[::4] * .38 + o.color[0] * .62
        k = float(np.interp(d, [2, 12, 36], {'oak': [.45, .36, .26], 'sage': [.30, .20, .12]}.get(sp, [.6, .45, .32])))
        s = rng.permutation(len(v))[:int(len(v) * k)]; g = k ** -.44; q = v[s]; L[{'sage': 'bush'}.get(sp, sp)].append((q[:, :1] + (q - q[:, :1]) * g, r[s]))
    else:
        t = arr(me.loops, len(me.loops), 1, 'vertex_index', np.int32).reshape(-1, 3)
        if d > 9 or sp == 'sage': n = len(D[o.name.replace(' wood', ' leaves')].data.vertices) // 5 // 7; t = t[:-3 * n]        # no twigs far away
        W.append((v, t, sp))
def leafmesh(name, items, mat):
    v = np.concatenate([a for a, _ in items]).reshape(-1, 3); r = np.concatenate([b for _, b in items]); n = len(r)
    T = (np.arange(n)[:, None, None] * 5 + OVAL[1][None]).reshape(-1, 3)
    o = link('web_' + name, mesh_np('web_' + name, v, T, np.repeat(r, 4)), mat, web); print(' ', name, n, 'leaves'); return o
def resolved(name):                                                                          # colour already mixed per leaf: ignore the object colour
    m = bpy.data.materials[name].copy(); t = m.node_tree; at = next(n for n in t.nodes if n.type == 'ATTRIBUTE'); t.links.new(at.outputs['Fac'], next(n for n in t.nodes if n.type == 'VALTORGB').inputs[0]); return m
for k, m in dict(olive='Olive leaves', oak='Olive leaves', bush='Chaparral').items(): leafmesh(k, L[k], resolved(m))
def carpet(prefix):
    out_ = []
    for e in bpy.data.collections['Undergrowth'].objects:
        if not e.name.startswith(prefix + ' emitter'): continue
        ch = e.children[0].data; lv = arr(ch.vertices, len(ch.vertices), 3, 'co').reshape(-1, 5, 3); r = arr(ch.attributes['rnd'].data, len(ch.polygons), 1, 'value')[::4]
        ev = arr(e.data.vertices, len(e.data.vertices), 3, 'co').reshape(-1, 4, 3); c = ev.mean(1); x = ev[:, 1] - ev[:, 0]; sc = np.linalg.norm(x, axis=1); x /= sc[:, None]; y = ev[:, 3] - ev[:, 0]; y /= np.linalg.norm(y, axis=1)[:, None]; z = np.cross(x, y)
        out_.append((c, x, y, z, sc, lv, r))
    return out_
def straw(prefix, n, reach):
    """Dry grass: one wide triangle for each of n blades, more of them close to the house."""
    P, R, C = [], [], carpet(prefix)
    for c, x, y, z, sc, lv, _ in C:
        d = np.array([house_d(*q[:2]) for q in c]); p = np.exp(-(d / reach) ** 2) + .12; m = n // len(C); i = rng.choice(len(c), m, p=p / p.sum()); q = lv[rng.integers(0, len(lv), m)]; b = (q[:, 0] + q[:, 1]) / 2; e = (q[:, 1] - q[:, 0]) * rng.uniform(4, 8, (m, 1)); q = np.stack([b - e / 2, b + e / 2, b + (q[:, 4] - b) * [1.2, 1.2, 1.45]], 1)
        P.append(c[i][:, None] + sc[i][:, None, None] * (q[..., 0:1] * x[i][:, None] + q[..., 1:2] * y[i][:, None] + q[..., 2:3] * z[i][:, None])); R.append(rng.uniform(0, 1, m) ** 1.3)
    v = np.concatenate(P).reshape(-1, 3); me = mesh_np('web_straw', v, np.arange(len(v)).reshape(-1, 3), np.concatenate(R)); link('web_straw', me, bpy.data.materials['Dry grass'], web); print('  straw', len(me.polygons), 'blades')
straw('Dry grass', 90000, 14)
vs, ts, o_ = [], [], 0
for v, t, sp in W: vs.append(v); ts.append(t + o_); o_ += len(v)
me = mesh_np('web_wood', np.concatenate(vs), np.concatenate(ts)); smooth(me); link('web_wood', me, bpy.data.materials['Bark'], web); print('  wood', len(me.polygons), 'triangles')

# ---------------------------------------------------------------- rough stones, plants with thick leaves
dg = bpy.context.evaluated_depsgraph_get(); vs, ts, o_ = [], [], 0
for n in STONES:
    e = D[n].evaluated_get(dg).to_mesh(); e.calc_loop_triangles(); t = np.empty(len(e.loop_triangles) * 3, np.int32); e.loop_triangles.foreach_get('vertices', t); vs.append(arr(e.vertices, len(e.vertices), 3, 'co')); ts.append(t.reshape(-1, 3) + o_); o_ += len(vs[-1]); D[n].evaluated_get(dg).to_mesh_clear()
me = mesh_np('web_rock', np.concatenate(vs), np.concatenate(ts)); smooth(me); link('web_rock', me, bpy.data.materials['Hearth stone'], web); print('  stones', len(me.polygons), 'triangles')
b = D['Blades']; me = b.data.copy(); link('web_blade', me, b.data.materials[0], web); print('  blades', len(me.polygons), 'triangles')
bpy.data.orphans_purge(do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=out, compress=False); print(f'prepared in {time.time()-t0:.0f}s')
