"""Light of each view: summer morning sun from the east over the garden, or dusk with the house lit."""
import bpy, math
from common import *
import plants

LAMPS = [('Living', 19, 31, 54, 71, 12.2, 85), ('Dining', 3, 14, 60, 78, 12.2, 65), ('Foyer', 12.5, 20.8, 25, 46, 12.2, 42), ('Hall', 34, 57, 24, 27.5, 12.0, 40), ('Upper hall', 34, 58, 17, 22, 15.6, 42), ('Sitting', 60.5, 70, 24, 31, 5.2, 24), ('Study', 60.5, 70, 18, 30, 12.3, 36), ('Master', 73, 87, 18, 30, 12.2, 60),
         ('Dressing', 72, 80, 3, 13, 5.2, 18), ('Bath', 88.5, 93.5, 3, 14, 5.2, 18), ('Tub', 89, 93.5, 17, 23, 5.2, 10), ('Guest', 7, 20, 1, 11, 12.1, 46), ('Room 1', 36, 46, 2, 12, 12.4, 34), ('Room 2', 56, 66, 2, 12, 12.4, 34), ('Family', 77, 93, 2, 14, 12.2, 50), ('Nook', 89, 94, 17, 23, 12.2, 12), ('Stairs', 22, 26, 2, 20, 12.4, 20), ('Outdoor', 24, 31, 33, 48, 12.2, 26), ('Porch', 1.5, 8, 24, 31, 12.3, 14), ('Eave east', 35, 39, 54, 78, 12.4, 16), ('Eave north', 62, 92, 33, 35, 12.4, 12)]


def interior_lights(on):
    c = coll('Light and cameras')
    for n, x0, x1, y0, y1, z, e in LAMPS:
        n = 'Lamp ' + n; o = bpy.data.objects.get(n)
        if not o:
            l = bpy.data.lights.new(n, 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y, l.color = (x1 - x0) * F * .8, (y1 - y0) * F * .8, (1.0, .70, .42); l.spread = math.radians(150)
            o = bpy.data.objects.new(n, l); c.objects.link(o); o.location = ((x0 + x1) / 2 * F, (y0 + y1) / 2 * F, z * F); o.visible_camera = False; o.visible_glossy = False
        o.data.energy = e * 1.5; o.hide_render = not on
    for n, day, dusk in (('Light line', .6, 9.0), ('Lamp glass', .3, 8.0)):
        m = bpy.data.materials.get(n)
        if m: m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = dusk if on else day


def apply(view):
    vs = bpy.context.scene.view_settings; vs.view_transform, vs.look = 'AgX', 'AgX - Medium High Contrast'
    if view in ('5', '10'): plants.sun_sky(300, -2.0, 0.0, .55); interior_lights(True); vs.exposure = 2.3
    else: plants.sun_sky(82, 37, 4.6, .30); interior_lights(False); vs.exposure = {'3': 1.5, '4': 2.6, '7': 2.5, '11': 2.3}.get(view, .62)
