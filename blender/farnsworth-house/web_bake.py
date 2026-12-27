"""Step 2 of the web version: bake light with Cycles.
blender -b web.blend -P web_bake.py -- --out DIR --mode day|dusk --jobs A,B,ground,trees,pano,env,envin,albedo,tex [--quality 1.0]
Linear results are stored as float32 .npy; web_export.py encodes them."""
import bpy, sys, os, time, math, argparse
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from common import *
import site_model, looks
from house import *
from mathutils import Vector

ap = argparse.ArgumentParser()
ap.add_argument('--out'); ap.add_argument('--mode', default='day'); ap.add_argument('--jobs'); ap.add_argument('--quality', type=float, default=1.0); ap.add_argument('--samples', type=int, default=128)
a = ap.parse_args(sys.argv[sys.argv.index('--') + 1:])
os.makedirs(a.out, exist_ok=True)
s = bpy.context.scene
s.render.engine = 'CYCLES'
p = bpy.context.preferences.addons['cycles'].preferences
p.compute_device_type = 'METAL'; p.get_devices()
for d in p.devices: d.use = d.type == 'METAL'
s.cycles.device = 'GPU'
s.cycles.max_bounces, s.cycles.transparent_max_bounces, s.cycles.sample_clamp_indirect, s.cycles.diffuse_bounces = 10, 24, 6, 6
s.cycles.caustics_reflective = s.cycles.caustics_refractive = False
s.render.use_persistent_data = True
s.view_settings.view_transform = 'Standard'; s.view_settings.look = 'None'; s.view_settings.exposure = 0
MODE = a.mode
looks.apply('5' if MODE == 'dusk' else '1')
s.view_settings.view_transform = 'Standard'; s.view_settings.look = 'None'; s.view_settings.exposure = 0
CX, CY, RN = 11.0, 1.0, 40.0                                       # centre of the near zone and its radius (m); shared with the viewer
near = lambda o: math.hypot(o.location.x - CX, o.location.y - CY) < RN
trees = [o for o in bpy.data.collections['Trees'].objects]
cover = [o for o in bpy.data.collections['Grass and leaves'].objects]
houseobs = [o for o in bpy.data.collections['Web'].objects]
gnd = bpy.data.objects['Ground']
q = a.quality


def denoise(img, w, h):
    """OpenImageDenoise through a compositor pass."""
    sc = bpy.data.scenes.new('dn')
    ng = bpy.data.node_groups.new('dn', 'CompositorNodeTree')
    ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    i, d, o = ng.nodes.new('CompositorNodeImage'), ng.nodes.new('CompositorNodeDenoise'), ng.nodes.new('NodeGroupOutput')
    i.image = img
    ng.links.new(i.outputs[0], d.inputs[0]); ng.links.new(d.outputs[0], o.inputs[0])
    sc.compositing_node_group = ng
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
    sc.render.engine = 'BLENDER_WORKBENCH'
    cam = bpy.data.objects.new('dn', bpy.data.cameras.new('dn')); sc.collection.objects.link(cam); sc.camera = cam
    sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '32'; sc.render.image_settings.color_mode = 'RGBA'
    f = os.path.join(a.out, '_dn.exr'); sc.render.filepath = f
    bpy.ops.render.render(write_still=True, scene=sc.name)
    r = bpy.data.images.load(f, check_existing=False)
    out = np.empty(w * h * 4, np.float32); r.pixels.foreach_get(out)
    bpy.data.images.remove(r); bpy.data.scenes.remove(sc); bpy.data.node_groups.remove(ng)
    return out.reshape(h, w, 4)


def select(ob):
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob


def bake_tex(name, ob, w, h, samples, passes={'DIRECT', 'INDIRECT'}, margin=6, dn=True):
    img = bpy.data.images.new(name, w, h, alpha=True, float_buffer=True); img.colorspace_settings.name = 'Linear Rec.709'
    for m in ob.data.materials:
        n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = img; n.name = 'bake'
        for z in m.node_tree.nodes: z.select = False
        n.select = True; m.node_tree.nodes.active = n
    s.cycles.samples = max(4, samples)
    s.render.bake.margin = margin; s.render.bake.target = 'IMAGE_TEXTURES'
    select(ob)
    bpy.ops.object.bake(type='DIFFUSE', pass_filter=passes, use_clear=True)
    raw = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(raw); raw = raw.reshape(h, w, 4)
    for m in ob.data.materials: m.node_tree.nodes.remove(m.node_tree.nodes['bake'])
    if not dn:
        bpy.data.images.remove(img)
        return raw
    d = denoise(img, w, h)
    np.save(os.path.join(a.out, name + '.npy'), d[..., :3].astype(np.float16))
    bpy.data.images.remove(img)
    return d


def job_cull():
    """Faces that no light ever reaches are enclosed: delete them, then repack the atlases."""
    for g, mg in (('A', .0011), ('B', .0014)):
        ob = bpy.data.objects['web_' + g]; me = ob.data; N = 2048
        d = bake_tex('_cull', ob, N, N, 24, margin=0, dn=False)
        lum = d[..., :3].max(-1)
        uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers['light'].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2) * N
        rng = np.random.default_rng(0); dead = []
        for p in me.polygons:
            q = uv[p.loop_start:p.loop_start + p.loop_total]
            w = rng.dirichlet(np.ones(len(q)) * .6, 60) @ q
            i = np.clip(w.astype(int), 0, N - 1)
            if lum[i[:, 1], i[:, 0]].max() < 1e-4: dead.append(p.index)
        sel = np.zeros(len(me.polygons), bool); sel[dead] = True
        big = sum(me.polygons[i].area for i in dead)
        import bmesh
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in dead if me.polygons[i].area > 2e-4], context='FACES'); bm.to_mesh(me); bm.free()
        select(ob); me.uv_layers.active = me.uv_layers['light']
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
        bpy.ops.uv.pack_islands(rotate=True, rotate_method='AXIS_ALIGNED', scale=True, margin_method='FRACTION', margin=mg, shape_method='CONCAVE')
        bpy.ops.object.mode_set(mode='OBJECT')
        uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers['light'].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
        AU = A3 = 0
        for p in me.polygons:
            q = uv[p.loop_start:p.loop_start + p.loop_total]; n = np.roll(q, -1, 0)
            AU += abs((q[:, 0] * n[:, 1] - n[:, 0] * q[:, 1]).sum()) / 2; A3 += p.area
        print(f'  {g}: removed {len(dead)} faces, {big:.0f} m2; left {A3:.0f} m2, fill {AU*100:.0f} %, mean {math.sqrt(AU/A3)*4096:.0f} px/m', flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(a.out, 'web_final.blend'))


def job_A(): bake_tex(f'A_{MODE}', bpy.data.objects['web_A'], int(4096 * q), int(4096 * q), a.samples)
def job_B(): bake_tex(f'B_{MODE}', bpy.data.objects['web_B'], int(4096 * q), int(4096 * q), a.samples)


def hide_from_camera(obs):
    for o in obs: o.visible_camera = False


def job_ground():
    for o in cover: o.hide_render = True
    n = 200
    X, Y = np.meshgrid(np.linspace(CX - RN, CX + RN, n), np.linspace(CY - RN, CY + RN, n), indexing='ij')
    V = np.stack([X, Y, site_model.ground_h(X / F, Y / F) * F + .004], -1).reshape(-1, 3)
    I = np.arange(n * n).reshape(n, n)
    Q = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4)
    me = mesh_np('gbake', V, np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]))
    uv = me.uv_layers.new(name='light')
    vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', vi)
    uv.data.foreach_set('uv', np.stack([(V[vi, 0] - CX + RN) / (2 * RN), (V[vi, 1] - CY + RN) / (2 * RN)], 1).astype(np.float32).ravel())
    ob = link('gbake', me, bpy.data.materials['Lawn soil'], s.collection)
    gnd.hide_render = True
    bake_tex(f'ground_{MODE}', ob, int(2560 * q), int(2560 * q), a.samples)
    bpy.data.objects.remove(ob); gnd.hide_render = False
    for o in cover: o.hide_render = False


def job_trees():
    """Light every vertex of the near trees, then average per leaf."""
    mw = bpy.context.view_layer
    out = {}
    nt = [o for o in trees if near(o)]
    # loose leaves lying on the grass and on the terrace
    litter = litter_mesh()
    for kind in ('leaves', 'wood'):
        obs = [o for o in nt if o.name.endswith(kind)]
        co, ls, tris, rnd, tone, names, cnt = [], 0, [], [], [], [], []
        for o in obs:
            me = o.data; n = len(me.vertices)
            v = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3)
            m = np.array(o.matrix_basis); v = v @ m[:3, :3].T + m[:3, 3]
            t = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', t)
            co.append(v); tris.append(t.reshape(-1, 3) + ls); ls += n
            if kind == 'leaves':
                r = np.empty(len(me.polygons), np.float32); me.attributes['rnd'].data.foreach_get('value', r)
                rnd.append(r * .38 + o.color[0] * .62)
            names.append(o.name); cnt.append(n)
        me = mesh_np('bake_' + kind, np.concatenate(co), np.concatenate(tris), np.concatenate(rnd) if rnd else None)
        if kind == 'leaves':
            mat = bpy.data.materials['Autumn leaves'].copy()                 # colour already resolved per leaf: bypass the object colour
            nt_ = mat.node_tree; at = next(n for n in nt_.nodes if n.type == 'ATTRIBUTE'); ra = next(n for n in nt_.nodes if n.type == 'VALTORGB')
            nt_.links.new(at.outputs['Fac'], ra.inputs[0])
        else: mat = bpy.data.materials['Bark']
        if kind == 'wood': smooth(me)
        ob = link('bake_' + kind, me, mat, s.collection)
        for o in obs: o.hide_render = True
        out[kind] = (ob, names, cnt, obs)
    res = {}
    for kind, ob in (('leaves', out['leaves'][0]), ('wood', out['wood'][0]), ('litter', litter)):
        at = ob.data.color_attributes.new('bk', 'FLOAT_COLOR', 'POINT'); ob.data.color_attributes.active_color = at
        s.render.bake.target = 'VERTEX_COLORS'
        s.cycles.samples = max(4, a.samples // 3)
        select(ob)
        t = time.time()
        if kind == 'wood': bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'})
        else: bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT', 'COLOR'})
        n = len(ob.data.vertices)
        c = np.empty(n * 4, np.float32); ob.data.color_attributes['bk'].data.foreach_get('color', c)
        v = np.empty(n * 3, np.float32); ob.data.vertices.foreach_get('co', v)
        res[kind + '_c'] = c.reshape(-1, 4)[:, :3]; res[kind + '_v'] = v.reshape(-1, 3)
        if kind == 'wood':
            t_ = np.empty(len(ob.data.loops), np.int32); ob.data.loops.foreach_get('vertex_index', t_); res['wood_t'] = t_
            nn = np.empty(n * 3, np.float32); ob.data.vertices.foreach_get('normal', nn); res['wood_n'] = nn.reshape(-1, 3)
        print('  baked', kind, n, f'{time.time()-t:.0f}s', 'mean', c.reshape(-1, 4)[:, :3].mean(0), flush=True)
    for kind in ('leaves', 'wood'):
        res[kind + '_names'] = np.array(out[kind][1]); res[kind + '_count'] = np.array(out[kind][2])
        for o in out[kind][3]: o.hide_render = False
        bpy.data.objects.remove(out[kind][0])
    bpy.data.objects.remove(litter)
    np.savez(os.path.join(a.out, f'trees_{MODE}.npz'), **res)


def job_litter():
    """The fallen leaves alone (same leaves as in job_trees)."""
    ob = litter_mesh()
    at = ob.data.color_attributes.new('bk', 'FLOAT_COLOR', 'POINT'); ob.data.color_attributes.active_color = at
    s.render.bake.target = 'VERTEX_COLORS'; s.cycles.samples = max(4, a.samples); select(ob)
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT', 'COLOR'})
    n = len(ob.data.vertices); c = np.empty(n * 4, np.float32); ob.data.color_attributes['bk'].data.foreach_get('color', c)
    v = np.empty(n * 3, np.float32); ob.data.vertices.foreach_get('co', v)
    np.savez(os.path.join(a.out, f'litter_{MODE}.npz'), c=c.reshape(-1, 4)[:, :3], v=v.reshape(-1, 3)); bpy.data.objects.remove(ob)


def litter_mesh(n=42000):
    """A subset of the leaves really lying on the ground of the full scene."""
    rng = np.random.default_rng(11)
    V, R = [], []
    for e in cover:
        if not e.name.startswith('Leaf litter emitter'): continue
        ch = e.children[0].data
        lv = np.empty(len(ch.vertices) * 3, np.float32); ch.vertices.foreach_get('co', lv); lv = lv.reshape(-1, 13, 3)
        r = np.empty(len(ch.polygons), np.float32); ch.attributes['rnd'].data.foreach_get('value', r); r = r.reshape(-1, 12)[:, 0]
        ev = np.empty(len(e.data.vertices) * 3, np.float32); e.data.vertices.foreach_get('co', ev); ev = ev.reshape(-1, 4, 3)
        c = ev.mean(1); x = ev[:, 1] - ev[:, 0]; sc = np.linalg.norm(x, axis=1); x /= sc[:, None]; y = np.stack([-x[:, 1], x[:, 0], 0 * sc], 1)
        for k in range(len(c)):
            V.append(c[k] + sc[k] * (lv[..., 0:1] * x[k] + lv[..., 1:2] * y[k]) + lv[..., 2:3] * [0, 0, sc[k]]); R.append(r)
    V, R = np.concatenate(V), np.concatenate(R)
    c = V[:, 0]
    d = np.hypot((c[:, 0] - 8) / 1.25, c[:, 1] + 3)
    w = np.exp(-(d / 13.0) ** 2) + .02 * (d < 30)
    k = rng.choice(len(V), n, replace=False, p=w / w.sum())
    V, R = V[k], R[k]
    t = bpy.data.objects['Leaves on the terrace'].data
    tv = np.empty(len(t.vertices) * 3, np.float32); t.vertices.foreach_get('co', tv)
    tr = np.empty(len(t.polygons), np.float32); t.attributes['rnd'].data.foreach_get('value', tr)
    V = np.concatenate([V, tv.reshape(-1, 13, 3)]); R = np.concatenate([R, tr.reshape(-1, 12)[:, 0]])
    V[..., 2] += .012
    T = (np.arange(len(V))[:, None, None] * 13 + site_model.MAPLE[1][None]).reshape(-1, 3)
    P = V.reshape(-1, 3)[T]; nz = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])[:, 2].reshape(-1, 12).sum(1)
    T = T.reshape(-1, 12, 3); T[nz < 0] = T[nz < 0][:, :, ::-1]; T = T.reshape(-1, 3)              # light the side seen from above
    return link('bake_litter', mesh_np('bake_litter', V.reshape(-1, 3), T, np.repeat(R, 12)), bpy.data.materials['Leaf litter'], s.collection)


def render(name, w, h, samples, border=None, colour_only=False):
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100
    s.render.use_border = border is not None; s.render.use_crop_to_border = border is not None
    if border: s.render.border_min_x, s.render.border_max_x, s.render.border_min_y, s.render.border_max_y = 0, 1, *border
    s.cycles.samples, s.cycles.use_adaptive_sampling, s.cycles.adaptive_threshold = max(4, samples), True, .02
    s.cycles.use_denoising = True
    vl = bpy.context.view_layer
    ims = s.render.image_settings
    if colour_only:
        ims.media_type = 'MULTI_LAYER_IMAGE'; ims.file_format = 'OPEN_EXR_MULTILAYER'; vl.use_pass_diffuse_color = True
        ng = bpy.data.node_groups.new('col', 'CompositorNodeTree'); ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
        r, o = ng.nodes.new('CompositorNodeRLayers'), ng.nodes.new('NodeGroupOutput')
        bpy.context.view_layer.update()
        ng.links.new(r.outputs['Diffuse Color'], o.inputs[0]); s.compositing_node_group = ng
    ims.media_type = 'IMAGE'; ims.file_format = 'OPEN_EXR'; ims.color_depth = '16'; ims.color_mode = 'RGB'
    f = os.path.join(a.out, name + '.exr'); s.render.filepath = f
    bpy.ops.render.render(write_still=True)
    s.compositing_node_group = None
    i = bpy.data.images.load(f, check_existing=False); W_, H_ = i.size
    d = np.empty(W_ * H_ * 4, np.float32); i.pixels.foreach_get(d); bpy.data.images.remove(i); os.remove(f)
    np.save(os.path.join(a.out, name + '.npy'), d.reshape(H_, W_, 4)[..., :3].astype(np.float16))
    s.render.use_border = False


def panocam(loc, clip=.05):
    cam = bpy.data.cameras.new('pano'); ob = bpy.data.objects.new('pano', cam); s.collection.objects.link(ob)
    cam.type = 'PANO'; cam.panorama_type = 'EQUIRECTANGULAR'; cam.clip_start, cam.clip_end = clip, 3000
    ob.location = loc; ob.rotation_euler = (math.pi / 2, 0, 0); s.camera = ob                  # image centre looks north (+y)


def job_pano():
    """Everything beyond the near zone: distant woods, river and sky."""
    hide_from_camera(houseobs + [o for o in trees if near(o)] + cover)
    panocam((CX, CY, 2.6), 1.0)
    render(f'pano_{MODE}', int(8192 * q), int(4096 * q), a.samples // 2, (.42, 1.0))


def job_env():
    hide_from_camera(houseobs)
    panocam((8.0, -4.0, 3.0))
    render(f'env_{MODE}', int(2048 * max(q, .5)), int(1024 * max(q, .5)), a.samples // 2)


def job_envin():
    panocam((52 * F, 7.0 * F, (FL + 4.6) * F))
    render(f'envin_{MODE}', int(1536 * max(q, .5)), int(768 * max(q, .5)), a.samples)


def ortho(x, y, z, w):
    cam = bpy.data.cameras.new('o'); ob = bpy.data.objects.new('o', cam); s.collection.objects.link(ob)
    cam.type, cam.ortho_scale, cam.clip_end = 'ORTHO', w, 200; ob.location = (x, y, z); ob.rotation_euler = (0, 0, 0); s.camera = ob


def job_albedo():
    """Colour of the lawn with its grass and fallen leaves, seen from above."""
    for o in houseobs + trees: o.hide_render = True
    bpy.data.objects['Leaves on the terrace'].hide_render = True
    for o in cover: o.visible_camera = True
    ortho(CX, CY, 60, 2 * RN)
    render('albedo', int(4096 * q), int(4096 * q), 24, colour_only=True)


def job_tex():
    """Colour textures of the procedural materials, from flat test panels."""
    for o in list(s.collection.all_objects): o.hide_render = True
    c = s.collection
    def panel(name, mat, w, h, rows=1, cols=1, px=1024, flip=False):
        obs = []
        if name == 'slab':                                            # 4 x 4 travertine slabs, each one an island
            v, f = [], []
            for i in range(4):
                for j in range(4):
                    o_ = len(v); x0, y0 = i * w / 4, j * h / 4
                    v += [(x0, y0, 0), (x0 + w / 4, y0, 0), (x0 + w / 4, y0 + h / 4, 0), (x0, y0 + h / 4, 0)]; f.append((o_, o_ + 1, o_ + 2, o_ + 3))
            me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); obs.append(link(name, me, mat, c, (0, 0, 0)))
            ortho(w / 2, h / 2, 5, max(w, h))
        else:                                                         # wood: vertical plate seen from the front
            me = bpy.data.meshes.new(name)
            me.from_pydata([(0, 0, 0), (w, 0, 0), (w, 0, h), (0, 0, h)] if not flip else [(0, 0, 0), (h, 0, 0), (h, w, 0), (0, w, 0)], [], [(0, 1, 2, 3)]); obs.append(link(name, me, mat, c))
            if flip: ortho(h / 2, w / 2, 5, max(w, h)); s.camera.rotation_euler = (0, 0, math.pi / 2)
            else: ortho(0, 0, 0, max(w, h)); s.camera.location = (w / 2, -5, h / 2); s.camera.rotation_euler = (math.pi / 2, 0, 0)
        k = px / max(w, h)
        render('tex_' + name, round(w * k), round(h * k), 16, colour_only=True)
        for o in obs: bpy.data.objects.remove(o)
    G = bpy.data.materials
    panel('slab', G['Travertine floor'], 4 * 2.75 * F, 4 * 2.0 * F, px=2048)
    panel('prima', G['Primavera veneer'], 1.2, 2.4, px=2048)
    panel('teak', G['Teak veneer'], .9, 1.8, px=1024)
    panel('walnut', G['Table wood'], .9, 1.8, px=1024, flip=True)
    # bark: a lit plate, so that the relief is part of the texture
    sun = bpy.data.objects['Sun']; sun.hide_render = False; sun.data.energy = 3.2; sun.rotation_euler = (math.radians(52), 0, math.radians(38))
    me = bpy.data.meshes.new('bark'); me.from_pydata([(0, 0, 0), (1.6, 0, 0), (1.6, 0, 3.2), (0, 0, 3.2)], [], [(0, 1, 2, 3)]); link('bark', me, G['Bark'], c)
    ortho(0, 0, 0, 3.2); s.camera.location = (.8, -5, 1.6); s.camera.rotation_euler = (math.pi / 2, 0, 0)
    render('tex_bark', 512, 1024, 32)
    d = np.load(os.path.join(a.out, 'tex_bark.npy')).astype(np.float32); d /= d.mean((0, 1)); np.save(os.path.join(a.out, 'tex_bark.npy'), d.astype(np.float16))


for j in a.jobs.split(','):
    t = time.time()
    for o in houseobs + trees + cover: o.visible_camera = True
    globals()['job_' + j]()
    print(f'JOB {j} {MODE} {time.time()-t:.0f}s', flush=True)
