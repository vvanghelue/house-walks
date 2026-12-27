"""Step 3 of the web version: encode baked light, textures and geometry for the viewer.
blender -b web_final.blend -P web_export.py -- <bake dir> <web dir>"""
import bpy, sys, os, json, gzip, base64, subprocess, math
import numpy as np
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import F
BK, OUT = [os.path.abspath(p) for p in sys.argv[sys.argv.index('--') + 1:][:2]]
DATA = os.path.join(OUT, 'data'); os.makedirs(DATA, exist_ok=True)
rng = np.random.default_rng(1)
CX, CY, RN = 11.0, 1.0, 40.0
man = {'tex': {}, 'mesh': [], 'centre': [CX, CY], 'near': RN}
enc = lambda v, S: np.clip(np.clip(np.nan_to_num(v) / S, 0, 1) ** (1 / 2.2) * 255 + rng.uniform(0, 1, v.shape), 0, 255).astype(np.uint8)


def image(name, arr, S, q=88, wrap=None, width=None):
    a = arr.astype(np.float32)
    h, w = a.shape[:2]
    e = enc(a, S)
    im = bpy.data.images.new(name, w, h); im.colorspace_settings.name = 'Non-Color'
    p = np.ones((h, w, 4), np.float32); p[..., :3] = e / 255.0
    im.pixels.foreach_set(p.ravel()); f = os.path.join(BK, name + '.png'); im.filepath_raw = f; im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im)
    o = os.path.join(DATA, name + '.webp')
    subprocess.run(['/opt/homebrew/bin/cwebp', '-quiet', '-q', str(q), '-m', '5', '-sharp_yuv', *(['-resize', str(width), '0'] if width else []), f, '-o', o], check=True)
    os.remove(f)
    man['tex'][name] = {'scale': S, 'bytes': os.path.getsize(o)}
    print(f'{name}: {w}x{h} {os.path.getsize(o)/1e6:.2f} MB', flush=True)


load = lambda n: np.load(os.path.join(BK, n + '.npy'))
LIGHT_ONLY = '--light-only' in sys.argv                 # re-encode the four light maps of the house, keep the rest


def clean_edges(name, group, ring=4, floor=.62):
    """Where two parts touch, the last texels of a surface lie inside its neighbour and bake black: a dark hairline that flickers from afar.
    Bring the outer texels of each island back near the light found a little further inside, then refill the margin."""
    a = load(name).astype(np.float32); h, w = a.shape[:2]
    me = bpy.data.objects['web_' + group].data; me.calc_loop_triangles()
    tl = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('loops', tl)
    uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers['light'].data.foreach_get('uv', uv)
    T = uv.reshape(-1, 2)[tl].reshape(-1, 3, 2) * [w, h] - .5
    mask = np.zeros((h, w), bool)
    for t in T:
        x0, y0 = np.maximum(np.ceil(t.min(0) - .01), 0).astype(int); x1, y1 = np.minimum(np.floor(t.max(0) + .01), [w - 1, h - 1]).astype(int)
        if x1 < x0 or y1 < y0: continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); e = []
        for i in range(3):
            p, q = t[i], t[(i + 1) % 3]; e.append((q[0] - p[0]) * (Y - p[1]) - (q[1] - p[1]) * (X - p[0]))
        e = np.stack(e); mask[y0:y1 + 1, x0:x1 + 1] |= (e >= -.01).all(0) | (e <= .01).all(0)
    near = lambda m: [np.roll(m, d, ax) for ax in (0, 1) for d in (1, -1)]

    def grow(v, known, n):                         # spread known values outwards, n texels
        v, known = v * known[..., None], known.copy()
        for _ in range(n):
            c = sum(k.astype(np.float32) for k in near(known)); s_ = sum(near(v)); new = ~known & (c > 0)
            v[new] = s_[new] / c[new][:, None]; known |= new
        return v, known
    # texels covered by a part that stands on the surface (a window frame under the ceiling) are black too: take the light beside them
    lum = lambda c: c @ np.array([.2126, .7152, .0722], np.float32)

    def blur(v, n):
        for ax in (0, 1):
            c = np.cumsum(np.pad(v, [(n + 1, n) if i == ax else (0, 0) for i in (0, 1)]), ax, dtype=np.float64)
            v = (np.take(c, np.arange(2 * n + 1, c.shape[ax]), ax) - np.take(c, np.arange(0, c.shape[ax] - 2 * n - 1), ax)).astype(np.float32)
        return v
    L_ = lum(a) * mask; dark = mask & (L_ < .10 * blur(L_, 14) / np.maximum(blur(mask.astype(np.float32), 14), 1))
    for _ in range(2): dark = mask & np.logical_or.reduce([dark] + near(dark))
    v, k = grow(a, mask & ~dark, 9); fill = dark & k; a[fill] = v[fill]
    inner = mask.copy()
    for _ in range(ring): inner &= np.logical_and.reduce(near(inner))
    ref, ok = grow(a, inner, ring + 1)
    edge = mask & ~inner & ok; have, want = lum(a), lum(ref) * floor; low = edge & (have < want)
    a[low] = ref[low] * floor
    out, k = grow(a, mask, 10); a[k] = out[k]
    print(name, 'covered texels filled:', int(fill.sum()), ', edge texels lifted:', int(low.sum()), flush=True)
    return a


for m, SA, SP in (('day', 2.0, 4.0), ('dusk', 3.0, 2.5)):
    for g in 'AB': image(f'{g}_{m}', clean_edges(f'{g}_{m}', g), SA, 96)
    if LIGHT_ONLY: continue
    image(f'ground_{m}', load(f'ground_{m}'), 2.0 if m == 'day' else .5, 86)
    image(f'pano_{m}', load(f'pano_{m}'), SP, 86)
    image(f'env_{m}', load(f'env_{m}'), SP, 84); image(f'envin_{m}', load(f'envin_{m}'), SP, 84)
if LIGHT_ONLY:
    old = json.load(open(os.path.join(DATA, 'scene.json'))); old['tex'].update(man['tex']); json.dump(old, open(os.path.join(DATA, 'scene.json'), 'w'), separators=(',', ':'))
    sys.exit(0)
image('albedo', load('albedo'), .6, 80)
image('slab', load('tex_slab'), 1.0, 86, width=1536); image('prima', load('tex_prima'), 1.0, 84); image('teak', load('tex_teak'), .5, 84); image('walnut', load('tex_walnut'), .4, 84)
image('bark', load('tex_bark'), 2.5, 82)

# ---------------------------------------------------------------- geometry
blob = bytearray()


def put(a):
    while len(blob) % 4: blob.append(0)
    o = len(blob); blob.extend(a.tobytes()); return [o, int(a.size)]


yup = lambda v: np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1)
for g in ('A', 'B', 'metal', 'glass'):
    me = bpy.data.objects['web_' + g].data
    me.calc_loop_triangles()
    nt, nl = len(me.loop_triangles), len(me.loops)
    tl = np.empty(nt * 3, np.int32); me.loop_triangles.foreach_get('loops', tl)
    tm = np.empty(nt, np.int32); me.loop_triangles.foreach_get('material_index', tm)
    vi = np.empty(nl, np.int32); me.loops.foreach_get('vertex_index', vi)
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = yup(co.reshape(-1, 3))
    no = np.empty(nl * 3, np.float32); me.corner_normals.foreach_get('vector', no); no = yup(no.reshape(-1, 3))
    lu, tu = np.empty(nl * 2, np.float32), np.empty(nl * 2, np.float32)
    me.uv_layers['light'].data.foreach_get('uv', lu); me.uv_layers['tex'].data.foreach_get('uv', tu)
    lu, tu = lu.reshape(-1, 2), tu.reshape(-1, 2)
    for k, mat in enumerate(me.materials):
        l = tl.reshape(-1, 3)[tm == k].ravel()
        if not len(l): continue
        rec = np.concatenate([co[vi[l]], np.round(no[l] * 127), np.round(lu[l] * 65535), tu[l]], 1).astype(np.float32)
        u, inv = np.unique(np.round(rec, 5), axis=0, return_inverse=True)
        nn = np.zeros((len(u), 4), np.int8); nn[:, :3] = u[:, 3:6]
        man['mesh'].append({'group': g, 'mat': mat.name, 'pos': put(u[:, :3].astype(np.float32)), 'nor': put(nn), 'luv': put(np.clip(u[:, 6:8], 0, 65535).astype(np.uint16)),
                            'tuv': put(u[:, 8:10].astype(np.float32)), 'idx': put(inv.ravel().astype(np.uint32))})
print('house', len(blob) / 1e6, 'MB')

# ---------------------------------------------------------------- trees
D, U = np.load(os.path.join(BK, 'trees_day.npz')), np.load(os.path.join(BK, 'trees_dusk.npz'))
LO, HI = np.array([CX - 60, -6.0, -CY - 60]), np.array([CX + 60, 34.0, -CY + 60])
man['box'] = [LO.tolist(), HI.tolist()]
SC = {'leaf': [1.0, .30], 'wood': [2.0, .5]}
man['treeScale'] = SC
norm = lambda v: v / (np.linalg.norm(v, axis=1)[:, None] + 1e-12)
batches = {'maple': [], 'oval': [], 'litter': []}


def leaves(V, cd, cu, k, keep=1.0):
    """Recover root, axes and size of each leaf from its vertices (k = 13 maple, 5 oval)."""
    V = V.reshape(-1, k, 3); n = len(V)
    s = rng.permutation(n)[:int(n * keep)]
    V, cd, cu = V[s], cd.reshape(-1, k, 3)[s].mean(1), cu.reshape(-1, k, 3)[s].mean(1)
    a, b, t = (2, 10, 6) if k == 13 else (1, 3, 2)
    P = lambda i: yup(V[:, i])
    x = P(a) - P(b); size = np.linalg.norm(x, axis=1) / (1.0 if k == 13 else .54); x = norm(x)
    y = norm(P(t) - P(0)); z = norm(np.cross(x, y)); y = norm(y + .095 * z); z = np.cross(x, y)
    M = np.stack([x, y, z], 2)
    q = quat(M)
    return np.concatenate([P(0), (size * keep ** -.42)[:, None], q, cd, cu], 1)


def quat(M):
    m = lambda i, j: M[:, i, j]
    q = np.stack([1 + m(0, 0) - m(1, 1) - m(2, 2), 1 - m(0, 0) + m(1, 1) - m(2, 2), 1 - m(0, 0) - m(1, 1) + m(2, 2), 1 + m(0, 0) + m(1, 1) + m(2, 2)], 1)
    i = q.argmax(1); r = np.sqrt(np.maximum(q[np.arange(len(q)), i], 1e-9)) * .5; f = .25 / r
    c = np.empty((len(M), 4, 4))
    d1, d2, d3 = m(2, 1) - m(1, 2), m(0, 2) - m(2, 0), m(1, 0) - m(0, 1)
    s1, s2, s3 = m(0, 1) + m(1, 0), m(0, 2) + m(2, 0), m(1, 2) + m(2, 1)
    c[:, 0] = np.stack([r, s1 * f, s2 * f, d1 * f], 1); c[:, 1] = np.stack([s1 * f, r, s3 * f, d2 * f], 1)
    c[:, 2] = np.stack([s2 * f, s3 * f, r, d3 * f], 1); c[:, 3] = np.stack([d1 * f, d2 * f, d3 * f, r], 1)
    return norm(c[np.arange(len(M)), i])


loc = {o.name: (o.location.x, o.location.y) for o in bpy.data.collections['Trees'].objects}
house_d = lambda x, y: math.hypot(max(-7 - x, 0, x - 24), max(-8 - y, 0, y - 9))
o = 0
for nm, n in zip(D['leaves_names'], D['leaves_count']):
    k = 13 if ('maple' in nm or 'young' in nm) else 5
    d = house_d(*loc[str(nm)])
    keep = float(np.interp(d, [6, 14, 34], [1.0, .62, .30]))
    batches['maple' if k == 13 else 'oval'].append(leaves(D['leaves_v'][o:o + n], D['leaves_c'][o:o + n], U['leaves_c'][o:o + n], k, keep)); o += n
lit = [np.load(os.path.join(BK, f'litter_{m}.npz')) for m in ('day', 'dusk')]
batches['litter'].append(leaves(lit[0]['v'], lit[0]['c'], lit[1]['c'], 13))
# leaves on the lawn whose baked face is turned away from the sky: bring them up to the light of the lawn around them
lt = batches['litter'][0]
for m_, k_ in (('day', 8), ('dusk', 11)):
    g_ = load('ground_' + m_).astype(np.float32); n_ = len(g_)
    ix = np.clip((lt[:, 0] - CX + RN) / (2 * RN) * n_, 0, n_ - 1).astype(int); iy = np.clip((-lt[:, 2] - CY + RN) / (2 * RN) * n_, 0, n_ - 1).astype(int)
    E = g_[iy, ix].mean(1); lum_ = lt[:, k_:k_ + 3] @ [.2126, .7152, .0722]
    k = np.where(lt[:, 1] < .85, np.clip(.13 * E / np.maximum(lum_, 1e-5), 1, 8), 1); lt[:, k_:k_ + 3] *= k[:, None]
    print('litter lifted', m_, (k > 1).mean())
man['leaf'] = {}
for k, b in batches.items():
    b = np.concatenate(b); b = b[rng.permutation(len(b))]
    p = np.clip((b[:, :3] - LO) / (HI - LO), 0, 1)
    ps = np.round(np.concatenate([p, np.clip(b[:, 3:4] / .6, 0, 1)], 1) * 65535).astype(np.uint16)
    r = rng.uniform(0, 1, (len(b), 1))
    c = lambda v, S: np.concatenate([enc(v, S), np.round(r * 255).astype(np.uint8)], 1)
    man['leaf'][k] = {'n': len(b), 'pos': put(ps), 'quat': put(np.round(b[:, 4:8] * 127).astype(np.int8)), 'day': put(c(b[:, 8:11], SC['leaf'][0])), 'dusk': put(c(b[:, 11:14], SC['leaf'][1]))}
    print(k, len(b), 'leaves; day pct99', np.percentile(b[:, 8:11], 99), 'dusk', np.percentile(b[:, 11:14], 99))
V, N, T = D['wood_v'], D['wood_n'], D['wood_t'].reshape(-1, 3)
keep = np.ones(len(T), bool); o = to = 0
for nm, n in zip(D['wood_names'], D['wood_count']):
    me = bpy.data.objects[str(nm)].data; nt = len(me.polygons)
    if house_d(*loc[str(nm)]) > 15:                                   # far trees: no twigs (single tetrahedra at the end of the mesh)
        leaf = bpy.data.objects[str(nm).replace(' wood', ' leaves')].data
        ntw = len(leaf.vertices) // (13 if ('maple' in str(nm) or 'young' in str(nm)) else 5) // 7
        keep[to + nt - 3 * ntw:to + nt] = False
    o += n; to += nt
T = T[keep]; used, inv = np.unique(T, return_inverse=True)
p = np.round(np.clip((yup(V[used]) - LO) / (HI - LO), 0, 1) * 65535).astype(np.uint16); p = np.concatenate([p, np.zeros((len(p), 1), np.uint16)], 1)
n8 = np.zeros((len(used), 4), np.int8); n8[:, :3] = np.round(yup(N[used]) * 127)
c4 = lambda v, S: np.concatenate([enc(v, S), np.zeros((len(v), 1), np.uint8)], 1)
man['wood'] = {'pos': put(p), 'nor': put(n8), 'day': put(c4(D['wood_c'][used], SC['wood'][0])), 'dusk': put(c4(U['wood_c'][used], SC['wood'][1])), 'idx': put(inv.ravel().astype(np.uint32))}
print('wood', len(T), 'tris')
z = gzip.compress(bytes(blob), 7)
# base64 in a JSON string: the artifact host serves unknown binary types as downloads, which public visitors do not get
b64 = json.dumps(base64.b64encode(z).decode())
open(os.path.join(DATA, 'geometry.json'), 'w').write(b64)
man['bytes'] = len(b64)
json.dump(man, open(os.path.join(DATA, 'scene.json'), 'w'), separators=(',', ':'))
print(f'geometry {len(z)/1e6:.1f} MB (raw {len(blob)/1e6:.1f}); total {sum(os.path.getsize(os.path.join(DATA, f)) for f in os.listdir(DATA))/1e6:.1f} MB')
