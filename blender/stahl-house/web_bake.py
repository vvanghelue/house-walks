"""Step 2 of the web version: bake light with Cycles.
blender -b bake/web.blend -P web_bake.py -- --out bake --mode day|dusk --jobs A,B,C,S,ground,plants,rock,pano,far,env [--quality 1.0]    (both states)
blender -b bake/web.blend -P web_bake.py -- --out bake --jobs albedo,tex                                                           (once)
Linear results are stored as .npy / .npz; web_export.py encodes them."""
import bpy, sys, os, time, math, argparse
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'shared')]
from common import *
import site_model, looks, mats

ap = argparse.ArgumentParser()
ap.add_argument('--out'); ap.add_argument('--mode', default='day'); ap.add_argument('--jobs'); ap.add_argument('--quality', type=float, default=1.0); ap.add_argument('--samples', type=int, default=128)
a = ap.parse_args(sys.argv[sys.argv.index('--') + 1:]); a.out = os.path.abspath(a.out); q = a.quality
os.makedirs(a.out, exist_ok=True)
s = bpy.context.scene; D = bpy.data.objects; COL = bpy.data.collections; MAT = bpy.data.materials
s.render.engine = 'CYCLES'
p = bpy.context.preferences.addons['cycles'].preferences
p.compute_device_type = 'METAL'; p.get_devices()
for d in p.devices: d.use = d.type == 'METAL'
s.cycles.device = 'GPU'
s.cycles.max_bounces, s.cycles.transparent_max_bounces, s.cycles.sample_clamp_indirect, s.cycles.diffuse_bounces = 10, 24, 6, 6
s.cycles.caustics_reflective = s.cycles.caustics_refractive = False
s.render.use_persistent_data = True
MODE = a.mode
looks.apply('5' if MODE == 'dusk' else '1')
s.view_settings.view_transform = 'Standard'; s.view_settings.look = 'None'; s.view_settings.exposure = 0
CX, CY, RN = 6.7, 9.8, 44.0                                       # centre of the near zone and its radius (m); same in web_prepare.py and web_export.py
near = lambda o: math.sqrt((o.location.x - CX) ** 2 + (o.location.y - CY) ** 2 + (o.location.z - 2.6) ** 2) < RN - 1
G = lambda n: list(COL[n].objects)
trees, cover, rocks, water = G('Trees'), G('Undergrowth'), [D[n] for n in ('Hearth stones', 'Retaining wall', 'Blades')], D['Water']; slope = G('Slope')
for o in list(cover):
    cover += [c for c in o.children if c not in cover]
house = [D['web_' + g] for g in 'ABCS'] + [D['web_glass']]
web = {n: D['web_' + n] for n in ('olive', 'oak', 'bush', 'straw', 'wood', 'rock', 'blade')}
near_trees = [o for o in trees if near(o)]; near_rocks = rocks


def reset():
    for o in D:
        if o.type in ('MESH', 'CURVE'): o.visible_camera = True
    for o in trees + cover + rocks + house + [D['Ground']]: o.hide_render = False
    for o in web.values(): o.hide_render = True
    water.hide_render = True                                         # drawn by the viewer; present only in the pictures used for reflections


def hide(*obs):
    for l in obs:
        for o in (l if isinstance(l, list) else [l]): o.hide_render = True


def show(o): o.hide_render = False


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
    f = os.path.join(a.out, f'_dn_{os.getpid()}.exr'); sc.render.filepath = f
    bpy.ops.render.render(write_still=True, scene=sc.name)
    r = bpy.data.images.load(f, check_existing=False)
    out = np.empty(w * h * 4, np.float32); r.pixels.foreach_get(out)
    bpy.data.images.remove(r); bpy.data.scenes.remove(sc); bpy.data.node_groups.remove(ng); os.remove(f)
    return out.reshape(h, w, 4)


def select(ob):
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob


def bake_tex(name, ob, n, samples, passes={'DIRECT', 'INDIRECT'}, margin=6, dn=True):
    img = bpy.data.images.new(name, n, n, alpha=True, float_buffer=True); img.colorspace_settings.name = 'Linear Rec.709'
    for m in ob.data.materials:
        k = m.node_tree.nodes.new('ShaderNodeTexImage'); k.image = img; k.name = 'bake'
        for z in m.node_tree.nodes: z.select = False
        k.select = True; m.node_tree.nodes.active = k
    s.cycles.samples = max(4, samples); s.render.bake.margin = margin; s.render.bake.target = 'IMAGE_TEXTURES'
    ob.data.uv_layers.active = ob.data.uv_layers['light']; ob.data.uv_layers['light'].active_render = True
    select(ob); bpy.ops.object.bake(type='DIFFUSE', pass_filter=passes, use_clear=True)
    for m in ob.data.materials: m.node_tree.nodes.remove(m.node_tree.nodes['bake'])
    if dn: d = denoise(img, n, n)
    else: d = np.empty(n * n * 4, np.float32); img.pixels.foreach_get(d); d = d.reshape(n, n, 4)
    np.save(os.path.join(a.out, name + '.npy'), d[..., :3].astype(np.float16)); bpy.data.images.remove(img)


def job_A(): bake_tex(f'A_{MODE}', D['web_A'], int(4096 * q), a.samples)
def job_B(): bake_tex(f'B_{MODE}', D['web_B'], int(3072 * q), a.samples)
def job_C(): bake_tex(f'C_{MODE}', D['web_C'], int(3072 * q), a.samples)
def job_S(): bake_tex(f'S_{MODE}', D['web_S'], int(3072 * q), a.samples, margin=2)


def job_ground():
    hide(cover, D['Ground']); n = 513
    X, Y = np.meshgrid(np.linspace(CX - RN, CX + RN, n), np.linspace(CY - RN, CY + RN, n), indexing='ij')
    V = np.stack([X, Y, site_model.ground_h(X / F, Y / F) * F], -1).reshape(-1, 3); np.save(os.path.join(a.out, 'height.npy'), V[:, 2].reshape(n, n).astype(np.float32))
    I = np.arange(n * n).reshape(n, n); Q = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4)
    me = mesh_np('gbake', V, np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])); smooth(me); uv = me.uv_layers.new(name='light')
    vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', vi)
    uv.data.foreach_set('uv', np.stack([(V[vi, 0] - CX + RN) / (2 * RN), (V[vi, 1] - CY + RN) / (2 * RN)], 1).astype(np.float32).ravel())
    ob = link('gbake', me, MAT['Hillside'], s.collection); bake_tex(f'ground_{MODE}', ob, int(3072 * q), a.samples); bpy.data.objects.remove(ob)


def vertex(ob, samples, colour):
    at = ob.data.color_attributes.get('bk') or ob.data.color_attributes.new('bk', 'FLOAT_COLOR', 'POINT'); ob.data.color_attributes.active_color = at
    s.render.bake.target = 'VERTEX_COLORS'; s.cycles.samples = max(4, samples); select(ob); t = time.time()
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT', 'COLOR'} if colour else {'DIRECT', 'INDIRECT'})
    n = len(ob.data.vertices); c = np.empty(n * 4, np.float32); ob.data.color_attributes['bk'].data.foreach_get('color', c); c = c.reshape(-1, 4)[:, :3]
    print('  baked', ob.name, n, f'{time.time()-t:.0f}s mean', c.mean(0), flush=True); return c


def job_plants():
    hide(near_trees, cover); names = ('olive', 'oak', 'bush', 'straw', 'wood')
    for n in names: show(web[n])
    for n in names:
        c = vertex(web[n], a.samples // 3, n != 'wood')
        np.save(os.path.join(a.out, f'{n}_{MODE}.npy'), (c if n in ('wood', 'straw') else c.reshape(-1, 5, 3).mean(1)).astype(np.float32))


def job_rock():
    hide(near_rocks); show(web['rock']); show(web['blade'])
    for n in ('blade', 'rock'): np.save(os.path.join(a.out, f'{n}_{MODE}.npy'), vertex(web[n], a.samples, True))


def render(name, w, h, samples, border=None, colour_only=False, alpha=False):
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100
    s.render.use_border = border is not None; s.render.use_crop_to_border = border is not None
    if border: s.render.border_min_x, s.render.border_max_x, s.render.border_min_y, s.render.border_max_y = 0, 1, *border
    s.cycles.samples, s.cycles.use_adaptive_sampling, s.cycles.adaptive_threshold = max(4, samples), True, .02
    s.cycles.use_denoising = True; vl = bpy.context.view_layer; ims = s.render.image_settings
    if colour_only:
        ims.media_type = 'MULTI_LAYER_IMAGE'; ims.file_format = 'OPEN_EXR_MULTILAYER'; vl.use_pass_diffuse_color = True
        ng = bpy.data.node_groups.new('col', 'CompositorNodeTree'); ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
        r, o = ng.nodes.new('CompositorNodeRLayers'), ng.nodes.new('NodeGroupOutput'); vl.update()
        ng.links.new(r.outputs['Diffuse Color'], o.inputs[0]); s.compositing_node_group = ng
    ims.media_type = 'IMAGE'; ims.file_format = 'OPEN_EXR'; ims.color_depth = '16'; ims.color_mode = 'RGBA' if alpha else 'RGB'; s.render.film_transparent = alpha
    f = os.path.join(a.out, f'{name}_{os.getpid()}.exr'); s.render.filepath = f
    bpy.ops.render.render(write_still=True); s.compositing_node_group = None
    i = bpy.data.images.load(f, check_existing=False); W_, H_ = i.size
    d = np.empty(W_ * H_ * 4, np.float32); i.pixels.foreach_get(d); bpy.data.images.remove(i); os.remove(f)
    d = d.reshape(H_, W_, 4)[..., :4 if alpha else 3]; np.save(os.path.join(a.out, name + '.npy'), d.astype(np.float16)); s.render.use_border = False; return d


def panocam(loc, clip=.05, end=150000., turn=0, lon=None, lat=None):
    cam = bpy.data.cameras.new('pano'); ob = bpy.data.objects.new('pano', cam); s.collection.objects.link(ob)
    cam.type = 'PANO'; cam.panorama_type = 'EQUIRECTANGULAR'; cam.clip_start, cam.clip_end = clip, end
    if lon: cam.longitude_min, cam.longitude_max = -math.radians(lon), math.radians(lon)
    if lat: cam.latitude_min, cam.latitude_max = math.radians(lat[0]), math.radians(lat[1])
    ob.location = loc; ob.rotation_euler = (math.pi / 2, 0, math.radians(turn)); s.camera = ob       # image centre looks north (+y), or south with turn = 180


def nocam(*obs):
    for l in obs:
        for o in l: o.visible_camera = False


def one_sided():
    """The picture starts in the middle of the slopes: their undersides must not show."""
    for n in ('Hillside', 'City ground', 'City buildings', 'Slope plaster 0', 'Slope plaster 1', 'Slope plaster 2', 'Slope roof', 'Roof tiles', 'Slope windows'):
        t = MAT[n].node_tree; o = next(k for k in t.nodes if k.type == 'OUTPUT_MATERIAL'); sh = o.inputs['Surface'].links[0].from_socket; g, x, m = (t.nodes.new('ShaderNode' + k) for k in ('NewGeometry', 'BsdfTransparent', 'MixShader'))
        t.links.new(g.outputs['Backfacing'], m.inputs[0]); t.links.new(sh, m.inputs[1]); t.links.new(x.outputs[0], m.inputs[2]); t.links.new(m.outputs[0], o.inputs['Surface'])


def job_pano():
    """The slopes between the near zone and the city: a picture with holes, 60 degrees below the horizon to 45 above."""
    one_sided(); nocam(house, near_trees, near_rocks, cover); panocam((CX, CY, 2.6), RN - .8, 420., lat=(-60, 45)); render(f'pano_{MODE}', int(8192 * q), int(2389 * q), a.samples // 2, alpha=True)


def job_far():
    """Everything further away, which the viewer keeps at infinity: sky and hills all around, and the city in finer detail."""
    one_sided(); nocam(house, near_trees, near_rocks, cover); panocam((CX, CY, 2.6), 420., lat=(-35, 90)); render(f'far_{MODE}', int(5760 * q), int(2000 * q), a.samples // 2)
    panocam((CX, CY, 2.6), 250., turn=180, lon=105, lat=(-32, 5)); render(f'city_{MODE}', int(8192 * q), int(1444 * q), a.samples // 2)


def job_env():
    w, h = int(2048 * max(q, .5)), int(1024 * max(q, .5)); show(water)
    nocam(house); panocam((26 * F, 27 * F, 5 * F)); render(f'env_{MODE}', w, h, a.samples // 2)               # seen by the windows
    reset(); show(water); panocam((50 * F, 9 * F, 5 * F)); render(f'envin_{MODE}', w * 3 // 4, h * 3 // 4, a.samples)
    show(water); water.hide_render = True; panocam((15 * F, 30 * F, .5 * F)); render(f'envpool_{MODE}', w, h, a.samples)      # seen by the pool on phones and headsets


def ortho(x, y, z, w, r=(0, 0, 0)):
    cam = bpy.data.cameras.new('o'); ob = bpy.data.objects.new('o', cam); s.collection.objects.link(ob)
    cam.type, cam.ortho_scale, cam.clip_end = 'ORTHO', w, 400; ob.location = (x, y, z); ob.rotation_euler = r; s.camera = ob


def job_albedo():
    """Colour of the garden, seen from above."""
    hide(house, trees, rocks, cover); ortho(CX, CY, 90, 2 * RN)
    render('albedo', int(4096 * q), int(4096 * q), 24, colour_only=True)


def job_tex():
    """Colour textures of the procedural materials, from flat test panels (seen from the front, so the relief is flat colour)."""
    for o in list(s.collection.all_objects): o.hide_render = True
    M = mats.build()
    def panel(name, mat, w, h, px, relief=False):
        me = bpy.data.meshes.new(name); me.from_pydata([(0, 0, 0), (w, 0, 0), (w, 0, h), (0, 0, h)], [], [(0, 1, 2, 3)])
        o = link(name, me, mat, s.collection); ortho(w / 2, -5, h / 2, max(w, h), (math.pi / 2, 0, 0)); k = px / max(w, h)
        d = render('tex_' + name, round(w * k), round(h * k), 24 if relief else 16, colour_only=not relief); bpy.data.objects.remove(o)
        if relief: np.save(os.path.join(a.out, f'tex_{name}.npy'), (d / d.mean((0, 1))).astype(np.float16))
        print(' ', name, d.mean((0, 1)), flush=True)
    panel('joinery', M['mahogany'], .9, 1.8, 1024); panel('concrete', M['floor'], 8, 8, 2048); panel('terrace', M['terrace'], 8, 8, 2048); panel('pooltile', M['pooltile'], .8, .8, 1024); panel('bluetile', M['bluetile'], .4, .4, 512)
    sun = D['Sun']; sun.hide_render = False; sun.data.energy = 3.2; sun.rotation_euler = (math.radians(52), 0, math.radians(38))
    panel('bark', M['bark'], 1.6, 3.2, 1024, True); panel('mulch', M['ground'], 1.6, 1.6, 1024, True); panel('pebble', M['pebble'], 1.6, 1.6, 1024, True); panel('boulder', M['stone'], 2, 2, 1024, True)


for j in a.jobs.split(','):
    t = time.time(); reset(); globals()['job_' + j](); print(f'JOB {j} {MODE} {time.time()-t:.0f}s', flush=True)
