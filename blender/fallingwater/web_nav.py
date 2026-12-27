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
CX, CY, RN = -4.0, 0.0, 44.0; STEP = .15; N = int(2 * RN / STEP); LAYERS = 4
HEAD, RISE = 5.7 * F, .95 * F; V, T, o = [], [], 0; kind = []


def add(v, t, k):
    global o
    V.append(np.asarray(v, float)); T.append(np.asarray(t) + o); o += len(v); kind.extend([k] * len(t))


for n, k in (('web_A', 0), ('web_B', 0), ('web_C', 0), ('web_glass', 1), ('Stone cores', 0), ('web_rock', 2), ('web_wood', 1)):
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
sb, nb = np.interp(xx / F, site_model.SBX, site_model.SBY), np.interp(xx / F, site_model.NBX, site_model.NBY); _, arc, _ = site_model.polydist(site_model.MID, xx / F, yy / F)
for i in range(N):
    for j in range(N):
        x, y = ax[i], ay[j]
        if math.hypot(x - CX, y - CY) > RN - 5: continue
        z, top, c = 40.0, 1e9, 0
        while c < 8:
            hit, nrm, idx, _ = cast(Vector((x, y, z)), down)
            if hit is None: break
            k, z1 = kind[idx], hit.z; z = z1 - .02; room = top - z1; top = z1
            if room < HEAD or k == 1 or nrm.z < (.72 if k > 1 else .9): continue
            if k > 1:                                                                     # not in the stream
                w = -28.7 if z1 < -13 * F and arc[i, j] < 57 else -38.4 if z1 < -13 * F else -10.35 if -9.5 > y / F or sb[i, j] - 1 < y / F < nb[i, j] + 1 else -99
                if z1 < (w - .25) * F: continue
            free = True
            for h, r in ((.45, .20), (1.25, .24)):
                p = Vector((x, y, z1 + h))
                if any(cast(p, d, r)[0] is not None for d in DIR): free = False; break
            if free: H[i, j, c] = z1; c += 1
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
for nm, p in dict(living=(33, 22, 0), hearth=(20, 25, 0), living_terrace_w=(6, 8, 0), living_terrace_e=(57, 20, 0), entry=(44, 39.5, -1.4), kitchen=(9, 46, 0), stream_landing=(53, 11, -9.6), master=(24, 35, 9.2), master_terrace=(31, 2, 9.2), guest=(45, 30, 9.2),
                  hall2=(35, 43.7, 9.2), dressing=(6, 45, 9.2), study=(9, 44, 17.3), stair3=(29, 48.2, 13.6), gallery=(30, 42, 17.3), terrace3=(28, 36, 17.3), west_terrace=(-15, 50, 11.8), bridge2=(37, 60, 9.2), drive=(88, 47, -1), road_bridge=(106, 5, -1), falls_view=(-90, -58, -22), stream_view=(-31, -26, -28)).items(): print('  ', nm, at(*p))
print('overlook', [(float(round(ax[i]/F)), float(round(ay[j]/F)), float(round(H[i,j,c]/F,1)), int(lab[i,j,c])) for i,j,c in np.argwhere(np.isfinite(H) & np.isin(lab, list(big))) if i%9==0 and j%9==0 and ax[i]/F < -20 and ay[j]/F < 0])
keep = np.isin(lab, list(big)); O = np.full((N, N, LAYERS), -32768, np.int16)
for c in range(8):
    for i, j in np.argwhere(keep[:, :, c]):
        l = np.argmax(O[i, j] == -32768) if (O[i, j] == -32768).any() else LAYERS - 1; O[i, j, l] = round(H[i, j, c] * 1000)
np.savez(os.path.join(out, 'nav.npz'), nav=O, step=STEP); print(f'{time.time()-t0:.0f}s')
