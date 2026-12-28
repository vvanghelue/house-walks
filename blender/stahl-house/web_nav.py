"""Where the visitor can stand: a grid over the near zone with the height of every floor, stair and patch of ground that has headroom and no obstacle.
blender -b bake/web.blend -P web_nav.py -- bake"""
import bpy, sys, os, math, time
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'shared')]
from common import *
import site_model
from mathutils import Vector
from mathutils.bvhtree import BVHTree
out = os.path.abspath(sys.argv[sys.argv.index('--') + 1]); t0 = time.time()
CX, CY, RN = 6.7, 9.8, 44.0; STEP = .15; N = int(2 * RN / STEP); LAYERS = 4
HEAD, RISE = 5.7 * F, 1.05 * F; V, T, o = [], [], 0; kind = []


def add(v, t, k):
    global o
    V.append(np.asarray(v, float)); T.append(np.asarray(t) + o); o += len(v); kind.extend([k] * len(t))


for n, k in (('web_A', 0), ('web_B', 0), ('web_C', 0), ('web_S', 0), ('web_glass', 1), ('web_rock', 1), ('web_wood', 1), ('web_blade', 1)):
    ob = bpy.data.objects[n]; me = ob.data; me.calc_loop_triangles()
    v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', t)
    M = np.array(ob.matrix_basis); v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; t = t.reshape(-1, 3)
    if n == 'web_wood': t = t[(v[t] @ np.array([0, 0, 1]) - site_model.ground_h(v[t][:, :, 0] / F, v[t][:, :, 1] / F) * F).min(1) < 2.2]              # trunks only
    add(v, t, k)
n = 513; g = np.linspace(-RN, RN, n); X, Y = np.meshgrid(CX + g, CY + g, indexing='ij'); Z = site_model.ground_h(X / F, Y / F) * F
I = np.arange(n * n).reshape(n, n); q = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4)
add(np.stack([X, Y, Z], -1).reshape(-1, 3), np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]), 3)
bvh = BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(T).tolist(), all_triangles=True); print(f'tree {len(kind)} triangles {time.time()-t0:.0f}s', flush=True)
down, up = Vector((0, 0, -1)), Vector((0, 0, 1)); DIR = [Vector((math.cos(i * math.pi / 3), math.sin(i * math.pi / 3), 0)) for i in range(6)]
H = np.full((N, N, 8), np.nan); cast = bvh.ray_cast
ax = CX - RN + STEP * (np.arange(N) + .5); ay = CY - RN + STEP * (np.arange(N) + .5); xx, yy = np.meshgrid(ax, ay, indexing='ij')
for i in range(N):
    for j in range(N):
        x, y = ax[i], ay[j]
        if math.hypot(x - CX, y - CY) > RN - 5: continue
        z, top, c = 40.0, 1e9, 0
        while c < 8:
            hit, nrm, idx, _ = cast(Vector((x, y, z)), down)
            if hit is None: break
            k, z1 = kind[idx], hit.z; z = z1 - .02; room = top - z1; top = z1
            if (k == 0 and (z1 / F > 1.6 or z1 / F < -1)) or (k == 3 and z1 / F < -9): continue                        # tables, walls, the empty pool and the cliff are not paths
            if room < HEAD or k == 1 or nrm.z < (.72 if k > 1 else .9): continue
            free = True
            for h, r in ((.45, .20), (1.25, .24)):
                p = Vector((x, y, z1 + h))
                if any(cast(p, d, r)[0] is not None for d in DIR): free = False; break
            if free: H[i, j, c] = z1; c += 1
# a joint between two floors must not stop anyone: fill it when both sides are walkable and nothing stands in it
G = H.copy(); filled = 0
for i in range(1, N - 1):
    for j in range(1, N - 1):
        for (a, b), (c, d) in (((i - 1, j), (i + 1, j)), ((i, j - 1), (i, j + 1))):
            for p in H[a, b][np.isfinite(H[a, b])]:
                for q in H[c, d][np.isfinite(H[c, d])]:
                    z = max(p, q)
                    if abs(p - q) > RISE or np.nanmin(np.append(np.abs(G[i, j] - p), 9)) < RISE or np.nanmin(np.append(np.abs(G[i, j] - q), 9)) < RISE: continue
                    top = Vector((ax[i], ay[j], z + HEAD)); hit = cast(top, down, HEAD - .03)
                    if hit[0] is not None or any(cast(Vector((ax[i], ay[j], z + h)), e, .1)[0] is not None for h in (.45, 1.25) for e in DIR): continue
                    k = np.flatnonzero(np.isnan(G[i, j]))
                    if len(k): G[i, j, k[0]] = q if abs(p) < abs(q) else p; filled += 1
H = G; print('joints filled', filled)
print(f'cells {np.isfinite(H).sum()} {time.time()-t0:.0f}s', flush=True)
# connected areas
lab = np.zeros(H.shape, int); cur = 0; size = {}
for s in np.argwhere(np.isfinite(H)):
    s = tuple(s)
    if lab[s]: continue
    cur += 1; lab[s] = cur; st = [s]; m = 0
    while st:
        i, j, c = st.pop(); m += 1; z = H[i, j, c]
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            a, b = i + di, j + dj
            if 0 <= a < N and 0 <= b < N:
                for e in range(8):
                    if not lab[a, b, e] and abs(H[a, b, e] - z) < RISE: lab[a, b, e] = cur; st.append((a, b, e))
    size[cur] = m
big = {k: v for k, v in size.items() if v > 180}
for k, v in sorted(big.items(), key=lambda q: -q[1])[:24]:
    w = np.argwhere(lab == k); z = H[tuple(w.T)] / F; print(f'  area {k}: {v*STEP**2:.0f} m2, x {ax[w[:,0].min()]/F:.0f}..{ax[w[:,0].max()]/F:.0f}, y {ay[w[:,1].min()]/F:.0f}..{ay[w[:,1].max()]/F:.0f}, z {z.min():.1f}..{z.max():.1f} ft')
def at(x, y, z):
    i, j = int((x * F - CX + RN) / STEP), int((y * F - CY + RN) / STEP); r = [(float(round(H[i, j, c] / F, 1)), int(lab[i, j, c])) for c in range(8) if np.isfinite(H[i, j, c])]; return r
for nm, p in dict(living=(44.6, 23, 0), sofa=(49, 11.5, 0), glass=(53, 2.5, 0), kitchen=(49, 35.5, 0), kitchen2=(49, 43.4, 0), entry=(42, 47.5, 0), dining=(46, 23.5, 0), corridor=(47, 51.4, 0), terrace=(32, 24, 0), diving=(-9, 26.3, -.3), bridge=(5, 45.7, .1), bridge2=(32.4, 45.7, .1), master=(28, 57, 0), children=(10, 53, 0), wash=(4, 65, 0), dressing=(45, 63.4, 0), bath=(55.5, 60, 0), guest=(43, 54.4, 0), carport=(-10, 60, 0), street=(-12, 88, -.8), east=(62.6, 40, -.3), corner=(56, -5, -.3), south=(15, 14, -.3)).items(): print('  ', nm, at(*p))
keep = lab == dict((c, l) for c, l in at(44.6, 23, 0))[0.0]; O = np.full((N, N, LAYERS), -32768, np.int16)
for c in range(8):
    for i, j in np.argwhere(keep[:, :, c]):
        l = np.argmax(O[i, j] == -32768) if (O[i, j] == -32768).any() else LAYERS - 1; O[i, j, l] = round(H[i, j, c] * 1000)
np.savez(os.path.join(out, 'nav.npz'), nav=O, step=STEP, rise=RISE / F); print(f'{time.time()-t0:.0f}s')
