"""Light of each view: late morning sun from the south-west of the plan, or dusk with the house lit."""
import bpy, math
from common import *
import site_model

LAMPS = [('Living S', 14.8, 38, 1.2, 14, 7.35, 60), ('Living E', 38, 49.5, 17.5, 34, 7.35, 55), ('Dining', 24, 36, 36, 44.5, 7.35, 40), ('Entry', 45, 50, 38.5, 41, 7.35, 10), ('Kitchen', 4, 14, 39, 53, 7.35, 26),
         ('Master', 17.5, 31, 25, 41, 15.35, 50), ('Guest', 40, 50.5, 24, 37, 15.35, 36), ('Hall', 28, 40, 42.4, 45, 15.35, 9), ('Landing', 47.5, 51, 39, 50, 15.35, 10), ('Dressing', 4, 14, 39, 53, 15.35, 34),
         ('Study', 4, 14, 39, 53, 24.1, 34), ('Gallery', 18, 43, 41.2, 44.4, 24.1, 26), ('Bridge', 34.5, 40, 52, 70, 15.35, 12), ('Trellis', 41, 50, 0, 7, 7.55, 6)]


def interior_lights(on):
    c = coll('Light and cameras')
    for n, x0, x1, y0, y1, z, e in LAMPS:
        n = 'Lamp ' + n
        o = bpy.data.objects.get(n)
        if not o:
            l = bpy.data.lights.new(n, 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y, l.color = (x1 - x0) * F * .8, (y1 - y0) * F * .8, (1.0, .66, .36); l.spread = math.radians(150)
            o = bpy.data.objects.new(n, l); c.objects.link(o); o.location = ((x0 + x1) / 2 * F, (y0 + y1) / 2 * F, z * F); o.visible_camera = False; o.visible_glossy = False
        o.data.energy = e * 1.5; o.hide_render = not on
    m = bpy.data.materials.get('Coffer panel')
    if m: m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 4.0 if on else .5


def apply(view):
    vs = bpy.context.scene.view_settings
    vs.view_transform, vs.look = 'AgX', 'AgX - Medium High Contrast'
    if view == '5':
        site_model.sun_sky(255, 1.0, 0.0, .30); interior_lights(True); vs.exposure = 2.6
    else:
        site_model.sun_sky(212, 47, 5.0, .20); interior_lights(False); vs.exposure = 2.35 if view in '47' else 1.3
