"""Step 1 of the web version: turn the scene into bakeable groups with lightmap UVs.
blender -b farnsworth-house.blend -P web_prepare.py -- <out.blend>"""
import bpy, sys, os, math
import numpy as np
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import house, site_model
from house import *
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

out = os.path.abspath(sys.argv[sys.argv.index('--') + 1])
M = {k: bpy.data.materials[n] for k, n in dict(steel='White painted steel', glass='Plate glass', chrome='Polished steel', trav='Travertine floor', trav_ext='Travertine terrace').items()}
for o in bpy.data.objects: o.hide_viewport = False
D = bpy.data.objects
bpy.data.materials['Brushed stainless'].node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = .5   # needs a diffuse part to receive baked light

# --- entrance doors open towards the upper terrace
for n in ('Entrance doors', 'Door handles', 'Pane W2', 'Pane W3'): D.remove(D[n], do_unlink=True)
c = coll('Glazing')
w, z0, z1 = 3.43, FL, CEIL
for tag, hy, s, ang in (('S', 10.42, 1, 84), ('N', 17.28, -1, -78)):
    it = [(-.07, .07, 0, .15, z0 + .03, z1 - .14), (-.07, .07, w - .15, w, z0 + .03, z1 - .14), (-.07, .07, 0, w, z0 + .03, z0 + .2), (-.07, .07, 0, w, z1 - .3, z1 - .14)]
    parts = [boxes(f'Door {tag}', it, M['steel'], c), boxes(f'Door handle {tag}', [(-.22, .22, w - .13, w - .07, z0 + 3.3, z0 + 3.36), (-.24, -.2, w - .45, w - .07, z0 + 3.3, z0 + 3.36), (.2, .24, w - .45, w - .07, z0 + 3.3, z0 + 3.36)], M['chrome'], c),
             quad(f'Pane door {tag}', [(0, 0, z0), (0, w, z0), (0, w, z1), (0, 0, z1)], M['glass'], c)]
    for p in parts:
        p.matrix_world = Matrix.Translation((GX * F, hy * F, 0)) @ Matrix.Rotation(math.radians(ang if s > 0 else 180 + ang), 4, 'Z')

# --- slab fields become single planes: joints are drawn in the shader, light stays continuous
for n in ('Travertine house', 'Travertine terrace', 'Floor joint bed', 'Terrace joint bed'): D.remove(D[n], do_unlink=True)
s = coll('Structure')
quad('Floor plane', [(.33, .33, FL), (L - .33, .33, FL), (L - .33, W - .33, FL), (.33, W - .33, FL)], M['trav'], s)
quad('Terrace plane', [(TX0 + .3, TY0 + .3, LT), (TX1 - .3, TY0 + .3, LT), (TX1 - .3, TY1 - .3, LT), (TX0 + .3, TY1 - .3, LT)], M['trav_ext'], s)

bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
METAL = {'Polished steel', 'Tar', 'Roof gravel'}
groups = {'A': [], 'B': [], 'metal': [], 'glass': []}
for cn in ('Structure', 'Stairs', 'Glazing', 'Core', 'Furniture'):
    for o in list(bpy.data.collections[cn].objects):
        if o.type not in ('MESH', 'CURVE'): continue
        for m in list(o.modifiers): o.modifiers.remove(m)
        mat = (o.data.materials[0].name if o.data.materials else '')
        g = 'glass' if mat == 'Plate glass' else 'metal' if mat in METAL else 'A' if cn in ('Structure', 'Stairs') else 'B'
        if o.type == 'CURVE': o.data.bevel_resolution = min(o.data.bevel_resolution, 2); o.data.resolution_u = min(o.data.resolution_u, 7)
        groups[g].append(o)
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()

WEIGHT = {'Floor plane': 1.7, 'Terrace plane': 1.5, 'Plaster ceiling': .5, 'Floor deck': .10, 'Terrace deck': .10, 'Cross girders': .12, 'Utility shaft': .4, 'Living rug': 1.5, 'Barcelona daybed': 1.2}
web = coll('Web')
rng = np.random.default_rng(5)
for g, obs in groups.items():
    co, faces, uv, mi, sm, wt, tuv = [], [], [], [], [], [], []
    mats, base = [], 0
    for o in obs:
        me = o.evaluated_get(dg).to_mesh()
        mw = o.matrix_world
        flip = mw.determinant() < 0
        mat = o.data.materials[0].original if o.data.materials else None
        if mat not in mats: mats.append(mat)
        k = mats.index(mat)
        V = [mw @ v.co for v in me.vertices]
        zs = [v.co.z for v in me.vertices]
        kind = 'cushion' if any(q in o.name for q in ('Chair seat', 'Chair back', 'mattress', 'Pillow', 'Brno seat', 'Brno back')) else 'curtain' if o.name.startswith('Curtain') else ''
        off = rng.uniform(0, 3, 2)
        ncol = len(me.vertices) // 3
        for p in me.polygons:
            vs = list(p.vertices)
            if flip: vs.reverse()
            n = (mw.to_3x3() @ p.normal).normalized()
            faces.append([base + v for v in vs]); mi.append(k); sm.append(p.use_smooth)
            nm = o.name.split('.')[0]
            if nm in ('Plaster ceiling', 'Floor deck', 'Terrace deck') and n.z > -.5: faces.pop(); mi.pop(); sm.pop(); continue
            wt.append(WEIGHT.get(nm, 1.0))
            if kind == 'cushion':
                nc = len(me.vertices) // 2
                bot = min(vs) >= nc or (max(vs) >= nc)
                uv.append([(me.vertices[v].co.x + (50 if bot and min(vs) >= nc else 0), me.vertices[v].co.y) for v in vs])
            elif 'fascia' in nm or 'Cornice' in nm:                    # frames: one strip per side, else the hollow middle is wasted
                ax = max(range(3), key=lambda i: abs(n[i])); q3 = [V[v] for v in vs]; ij = [i for i in range(3) if i != ax]
                uv.append([(q[ij[0]] + 200 + 60 * len(faces), q[ij[1]]) for q in q3])
            elif kind == 'curtain':
                uv.append([((v % ncol) * .018 + 100, zs[v]) for v in vs])
            else: uv.append(None)
            # texture coordinates in metres: box projection, v along the grain
            a = max(range(3), key=lambda i: abs(n[i]))
            L_ = [me.vertices[v].co for v in vs] if o.parent else [V[v] for v in vs]
            nl = p.normal if o.parent else n
            a = max(range(3), key=lambda i: abs(nl[i]))
            grain_x = mat and mat.name in ('Table wood',)
            tuv.append([((q.y if grain_x else (q.y if a == 0 else q.x)) + off[0], (q.x if grain_x or a == 2 else q.z) + off[1]) if not (a == 2 and not grain_x) else (q.y + off[0], q.x + off[1]) for q in L_])
        co += V; base += len(V)
        o.evaluated_get(dg).to_mesh_clear()
    # drop faces that nothing can ever see (inside joints between boxes)
    keep = list(range(len(faces)))
    if g in 'AB':
        bvh = BVHTree.FromPolygons(co, faces)
        dirs = rng.normal(0, 1, (40, 3)); dirs /= np.linalg.norm(dirs, axis=1)[:, None]
        keep = []
        for i, f in enumerate(faces):
            P = [co[v] for v in f]
            ctr = sum(P, Vector()) / len(P)
            nrm = Vector((0, 0, 0))
            for a, b in zip(P, P[1:] + P[:1]): nrm += a.cross(b)
            if nrm.length < 1e-12: continue
            nrm.normalize()
            vis = False
            for q in [ctr] + [ctr.lerp(p, .93) for p in P] + [ctr.lerp((p + r) / 2, .8) for p, r in zip(P, P[1:] + P[:1])]:
                o_ = q + nrm * .0025
                for d in dirs:
                    v = Vector(d)
                    if v.dot(nrm) < 0: v = -v
                    if v.dot(nrm) < .08: continue
                    if bvh.ray_cast(o_, v, .16)[0] is None: vis = True; break
                if vis: break
            if vis: keep.append(i)
    me = bpy.data.meshes.new('web_' + g)
    me.from_pydata(co, [], [faces[i] for i in keep])
    for m in mats: me.materials.append(m)
    me.polygons.foreach_set('material_index', [mi[i] for i in keep]); me.polygons.foreach_set('use_smooth', [sm[i] for i in keep])
    lt = me.uv_layers.new(name='light'); tx = me.uv_layers.new(name='tex')
    ft = [q for i in keep for q in tuv[i]]; tx.data.foreach_set('uv', np.array(ft, np.float32).ravel())
    ob = bpy.data.objects.new('web_' + g, me); web.objects.link(ob)
    print(g, len(obs), 'objects', len(faces), '->', len(keep), 'faces', flush=True)
    if g not in ('A', 'B'): continue
    man = [i for i in range(len(keep)) if uv[keep[i]]]
    bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    me.uv_layers.active = lt
    me.polygons.foreach_set('select', [uv[i] is None for i in keep])
    bpy.context.tool_settings.mesh_select_mode = (False, False, True)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(50), island_margin=.001, area_weight=0, correct_aspect=False, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    lt = me.uv_layers['light']
    for i in man:
        for l, q in zip(me.polygons[i].loop_indices, uv[keep[i]]): lt.data[l].uv = q
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode='OBJECT')
    lt = me.uv_layers['light']
    for i, p in enumerate(me.polygons):
        k = wt[keep[i]]
        if k != 1:
            for l in p.loop_indices: lt.data[l].uv = lt.data[l].uv * k
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True, rotate_method='AXIS_ALIGNED', scale=True, margin_method='FRACTION', margin=.0011 if g == 'A' else .0014, shape_method='CONCAVE')
    bpy.ops.object.mode_set(mode='OBJECT')
    lt = me.uv_layers['light']
    A3 = AU = 0
    for p in me.polygons:
        q = [lt.data[l].uv for l in p.loop_indices]
        AU += abs(sum(a.x * b.y - b.x * a.y for a, b in zip(q, q[1:] + q[:1]))) / 2; A3 += p.area
    print(f'  atlas {g}: {A3:.0f} m2, fill {AU*100:.0f} %, mean {math.sqrt(AU/A3)*4096:.0f} px/m at 4096', flush=True)

del dg, me, V
bpy.context.view_layer.update()
# replace the original house by the joined groups (same geometry, now with lightmap UVs)
for cn in ('Structure', 'Stairs', 'Glazing', 'Core', 'Furniture'):
    for n in [o.name for o in bpy.data.collections[cn].objects]:
        bpy.data.collections[cn].objects.unlink(D[n])
bpy.data.orphans_purge(do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=out, compress=False)
