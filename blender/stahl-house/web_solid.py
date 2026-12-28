"""Every wall, floor, roof and piece of furniture as triangles, with nothing removed: web_export.py uses it to find the parts of a surface that lie inside another one.
blender -b stahl-house.blend -P web_solid.py -- bake"""
import bpy, sys, os
import numpy as np
V, T, o = [], [], 0
for n in ('Roof', 'Steel', 'Ceilings', 'Walls', 'Structure', 'Hardscape', 'Floors', 'Pool', 'Glazing', 'Furniture'):
    for ob in bpy.data.collections[n].objects:
        me = ob.data
        if ob.type != 'MESH' or me.materials[0].name in ('Plate glass', 'Pool water'): continue
        me.calc_loop_triangles(); v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', t)
        M = np.array(ob.matrix_world); v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; V.append(v); T.append(t.reshape(-1, 3) + o); o += len(v)
np.savez(os.path.join(sys.argv[sys.argv.index('--') + 1], 'solid.npz'), v=np.concatenate(V), t=np.concatenate(T)); print(o, 'vertices')
