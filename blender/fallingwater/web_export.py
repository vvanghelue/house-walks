"""Step 3 of the web version: encode baked light, textures and geometry for the viewer.
blender -b bake/web.blend -P web_export.py -- bake <data dir> [textures|geometry] [names]     (both parts by default; names: only these pictures, for example A_day,A_dusk)
Then web_pack.mjs writes the final geometry files."""
import bpy, sys, os, json, math
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'shared')]
from common import F
from webenc import *
import house, site_model
A = sys.argv[sys.argv.index('--') + 1:]; BK, DATA = os.path.abspath(A[0]), os.path.abspath(A[1]); PART = A[2] if len(A) > 2 else ''; ONLY = A[3].split(',') if len(A) > 3 else None
os.makedirs(DATA, exist_ok=True); CX, CY, RN = -4.0, 0.0, 44.0
man = {'tex': {}, 'mesh': [], 'centre': [CX, CY], 'near': RN}; O = Out(BK, DATA, man); put = O.put
load = lambda n: np.load(os.path.join(BK, n + '.npy')); D = bpy.data.objects
def mesh(n):
    me = D[n].data; me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', t)
    v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); M = np.array(D[n].matrix_basis); return v.reshape(-1, 3) @ M[:3, :3].T.astype(np.float32) + M[:3, 3].astype(np.float32), t.reshape(-1, 3)

# ---------------------------------------------------------------- textures
if PART != 'geometry':
    if ONLY:                                       # skip the other pictures
        full = O.image; O.image = lambda n, *r: full(n, *r) if n in ONLY else None; keep = load; load = lambda n: keep(n) if n in ONLY or n[:3] in ('alb', 'flo', 'tex') else np.zeros((4, 4, 3), np.float32)
    for g in 'ABCS':
        me = D['web_' + g].data; me.calc_loop_triangles(); tl = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('loops', tl)
        uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers['light'].data.foreach_get('uv', uv); tri = uv.reshape(-1, 2)[tl].reshape(-1, 3, 2)
        for m, S in (('day', 2.0), ('dusk', 1.5)): O.image(f'{g}_{m}', clean_edges(load(f'{g}_{m}'), tri) if not ONLY or f'{g}_{m}' in ONLY else 0, S, 97)
    for m, SP in (('day', 4.0), ('dusk', 1.5)):
        O.image(f'ground_{m}', load(f'ground_{m}'), 2.0 if m == 'day' else .4, 84); O.image(f'pano_{m}', load(f'pano_{m}'), SP, 86)
        for n in ('env', 'envin', 'envpool', 'envup'): O.image(f'{n}_{m}', load(f'{n}_{m}'), SP, 84)
    O.image('albedo', load('albedo'), .6, 80); O.image('floor', load('floor'), .5, 84); O.image('walnut', load('tex_walnut'), .4, 84); O.image('concrete', load('tex_concrete'), 1.0, 86)
    for n in ('bark', 'stone', 'boulder'): O.image(n, load('tex_' + n), 2.5, 82)
    if ONLY: man['tex'] = {**json.load(open(os.path.join(BK, 'tex.json'))), **man['tex']}
    json.dump(man['tex'], open(os.path.join(BK, 'tex.json'), 'w'))
if PART == 'textures': sys.exit(0)

# ---------------------------------------------------------------- house
for g in ('A', 'B', 'C', 'glass'):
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

# ---------------------------------------------------------------- masonry: every stone is an instance placed on its wall; its light is read from the light map of the wall
Z = np.load(os.path.join(BK, 'stones.npz')); S, W = Z['stones'], Z['walls']; row = {(int(w[0]), int(w[1])): i for i, w in enumerate(W)}
w = W[[row[int(k), int(f)] for k, f in S[:, :2]]]; u = lambda a: (a - w[:, 3]) / (w[:, 4] - w[:, 3]); v = lambda z: (z - w[:, 5]) / (w[:, 6] - w[:, 5])
uv = lambda a, z: w[:, 7:9] + u(a)[:, None] * w[:, 9:11] + v(z)[:, None] * w[:, 11:13]
turned = np.abs(w[:, 9]) < 1e-9; ctr = np.where((S[:, 1] < 2)[:, None], np.stack([w[:, 2], (S[:, 2] + S[:, 3]) / 2, (S[:, 4] + S[:, 5]) / 2], 1), np.stack([(S[:, 2] + S[:, 3]) / 2, w[:, 2], (S[:, 4] + S[:, 5]) / 2], 1)) * F
sa = np.round(np.stack([S[:, 2], S[:, 4], S[:, 3] - S[:, 2], S[:, 5] - S[:, 4]], 1) * F, 3).astype(np.float32); sb = np.clip(S[:, 6:10] / .3 * 255, 0, 255).round().astype(np.uint8)
sc = np.stack([w[:, 2] * F, S[:, 1] + 4 * turned + np.round(S[:, 10] * .98, 3)], 1).astype(np.float32); suv = np.round(np.concatenate([uv(S[:, 2], S[:, 4]), uv(S[:, 3], S[:, 5])], 1).clip(0, 1) * 65535).astype(np.uint16)
key = np.floor(ctr / [7, 7, 6]).astype(int); man['stones'] = []
for c in np.unique(key, axis=0):
    i = np.where((key == c).all(1))[0]; lo, hi = ctr[i].min(0), ctr[i].max(0); m = yup(((lo + hi) / 2)[None])[0]
    man['stones'].append({'n': len(i), 'sphere': [*map(float, m.round(2)), round(float(np.linalg.norm(hi - lo) / 2 + .8), 2)], 'a': put(sa[i]), 'b': put(sb[i]), 'c': put(sc[i]), 'uv': put(suv[i])})
P, L, I, Nn = [], [], [], []
for q in W:                                                                                  # mortar behind the stones
    k, fc, c, a0, a1, z0, z1 = q[:7]; fc = int(fc); n = len(P); side = 1 if fc % 2 else -1; c += side * .002
    for a, z in ((a0, z0), (a1, z0), (a1, z1), (a0, z1)): P.append((c, a, z) if fc < 2 else (a, c, z))
    for a, b in ((0, 0), (1, 0), (1, 1), (0, 1)): L.append(q[7:9] + a * q[9:11] + b * q[11:13])
    f = [(0, 1, 2), (0, 2, 3)] if fc in (1, 2) else [(2, 1, 0), (3, 2, 0)]; I += [[n + j for j in t] for t in f]; Nn += [(side * 127, 0, 0, 0) if fc < 2 else (0, 0, -side * 127, 0)] * 4
man['mesh'].append({'group': 'S', 'mat': 'Mortar', 'pos': put((yup(np.array(P)) * F).astype(np.float32)), 'nor': put(np.array(Nn, np.int8)), 'luv': put(np.round(np.array(L).clip(0, 1) * 65535).astype(np.uint16)), 'tuv': put(np.array(L, np.float32)), 'idx': put(np.array(I, np.uint32).ravel())})
print(len(S), 'stones in', len(man['stones']), 'groups')

# ---------------------------------------------------------------- ground, water, falls, rocks
h = load('height'); lo, hi = float(h.min()), float(h.max()); man['height'] = {'n': h.shape[0], 'lo': lo, 'hi': hi, 'z': put(np.round((h.T - lo) / (hi - lo) * 65535).astype(np.uint16))}        # rows of constant y
man['water'] = []
for n, env in (('Bear Run upper', 'envup'), ('Bear Run pool', 'envpool'), ('Bear Run lower', 'envpool')):
    v, t = mesh(n); man['water'].append({'env': env, 'pos': put(yup(v).astype(np.float32)), 'idx': put(t.astype(np.uint32))})
LO, HI = np.array([CX - 60, -16.0, -CY - 60]), np.array([CX + 60, 40.0, -CY + 60]); man['box'] = [LO.tolist(), HI.tolist()]
q16 = lambda v: np.concatenate([np.round(np.clip((yup(v) - LO) / (HI - LO), 0, 1) * 65535).astype(np.uint16), np.zeros((len(v), 1), np.uint16)], 1); c4 = lambda v, S: np.concatenate([enc(v, S), np.zeros((len(v), 1), np.uint8)], 1)
def normals(n):
    me = D[n].data; a = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('normal', a); o = np.zeros((len(me.vertices), 4), np.int8); o[:, :3] = np.round(yup(a.reshape(-1, 3)) * 127); return o
top = lambda c: float(np.ceil(np.percentile(c, 99.8) * 20) / 20); man['light'] = {}
def lit_mesh(n):
    v, t = mesh('web_' + n); d, k = load(n + '_day'), load(n + '_dusk'); s = [top(d), top(k)]; man['light'][n] = s
    return {'pos': put(q16(v)), 'nor': put(normals('web_' + n)), 'day': put(c4(d, s[0])), 'dusk': put(c4(k, s[1])), 'idx': put(t.astype(np.uint32))}
man['rock'] = lit_mesh('rock'); f = lit_mesh('fall'); fz = np.load(os.path.join(BK, 'fall.npz')); f['uv'] = put(fz['uv'].astype(np.float32)); f['fade'] = put(np.round(fz['fade'] * 255).astype(np.uint8)); man['fall'] = f
P, T, G, o = [], [], [], 0
for n in ('Foam upper', 'Foam lower'):
    v, t = mesh(n); g = np.empty(len(v), np.float32); D[n].data.attributes['fade'].data.foreach_get('value', g); t = t[(g[t] > .03).any(1)]; u, i = np.unique(t, return_inverse=True); P.append(v[u]); G.append(g[u]); T.append(i.reshape(-1, 3) + o); o += len(u)
man['foam'] = {'pos': put(yup(np.concatenate(P)).astype(np.float32)), 'fade': put(np.round(np.concatenate(G) * 255).astype(np.uint8)), 'idx': put(np.concatenate(T).astype(np.uint32))}

# ---------------------------------------------------------------- plants
man['leaf'] = {}; man['oval'] = ['leaf', 'rhodo', 'fern', 'litter']; b_ = {}
for n, keep in (('leaf', .72), ('rhodo', .62), ('fern', .8), ('litter', .6)): b_[n] = leaves(mesh('web_' + n)[0], load(n + '_day'), load(n + '_dusk'), keep)
lt = b_['litter']
for m_, k_ in (('day', 8), ('dusk', 11)):                                                    # leaves whose baked face is turned away from the sky: up to the light of the ground around them
    g_ = load('ground_' + m_).astype(np.float32); n_ = len(g_); ix = np.clip((lt[:, 0] - CX + RN) / (2 * RN) * n_, 0, n_ - 1).astype(int); iy = np.clip((-lt[:, 2] - CY + RN) / (2 * RN) * n_, 0, n_ - 1).astype(int)
    lt[:, k_:k_ + 3] *= np.clip(.11 * lum(g_[iy, ix]) / np.maximum(lum(lt[:, k_:k_ + 3].astype(np.float32)), 1e-5), 1, 6)[:, None]
al = np.concatenate(list(b_.values())); SC = [top(al[:, 8:11]), top(al[:, 11:14])]; w_ = {n: load('wood_' + n) for n in ('day', 'dusk')}; man['treeScale'] = {'leaf': SC, 'wood': [top(w_['day']), top(w_['dusk'])]}
for k, b in b_.items():
    p = np.clip((b[:, :3] - LO) / (HI - LO), 0, 1); r = np.round(rng.uniform(0, 1, (len(b), 1)) * 255).astype(np.uint8); c = lambda v, S: np.concatenate([enc(v, S), r], 1)
    man['leaf'][k] = {'n': len(b), 'pos': put(np.round(np.concatenate([p, np.clip(b[:, 3:4] / .6, 0, 1)], 1) * 65535).astype(np.uint16)), 'quat': put(np.round(b[:, 4:8] * 127).astype(np.int8)), 'day': put(c(b[:, 8:11], SC[0])), 'dusk': put(c(b[:, 11:14], SC[1]))}; print(k, len(b), 'leaves')
v, t = mesh('web_wood'); SW = man['treeScale']['wood']; man['wood'] = {'pos': put(q16(v)), 'nor': put(normals('web_wood')), 'day': put(c4(w_['day'], SW[0])), 'dusk': put(c4(w_['dusk'], SW[1])), 'idx': put(t.astype(np.uint32))}; print('wood', len(t), 'triangles', man['light'], man['treeScale'])

# ---------------------------------------------------------------- where to walk, and what stops the pointer
Z = np.load(os.path.join(BK, 'nav.npz')); nav = Z['nav']; man['nav'] = {'n': nav.shape[0], 'layers': nav.shape[2], 'step': float(Z['step']), 'z': put(nav)}
VS = .2; B0, B1 = np.array([-9.0, -9.0, -4.0]), np.array([37.0, 25.0, 11.0]); dim = np.ceil((B1 - B0) / VS).astype(int); solid = np.zeros(dim, bool)
for n in ('web_A', 'web_B', 'web_C', 'Stone cores'):
    v, t = mesh(n); T = v[t]; ar = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / 2; m = np.maximum(1, (ar / .004).astype(int)); i = np.repeat(np.arange(len(T)), m)
    r = rng.uniform(0, 1, (len(i), 2)); fl = r.sum(1) > 1; r[fl] = 1 - r[fl]; p = T[i, 0] + r[:, :1] * (T[i, 1] - T[i, 0]) + r[:, 1:] * (T[i, 2] - T[i, 0]); c = np.floor((p - B0) / VS).astype(int); c = c[((c >= 0) & (c < dim)).all(1)]; solid[tuple(c.T)] = True
man['solid'] = {'lo': B0.tolist(), 'step': VS, 'dim': dim.tolist(), 'bits': put(np.packbits(solid.ravel(), bitorder='little'))}
open(os.path.join(BK, 'geometry.bin'), 'wb').write(O.blob); json.dump(man, open(os.path.join(BK, 'man.json'), 'w'), separators=(',', ':')); print('raw geometry', round(len(O.blob) / 1e6, 1), 'MB')
