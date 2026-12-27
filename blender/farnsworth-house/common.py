"""Shared helpers. All architectural dimensions are given in feet (as in the HABS drawings) and converted to metres."""
import bpy, math
import numpy as np

F = 0.3048  # feet -> metres


def coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(c)
    return c


def link(name, me, mat, c, loc=(0, 0, 0)):
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    if mat and not me.materials:
        me.materials.append(mat)
    c.objects.link(ob)
    return ob


def bevel(ob, w=0.003, seg=2):
    m = ob.modifiers.new('Bevel', 'BEVEL')
    m.width, m.segments, m.limit_method, m.angle_limit = w, seg, 'ANGLE', math.radians(40)
    m.harden_normals = True
    return ob


def smooth(me, on=True):
    me.polygons.foreach_set('use_smooth', [on] * len(me.polygons))


BOX_F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def box(name, x0, x1, y0, y1, z0, z1, mat, c, bev=0.003):
    """Axis-aligned box, feet, origin at its centre."""
    ctr = ((x0 + x1) / 2 * F, (y0 + y1) / 2 * F, (z0 + z1) / 2 * F)
    a, b, h = abs(x1 - x0) / 2 * F, abs(y1 - y0) / 2 * F, abs(z1 - z0) / 2 * F
    v = [(-a, -b, -h), (a, -b, -h), (a, b, -h), (-a, b, -h), (-a, -b, h), (a, -b, h), (a, b, h), (-a, b, h)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], BOX_F)
    ob = link(name, me, mat, c, ctr)
    if bev:
        bevel(ob, bev)
    return ob


def boxes(name, items, mat, c, bev=0.0):
    """Many boxes merged in one mesh (each box is a mesh island). items: (x0,x1,y0,y1,z0,z1) in feet."""
    v, f = [], []
    for x0, x1, y0, y1, z0, z1 in items:
        o = len(v)
        v += [(x * F, y * F, z * F) for x, y, z in
              [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]]
        f += [tuple(i + o for i in q) for q in BOX_F]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    ob = link(name, me, mat, c)
    if bev:
        bevel(ob, bev)
    return ob


def ring(name, x0, x1, y0, y1, z0, z1, t, mat, c, bev=0.004):
    """Rectangular frame (fascia channel): outer rectangle, wall thickness t, feet."""
    o = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    i = [(x0 + t, y0 + t), (x1 - t, y0 + t), (x1 - t, y1 - t), (x0 + t, y1 - t)]
    v = [(x * F, y * F, z * F) for z in (z0, z1) for r in (o, i) for x, y in r]
    f = []
    for k in range(4):
        n = (k + 1) % 4
        f += [(k, n, 8 + n, 8 + k), (4 + n, 4 + k, 12 + k, 12 + n), (8 + k, 8 + n, 12 + n, 12 + k), (n, k, 4 + k, 4 + n)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    return bevel(link(name, me, mat, c), bev)


def prism(name, poly, axis, a0, a1, mat, c, bev=0.002):
    """Extrude a polygon (feet) along 'x' (poly = (y,z)) or 'z' (poly = (x,y))."""
    n = len(poly)
    P = (lambda p, a: (a * F, p[0] * F, p[1] * F)) if axis == 'x' else (lambda p, a: (p[0] * F, p[1] * F, a * F))
    v = [P(p, a0) for p in poly] + [P(p, a1) for p in poly]
    f = [tuple(reversed(range(n))), tuple(range(n, 2 * n))] + [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    ob = link(name, me, mat, c)
    return bevel(ob, bev) if bev else ob


def cyl(name, x, y, z0, z1, r, mat, c, n=32, bev=0.0):
    """Vertical cylinder, feet."""
    ob = prism(name, [(x + r * math.cos(2 * math.pi * k / n), y + r * math.sin(2 * math.pi * k / n)) for k in range(n)], 'z', z0, z1, mat, c, bev)
    for p in ob.data.polygons:
        p.use_smooth = len(p.vertices) == 4
    return ob


def quad(name, pts, mat, c):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(q * F for q in p) for p in pts], [], [(0, 1, 2, 3)])
    return link(name, me, mat, c)


def tube(name, pts, r, mat, c, flat=None, res=10, bez=True):
    """Curve through points (metres). r = radius, or flat=(half width, half thickness) for a flat steel bar."""
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions, cu.resolution_u, cu.use_fill_caps = '3D', res, True
    sp = cu.splines.new('BEZIER' if bez else 'POLY')
    P = sp.bezier_points if bez else sp.points
    P.add(len(pts) - 1)
    for p, q in zip(P, pts):
        if bez:
            p.co, p.handle_left_type, p.handle_right_type = q, 'AUTO', 'AUTO'
        else:
            p.co = (*q, 1)
    if flat:
        cu.extrude, cu.bevel_depth, cu.offset = flat[0], flat[1], 0
        cu.bevel_resolution = 1
        cu.twist_mode = 'Z_UP'
    else:
        cu.bevel_depth, cu.bevel_resolution = r, 5
    ob = bpy.data.objects.new(name, cu)
    cu.materials.append(mat)
    c.objects.link(ob)
    return ob


def mesh_np(name, verts, tris, rnd=None):
    """Triangle mesh from numpy arrays, optional per-face float attribute 'rnd'."""
    me = bpy.data.meshes.new(name)
    nv, nt = len(verts), len(tris)
    me.vertices.add(nv); me.loops.add(nt * 3); me.polygons.add(nt)
    me.vertices.foreach_set('co', np.asarray(verts, np.float32).ravel())
    me.loops.foreach_set('vertex_index', np.asarray(tris, np.int32).ravel())
    me.polygons.foreach_set('loop_start', np.arange(0, nt * 3, 3, dtype=np.int32))
    if rnd is not None:
        me.attributes.new('rnd', 'FLOAT', 'FACE').data.foreach_set('value', np.asarray(rnd, np.float32))
    me.update(calc_edges=True)
    return me
