"""Step 1 of the web version: join the scene into bakeable groups.
blender -b fallingwater.blend -P web_prepare.py -- web.blend
web_A concrete, web_B furniture, stairs and steel, web_C floors, web_S one plane per masonry face, web_glass;
web_leaf/rhodo/fern/litter (a thinned set of leaves), web_wood, web_rock, web_fall: lit per vertex."""
import bpy, sys, os, math, json, time
import numpy as np
sys.dont_write_bytecode = True
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(H, '..', 'shared')]
from common import *
import house, site_model
from mathutils import Vector
from mathutils.bvhtree import BVHTree
out = os.path.abspath(sys.argv[sys.argv.index('--') + 1]); CX, CY, RN = -4.0, 0.0, 44.0
t0 = time.time(); D = bpy.data.objects; rng = np.random.default_rng(5)
for o in D: o.hide_viewport = False
web = coll('Web')
near = lambda o: math.hypot(o.location.x - CX, o.location.y - CY) < RN - 1

# ---------------------------------------------------------------- house
GROUP = {'Structure': 'A', 'Floors': 'C', 'Stairs': 'B', 'Glazing': 'B', 'Furniture': 'B'}
groups = {g: [] for g in 'ABC'}; groups['glass'] = []
for cn, g in GROUP.items():
    for o in bpy.data.collections[cn].objects:
        for m in list(o.modifiers):
            if m.type == 'BEVEL' and m.width < .025: o.modifiers.remove(m)
            else: m.segments = min(m.segments, 3 if g == 'A' else 2)
        if o.type == 'CURVE': o.data.bevel_resolution, o.data.resolution_u = 2, 6
        groups['glass' if o.data.materials[0].name == 'Plate glass' else g].append(o)
groups['A'].append(D['Stone copings'])
for m in list(D['Stone copings'].modifiers): D['Stone copings'].modifiers.remove(m)
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
WEIGHT = {'Slab 1': .55, 'Slab 2 upper': .3, 'Entry slab': .3, 'Slab 3': .6, 'Floor 1': 1.5, 'Red steel': .8, 'Bridge deck': .5, 'Coffer light': .2}
for g, obs in groups.items():
    co, faces, mi, wt, tuv, nor, mats, base = [], [], [], [], [], [], [], 0
    for o in obs:
        ev = o.evaluated_get(dg); me = ev.to_mesh(); mw = o.matrix_world; R = mw.to_3x3()
        mat = o.data.materials[0]
        if mat not in mats: mats.append(mat)
        k = mats.index(mat); V = [mw @ v.co for v in me.vertices]; cn_ = [R @ c.vector for c in me.corner_normals]
        L = np.array(V); dim = L.max(0) - L.min(0); grain = int(dim.argmax()); off = rng.uniform(0, 3, 2); w = WEIGHT.get(o.name, 1.0)
        for p in me.polygons:
            vs = list(p.vertices); n = R @ p.normal; a = max(range(3), key=lambda i: abs(n[i]))
            faces.append([base + v for v in vs]); mi.append(k); wt.append(w); nor.append([tuple(cn_[l]) for l in p.loop_indices])
            i, j = [q for q in range(3) if q != a]                                           # u across, v along the grain (wood) or up
            if mat.name == 'Black walnut' and grain in (i, j): i, j = (j, i) if grain == i else (i, j)
            tuv.append([(V[v][i] + off[0], V[v][j] + off[1]) for v in vs])
        co += V; base += len(V); ev.to_mesh_clear()
    keep = range(len(faces))
    if g in 'AB':                                                                            # drop the faces nothing can see
        sol = [i for i in range(len(faces))]; bvh = BVHTree.FromPolygons(co, faces)
        dirs = rng.normal(0, 1, (30, 3)); dirs /= np.linalg.norm(dirs, axis=1)[:, None]; dirs = [Vector(d) for d in dirs]; keep = []
        for i, f in enumerate(faces):
            P = [co[v] for v in f]; ctr = sum(P, Vector()) / len(P); nrm = Vector()
            for a, b in zip(P, P[1:] + P[:1]): nrm += a.cross(b)
            if nrm.length < 1e-10: continue
            nrm.normalize()
            for q in [ctr] + [ctr.lerp(p, .93) for p in P[:8]]:
                o_ = q + nrm * .0025
                if any(bvh.ray_cast(o_, d if d.dot(nrm) > 0 else -d, .16)[0] is None for d in dirs if abs(d.dot(nrm)) > .08): keep.append(i); break
    keep = list(keep)
    me = bpy.data.meshes.new('web_' + g); me.from_pydata(co, [], [faces[i] for i in keep])
    for m in mats: me.materials.append(m)
    me.polygons.foreach_set('material_index', [mi[i] for i in keep])
    lt = me.uv_layers.new(name='light'); tx = me.uv_layers.new(name='tex'); tx.data.foreach_set('uv', np.array([q for i in keep for q in tuv[i]], np.float32).ravel())
    ob = bpy.data.objects.new('web_' + g, me); web.objects.link(ob)
    print(g, len(obs), 'objects', len(faces), '->', len(keep), 'faces', f'{time.time()-t0:.0f}s', flush=True)
    if g != 'glass':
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
        for p in me.polygons:
            q = [lt.data[l].uv for l in p.loop_indices]; AU += abs(sum(a.x * b.y - b.x * a.y for a, b in zip(q, q[1:] + q[:1]))) / 2; A3 += p.area
        print(f'  atlas {g}: {A3:.0f} m2, fill {AU*100:.0f} %, {math.sqrt(AU/A3)*4096:.0f} px/m at 4096, {time.time()-t0:.0f}s', flush=True)
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.normals_split_custom_set([n for i in keep for n in nor[i]])
for cn in GROUP:
    for o in list(bpy.data.collections[cn].objects): bpy.data.collections[cn].objects.unlink(o)
coll('Masonry').objects.unlink(D['Stone copings'])

# ---------------------------------------------------------------- masonry: one light rectangle per wall face
S = house.stones(site_model.ground_h); rec = {}
for r in S:
    q = rec.setdefault((int(r[0]), int(r[1])), [1e9, -1e9, 1e9, -1e9]); q[0] = min(q[0], r[2]); q[1] = max(q[1], r[3]); q[2] = min(q[2], r[4]); q[3] = max(q[3], r[5])
N, pad = 4096, 5
def pack(d):                                                                                # shelves, tallest first; long low walls are turned
    items = []
    for k, (a0, a1, z0, z1) in rec.items():
        w, h = (a1 - a0) * F * d, (z1 - z0) * F * d; t = h > w; items.append((min(w, h), max(w, h), t, k))
    items.sort(reverse=True); x = y = sh = pad; pos = {}
    for h, w, t, k in items:
        if x + w + pad > N: x = pad; y += sh + 2 * pad; sh = 0
        if w + 2 * pad > N or y + h + pad > N: return None
        pos[k] = (x, y, w, h, t); x += w + 2 * pad; sh = max(sh, h)
    return pos
lo, hi = 10, 400
for _ in range(16):
    m = (lo + hi) / 2; lo, hi = (m, hi) if pack(m) else (lo, m)
pos = pack(lo); V, T, U, walls = [], [], [], []
for (k, fc), (a0, a1, z0, z1) in rec.items():
    x, y, w, h, t = pos[k, fc]; ax, side = fc // 2, 1 if fc % 2 else -1; c = house.STONE[k][fc] + side * .06
    P = [(a0, z0), (a1, z0), (a1, z1), (a0, z1)]; n = len(V); V += [((c, a, z) if ax == 0 else (a, c, z)) for a, z in P]
    uv = [((x + (v * w if t else u * w)) / N, (y + (u * h if t else v * h)) / N) for u, v in ((0, 0), (1, 0), (1, 1), (0, 1))]
    f = [(0, 1, 2), (0, 2, 3)]
    if (ax == 0) != (side > 0): f = [q[::-1] for q in f]
    for q in f: T.append([n + i for i in q]); U += [uv[i] for i in q]
    walls.append([k, fc, house.STONE[k][fc], a0, a1, z0, z1, uv[0][0], uv[0][1], uv[1][0] - uv[0][0], uv[1][1] - uv[0][1], uv[3][0] - uv[0][0], uv[3][1] - uv[0][1]])
me = mesh_np('web_S', np.array(V) * F, np.array(T)); me.uv_layers.new(name='light').data.foreach_set('uv', np.array(U, np.float32).ravel()); link('web_S', me, bpy.data.materials['Sandstone'], web)
print(f'masonry: {len(S)} stones, {len(walls)} faces, {lo:.0f} px/m', flush=True)
np.savez(os.path.join(os.path.dirname(out), 'stones.npz'), stones=S, walls=np.array(walls))

# ---------------------------------------------------------------- plants near the house: thinned leaves, each one a little larger
house_d = lambda x, y: math.hypot(max(-9 - x, 0, x - 26), max(-3 - y, 0, y - 18))
def arr(a, n, d, f, t=np.float32):
    v = np.empty(n * d, t); a.foreach_get(f, v); return v.reshape(-1, d) if d > 1 else v
trees = [o for o in bpy.data.collections['Trees'].objects if near(o)]; L, W = {'leaf': [], 'rhodo': []}, []
for o in trees:
    me = o.data; M = np.array(o.matrix_basis); sp = o.name.split(' ')[0]; d = house_d(o.location.x, o.location.y)
    v = arr(me.vertices, len(me.vertices), 3, 'co') @ M[:3, :3].T + M[:3, 3]
    if o.name.endswith('leaves'):
        v = v.reshape(-1, 5, 3); r = arr(me.attributes['rnd'].data, len(me.polygons), 1, 'value')[::4] * .38 + o.color[0] * .62
        k = float(np.interp(d, [2, 12, 36], [.34, .22, .10] if sp.startswith('forest') else [.5, .36, .2] if sp == 'young' else [.42, .30, .16])) * (1 if sp != 'rhodo' else 1)
        s = rng.permutation(len(v))[:int(len(v) * k)]; g = k ** -.44; q = v[s]; L['rhodo' if sp == 'rhodo' else 'leaf'].append((q[:, :1] + (q - q[:, :1]) * g, r[s]))
    else:
        t = arr(me.loops, len(me.loops), 1, 'vertex_index', np.int32).reshape(-1, 3)
        if d > 9 or sp == 'rhodo':                                                           # no twigs far away
            n = len(D[o.name.replace(' wood', ' leaves')].data.vertices) // 5 // 7; t = t[:-3 * n]
        W.append((v, t, sp))
def leafmesh(name, items, mat):
    v = np.concatenate([a for a, _ in items]).reshape(-1, 3); r = np.concatenate([b for _, b in items]); n = len(r)
    T = (np.arange(n)[:, None, None] * 5 + site_model.OVAL[1][None]).reshape(-1, 3)
    o = link('web_' + name, mesh_np('web_' + name, v, T, np.repeat(r, 4)), mat, web); print(' ', name, n, 'leaves'); return o
def resolved(name):                                                                          # colour already mixed per leaf: ignore the object colour
    m = bpy.data.materials[name].copy(); t = m.node_tree; at = next(n for n in t.nodes if n.type == 'ATTRIBUTE'); t.links.new(at.outputs['Fac'], next(n for n in t.nodes if n.type == 'VALTORGB').inputs[0]); return m
leafmesh('leaf', L['leaf'], resolved('Summer leaves')); leafmesh('rhodo', L['rhodo'], resolved('Rhododendron'))
def carpet(prefix):
    out_ = []
    for e in bpy.data.collections['Undergrowth'].objects:
        if not e.name.startswith(prefix + ' emitter'): continue
        ch = e.children[0].data; lv = arr(ch.vertices, len(ch.vertices), 3, 'co').reshape(-1, 5, 3); r = arr(ch.attributes['rnd'].data, len(ch.polygons), 1, 'value')[::4]
        ev = arr(e.data.vertices, len(e.data.vertices), 3, 'co').reshape(-1, 4, 3); c = ev.mean(1); x = ev[:, 1] - ev[:, 0]; sc = np.linalg.norm(x, axis=1); x /= sc[:, None]; y = ev[:, 3] - ev[:, 0]; y /= np.linalg.norm(y, axis=1)[:, None]; z = np.cross(x, y)
        out_.append((c, x, y, z, sc, lv, r))
    return out_
def spread(prefix, n, grow, reach):
    P, R = [], []
    for c, x, y, z, sc, lv, r in carpet(prefix):
        d = np.array([house_d(*q[:2]) for q in c]); p = np.exp(-(d / reach) ** 2) + .05; m = int(n / 4); i = rng.choice(len(c), m, p=p / p.sum()); j = rng.integers(0, len(lv), m); q = lv[j]
        ijk = np.unique(np.stack([i, j], 1), axis=0); i, j = ijk.T; q = lv[j]
        v = c[i][:, None] + sc[i][:, None, None] * (q[..., 0:1] * x[i][:, None] + q[..., 1:2] * y[i][:, None] + q[..., 2:3] * z[i][:, None]); P.append(v[:, :1] + (v - v[:, :1]) * grow); R.append(r[j])
    return [(a, b) for a, b in zip(P, R)]
fern = spread('Ferns', 150000, 1.9, 16); pl = D['Planters'].data
pv = arr(pl.vertices, len(pl.vertices), 3, 'co').reshape(-1, 5, 3); fern.append((pv, arr(pl.attributes['rnd'].data, len(pl.polygons), 1, 'value')[::4]))
leafmesh('fern', fern, bpy.data.materials['Fern'])
lit = spread('Leaf litter', 70000, 1.1, 16)
for k, (v, r) in enumerate(lit): v[..., 2] += .012
leafmesh('litter', lit, bpy.data.materials['Leaf litter'])
vs, ts, o_ = [], [], 0
for v, t, sp in W: vs.append(v); ts.append(t + o_); o_ += len(v)
me = mesh_np('web_wood', np.concatenate(vs), np.concatenate(ts)); smooth(me); link('web_wood', me, bpy.data.materials['Bark'], web); print('  wood', len(me.polygons), 'triangles')

# ---------------------------------------------------------------- rocks: decimated, buried parts removed
lib = {}
def lower(me, ratio):
    key = (me.name, ratio)
    if key not in lib:
        o = bpy.data.objects.new('tmp', me.copy()); web.objects.link(o); m = o.modifiers.new('d', 'DECIMATE'); m.ratio = ratio; bpy.context.view_layer.update()
        e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles(); n = len(e.loop_triangles)
        t = np.empty(n * 3, np.int32); e.loop_triangles.foreach_get('vertices', t); lib[key] = (arr(e.vertices, len(e.vertices), 3, 'co'), t.reshape(-1, 3)); bpy.data.objects.remove(o)
    return lib[key]
vs, ts, wet, o_, nr = [], [], [], 0, 0
for o in bpy.data.collections['Rocks'].objects:
    led = 'ledge' in o.name
    if not led and not near(o): continue
    n = len(o.data.polygons); size = 0 if led else o.scale[0]; want = n * .45 if led else np.interp(size, [.2, .8, 2.2], [260, 700, 1900]) * np.interp(house_d(o.location.x, o.location.y), [8, 30], [1, .5])
    v, t = lower(o.data, round(max(.01, min(1, want / n)), 3)); M = np.array(o.matrix_basis); v = v @ M[:3, :3].T + M[:3, 3]
    if not led:
        gz = site_model.ground_h(v[:, 0] / F, v[:, 1] / F) * F; inn = (v[:, 0] > 5) & (v[:, 0] < 7.6) & (v[:, 1] > 8) & (v[:, 1] < 12)
        gz = np.where(inn & (v[:, 2] > -1), 0, gz); t = t[(v[t][:, :, 2] > gz[t] - .12).any(1)]
    u, i = np.unique(t, return_inverse=True); vs.append(v[u]); ts.append(i.reshape(-1, 3) + o_); o_ += len(u); nr += 1
    z = v[u] / F; wet.append(np.maximum(site_model.wetness(*z.T), (.75 if led else 0) * site_model.sm(.5, -2, z[:, 2] - (site_model.UP if 'Falls' in o.name else site_model.LOW))))
me = mesh_np('web_rock', np.concatenate(vs), np.concatenate(ts)); me.attributes.new('wet', 'FLOAT', 'POINT').data.foreach_set('value', np.concatenate(wet).astype(np.float32)); smooth(me); link('web_rock', me, bpy.data.materials['Boulder'], web)
print('  rocks', nr, len(me.polygons), 'triangles')
# falling water: every other row is enough
vs, ts, uv, fd, o_ = [], [], [], [], 0
for o in bpy.data.collections['Falls'].objects:
    if o.name.startswith('Foam'): continue
    me = o.data; t = arr(me.loops, len(me.loops), 1, 'vertex_index', np.int32); q = np.zeros((len(me.vertices), 2), np.float32); q[t] = arr(me.uv_layers[0].data, len(me.loops), 2, 'uv')
    vs.append(arr(me.vertices, len(me.vertices), 3, 'co')); ts.append(t.reshape(-1, 3) + o_); uv.append(q); fd.append(arr(me.attributes['fade'].data, len(me.vertices), 1, 'value')); o_ += len(q)
me = mesh_np('web_fall', np.concatenate(vs), np.concatenate(ts)); smooth(me); white = bpy.data.materials.new('Bake white'); white.use_nodes = True; white.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.8, .8, .8, 1); link('web_fall', me, white, web)
np.savez(os.path.join(os.path.dirname(out), 'fall.npz'), uv=np.concatenate(uv), fade=np.concatenate(fd))
bpy.data.orphans_purge(do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=out, compress=False); print(f'prepared in {time.time()-t0:.0f}s')
