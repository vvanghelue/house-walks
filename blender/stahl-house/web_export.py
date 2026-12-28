"""Step 3 of the web version: encode baked light, textures and geometry for the viewer.
blender -b bake/web.blend -P web_export.py -- bake <data dir> [textures|geometry] [names]     (both parts by default; names: only these pictures, for example A_day,A_dusk)
Then web_pack.mjs writes the final geometry files."""
import bpy, sys, os, json, math
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'shared')]
from common import F
from webenc import *
import site_model
A = sys.argv[sys.argv.index('--') + 1:]; BK, DATA = os.path.abspath(A[0]), os.path.abspath(A[1]); PART = A[2] if len(A) > 2 else ''; ONLY = A[3].split(',') if len(A) > 3 else None
os.makedirs(DATA, exist_ok=True); CX, CY, RN = 6.7, 9.8, 44.0
man = {'tex': {}, 'mesh': [], 'centre': [CX, CY], 'near': RN}; O = Out(BK, DATA, man); put = O.put
load = lambda n: np.load(os.path.join(BK, n + '.npy')); D = bpy.data.objects
def mesh(n):
    me = D[n].data; me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', t)
    v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); M = np.array(D[n].matrix_basis); return v.reshape(-1, 3) @ M[:3, :3].T.astype(np.float32) + M[:3, 3].astype(np.float32), t.reshape(-1, 3)

# ---------------------------------------------------------------- textures
if PART != 'geometry':
    if ONLY:                                       # skip the other pictures
        full = O.image; O.image = lambda n, *r, **k: full(n, *r, **k) if n in ONLY else None; keep = load; load = lambda n: keep(n) if n in ONLY or n[:3] in ('alb', 'tex') else np.zeros((4, 4, 3), np.float32)
    from mathutils.bvhtree import BVHTree
    Z = np.load(os.path.join(BK, 'solid.npz')); bvh = BVHTree.FromPolygons(Z['v'].tolist(), Z['t'].tolist(), all_triangles=True)
    for g in 'ABCS':
        if ONLY and not any(f'{g}_{m}' in ONLY for m in ('day', 'dusk')): continue
        me = D['web_' + g].data; me.calc_loop_triangles(); nt = len(me.loop_triangles); tl, tv = np.empty(nt * 3, np.int32), np.empty(nt * 3, np.int32); me.loop_triangles.foreach_get('loops', tl); me.loop_triangles.foreach_get('vertices', tv)
        uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers['light'].data.foreach_get('uv', uv); v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); P = v.reshape(-1, 3)[tv].reshape(-1, 3, 3)
        cov, bad, label = buried(uv.reshape(-1, 2)[tl].reshape(-1, 3, 2), P, norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])), len(load(f'{g}_day')), bvh, 2 if g in 'AC' else 1)
        for m, S in (('day', 2.0), ('dusk', 1.5)): O.image(f'{g}_{m}', clean_buried(load(f'{g}_{m}'), cov, bad, label if g in 'AB' else None), S, -60, True)
    for m, SP in (('day', 4.0), ('dusk', 1.5)):
        O.image(f'ground_{m}', load(f'ground_{m}'), 2.0 if m == 'day' else .4, 84)
        if not ONLY or f'pano_{m}' in ONLY: p = load(f'pano_{m}').astype(np.float32); O.image(f'pano_{m}', fill_holes(p), 1.5 if m == 'day' else .3, 84, alpha=p[..., 3])
        O.image(f'far_{m}', load(f'far_{m}'), SP if m == 'day' else .6, 86); O.image(f'city_{m}', load(f'city_{m}'), SP if m == 'day' else 1.2, 86)
        for n in ('env', 'envin', 'envpool'): O.image(f'{n}_{m}', load(f'{n}_{m}'), SP, 84)
    O.image('albedo', load('albedo'), .6, 80); tile = lambda n: load('tex_' + n)[3:-3, 3:-3]             # the outer texels of a test panel are mixed with the sky
    for n in ('joinery', 'concrete', 'terrace', 'pooltile', 'bluetile'): O.image(n, tile(n), 1.0, 88)
    for n in ('bark', 'boulder', 'mulch', 'pebble'): O.image(n, tile(n), 3.0, 84)
    if ONLY: man['tex'] = {**json.load(open(os.path.join(BK, 'tex.json'))), **man['tex']}
    json.dump(man['tex'], open(os.path.join(BK, 'tex.json'), 'w'))
if PART == 'textures': sys.exit(0)

# ---------------------------------------------------------------- house
for g in ('A', 'B', 'C', 'S', 'glass'):
    me = D['web_' + g].data; me.calc_loop_triangles(); nt, nl = len(me.loop_triangles), len(me.loops)
    tl = np.empty(nt * 3, np.int32); me.loop_triangles.foreach_get('loops', tl); tm = np.empty(nt, np.int32); me.loop_triangles.foreach_get('material_index', tm)
    vi = np.empty(nl, np.int32); me.loops.foreach_get('vertex_index', vi); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = yup(co.reshape(-1, 3))
    no = np.empty(nl * 3, np.float32); me.corner_normals.foreach_get('vector', no); no = yup(no.reshape(-1, 3)); lu, tu = np.empty(nl * 2, np.float32), np.empty(nl * 2, np.float32)
    me.uv_layers['light'].data.foreach_get('uv', lu); me.uv_layers['tex'].data.foreach_get('uv', tu); lu, tu = lu.reshape(-1, 2), tu.reshape(-1, 2)
    for k, mat in enumerate(me.materials):
        l = tl.reshape(-1, 3)[tm == k].ravel()
        if not len(l): continue
        rec = np.concatenate([co[vi[l]], np.round(no[l] * 127), np.round(lu[l] * 65535), tu[l]], 1).astype(np.float32); u, inv = np.unique(np.round(rec, 4), axis=0, return_inverse=True)
        nn = np.zeros((len(u), 4), np.int8); nn[:, :3] = u[:, 3:6]
        man['mesh'].append({'group': g, 'mat': mat.name, 'pos': put(u[:, :3].astype(np.float32)), 'nor': put(nn), 'luv': put(np.clip(u[:, 6:8], 0, 65535).astype(np.uint16)), 'tuv': put(u[:, 8:10].astype(np.float32)), 'idx': put(inv.ravel().astype(np.uint32))})
print('house', round(len(O.blob) / 1e6, 1), 'MB')

# ---------------------------------------------------------------- ground, rocks
h = load('height'); lo, hi = float(h.min()), float(h.max()); man['height'] = {'n': h.shape[0], 'lo': lo, 'hi': hi, 'z': put(np.round((h.T - lo) / (hi - lo) * 65535).astype(np.uint16))}        # rows of constant y
LO, HI = np.array([CX - 60, -52.0, -CY - 60]), np.array([CX + 60, 34.0, -CY + 60]); man['box'] = [LO.tolist(), HI.tolist()]
q16 = lambda v: np.concatenate([np.round(np.clip((yup(v) - LO) / (HI - LO), 0, 1) * 65535).astype(np.uint16), np.zeros((len(v), 1), np.uint16)], 1); c4 = lambda v, S: np.concatenate([enc(v, S), np.zeros((len(v), 1), np.uint8)], 1)
def normals(n):
    me = D[n].data; a = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('normal', a); o = np.zeros((len(me.vertices), 4), np.int8); o[:, :3] = np.round(yup(a.reshape(-1, 3)) * 127); return o
top = lambda c: float(np.ceil(np.percentile(c, 99.8) * 20) / 20); man['light'] = {}
def lit_mesh(n):
    v, t = mesh('web_' + n); d, k = load(n + '_day'), load(n + '_dusk'); s = [top(d), top(k)]; man['light'][n] = s
    return {'pos': put(q16(v)), 'nor': put(normals('web_' + n)), 'day': put(c4(d, s[0])), 'dusk': put(c4(k, s[1])), 'idx': put(t.astype(np.uint32))}
man['rock'] = lit_mesh('rock'); man['blade'] = lit_mesh('blade'); man['straw'] = lit_mesh('straw')

# ---------------------------------------------------------------- plants
man['leaf'] = {}; man['oval'] = ['leaf', 'bush']; b_ = {}; one = lambda n, keep: leaves(mesh('web_' + n)[0], load(n + '_day'), load(n + '_dusk'), keep)
b_['leaf'] = np.concatenate([one('olive', .8), one('oak', .8)]); b_['bush'] = one('bush', .7)
al = np.concatenate(list(b_.values())); SC = [top(al[:, 8:11]), top(al[:, 11:14])]; w_ = {n: load('wood_' + n) for n in ('day', 'dusk')}; man['treeScale'] = {'leaf': SC, 'wood': [top(w_['day']), top(w_['dusk'])]}
for k, b in b_.items():
    p = np.clip((b[:, :3] - LO) / (HI - LO), 0, 1); r = np.round(rng.uniform(0, 1, (len(b), 1)) * 255).astype(np.uint8); c = lambda v, S: np.concatenate([enc(v, S), r], 1)
    man['leaf'][k] = {'n': len(b), 'pos': put(np.round(np.concatenate([p, np.clip(b[:, 3:4] / .6, 0, 1)], 1) * 65535).astype(np.uint16)), 'quat': put(np.round(b[:, 4:8] * 127).astype(np.int8)), 'day': put(c(b[:, 8:11], SC[0])), 'dusk': put(c(b[:, 11:14], SC[1]))}; print(k, len(b), 'leaves')
v, t = mesh('web_wood'); SW = man['treeScale']['wood']; man['wood'] = {'pos': put(q16(v)), 'nor': put(normals('web_wood')), 'day': put(c4(w_['day'], SW[0])), 'dusk': put(c4(w_['dusk'], SW[1])), 'idx': put(t.astype(np.uint32))}; print('wood', len(t), 'triangles', man['light'], man['treeScale'])

# ---------------------------------------------------------------- where to walk, and what stops the pointer
Z = np.load(os.path.join(BK, 'nav.npz')); nav = Z['nav']; man['nav'] = {'n': nav.shape[0], 'layers': nav.shape[2], 'step': float(Z['step']), 'rise': float(Z['rise']), 'z': put(nav)}
VS = .2; B0, B1 = np.array([-7.0, -3.0, -2.4]), np.array([20.0, 22.6, 4.0]); dim = np.ceil((B1 - B0) / VS).astype(int); solid = np.zeros(dim, bool)
for n in ('web_A', 'web_B', 'web_C', 'web_S'):
    v, t = mesh(n); T = v[t]; ar = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / 2; m = np.maximum(1, (ar / .004).astype(int)); i = np.repeat(np.arange(len(T)), m)
    r = rng.uniform(0, 1, (len(i), 2)); fl = r.sum(1) > 1; r[fl] = 1 - r[fl]; p = T[i, 0] + r[:, :1] * (T[i, 1] - T[i, 0]) + r[:, 1:] * (T[i, 2] - T[i, 0]); c = np.floor((p - B0) / VS).astype(int); c = c[((c >= 0) & (c < dim)).all(1)]; solid[tuple(c.T)] = True
man['solid'] = {'lo': B0.tolist(), 'step': VS, 'dim': dim.tolist(), 'bits': put(np.packbits(solid.ravel(), bitorder='little'))}
open(os.path.join(BK, 'geometry.bin'), 'wb').write(O.blob); json.dump(man, open(os.path.join(BK, 'man.json'), 'w'), separators=(',', ':')); print('raw geometry', round(len(O.blob) / 1e6, 1), 'MB')
