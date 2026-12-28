"""Light of each view: afternoon sun from the south-west, or dusk with the house lit and the city below."""
import bpy, math
from common import *
import plants
# name, x0, x1, y0, y1, z, watts, colour: warm (0) or white (1)
LAMPS = [('Living', 42, 58, 1, 13, 9.6, 46, 0), ('Dining', 45, 55, 22, 29, 9.6, 34, 0), ('Kitchen', 45.4, 56.4, 31, 49, 7.8, 90, 1), ('Entrance', 40.6, 44, 42, 52, 9.6, 14, 0), ('Children', 3, 17, 52, 64, 9.6, 46, 0), ('Children wash', 2, 18, 66, 69, 7.2, 12, 1), ('Master', 23, 37, 53, 64, 9.6, 46, 0),
         ('Dressing', 41, 50, 59, 66, 7.3, 22, 0), ('Bath', 51, 59, 58, 68, 7.3, 34, 1), ('Guest', 41, 46, 53.6, 55.8, 7.3, 10, 1), ('Passage', 55, 59, 51, 55, 9.6, 8, 0), ('Terrace', 12, 28, 43, 48, 9.6, 9, 0), ('Carport', -14, -4, 54, 66, 9.6, 10, 0)]
SMALL = [('Globe light 0', 44.4, 6.8, 7.2, 16), ('Globe light 1', 55.4, 4.4, 7.2, 16), ('Globe light 2', 50, 26.2, 7.0, 16), ('Globe light 3', 50, -3.6, 7.3, 14)]
WARM = (1.0, .74, .47)


def interior_lights(on):
    c = coll('Light and cameras')
    for n, x0, x1, y0, y1, z, e, w in LAMPS:
        n = 'Lamp ' + n; o = bpy.data.objects.get(n)
        if not o: l = bpy.data.lights.new(n, 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y, l.spread = (x1 - x0) * F * .85, (y1 - y0) * F * .85, math.radians(155); l.color = (1., .88, .70) if w else WARM; o = bpy.data.objects.new(n, l); c.objects.link(o); o.location = ((x0 + x1) / 2 * F, (y0 + y1) / 2 * F, z * F); o.visible_camera = o.visible_glossy = False
        o.data.energy = e; o.hide_render = not on
    for n, x, y, z, e in SMALL:
        o = bpy.data.objects.get(n)
        if not o: l = bpy.data.lights.new(n, 'POINT'); l.shadow_soft_size = .2; l.color = WARM; o = bpy.data.objects.new(n, l); c.objects.link(o); o.location = (x * F, y * F, (z - .95) * F); o.visible_camera = o.visible_glossy = False
        o.data.energy = e; o.hide_render = not on
    for n, x, y, z, rot in (('Pool lamp south', 10, 17.75, -3.2, 0), ('Pool lamp east', 34.9, 36, -.95, 90), ('Pool lamp west', .15, 33, -3.2, -90)):        # under water
        o = bpy.data.objects.get(n)
        if not o: l = bpy.data.lights.new(n, 'AREA'); l.shape = 'DISK'; l.size = .28; l.color = (.62, .93, 1.); l.spread = math.radians(170); o = bpy.data.objects.new(n, l); c.objects.link(o); o.location = (x * F, y * F, z * F); o.rotation_euler = (math.radians(90), 0, math.radians(rot)); o.visible_camera = o.visible_glossy = False
        o.data.energy = 62 if 'east' not in n else 20; o.hide_render = not on
    fire = bpy.data.objects.get('Fire light')
    if not fire: l = bpy.data.lights.new('Fire light', 'POINT'); l.color, l.shadow_soft_size = (1., .38, .10), .18; fire = bpy.data.objects.new('Fire light', l); c.objects.link(fire); fire.location = (51.6 * F, 18.3 * F, 1.9 * F); fire.visible_camera = False
    fire.data.energy = 26; fire.hide_render = not on
    for n, day, dusk in (('Luminous ceiling', .55, 3.6), ('Globe glass', .22, 3.2), ('Embers', .2, 14.), ('Slope windows', 0., .3)):
        m = bpy.data.materials.get(n)
        if m: m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = dusk if on else day


HAZE = dict(day=((.70, .76, .84), 0.80, 19000.), dusk=((.32, .30, .40), .034, 30000.))


def atmosphere(on):
    col, k, L = HAZE['dusk' if on else 'day']
    for m in bpy.data.materials:
        for n in (m.node_tree.nodes if m.node_tree else ()):
            if n.label == 'haze': n.inputs[0].default_value = (*col, 1); n.inputs[1].default_value = k
            if n.label == 'haze length': n.outputs[0].default_value = L
            if n.label == 'windows': n.outputs[0].default_value = .05 if on else 0.
            if n.label == 'streets': n.outputs[0].default_value = .017 if on else 0.
            if n.label == 'lights': n.inputs[1].default_value = 4. if on else 0.
    o = bpy.data.objects.get('City lights')
    if o: o.hide_render = not on


NIGHT = ('2', '5', '10', '14')


def apply(view):
    vs = bpy.context.scene.view_settings; vs.view_transform, vs.look = 'AgX', 'AgX - Medium High Contrast'; on = view in NIGHT; interior_lights(on); atmosphere(on)
    if on: plants.sun_sky(248, -4.0, 0.0, .9); vs.exposure = 2.2
    else: plants.sun_sky(236, 34, 5.4, .27); vs.exposure = {'3': 1.0, '4': 1.3, '8': 1.4, '11': 1.1}.get(view, .45)
