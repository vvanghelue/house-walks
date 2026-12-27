"""Light setup of each view."""
import bpy, math
from common import *
import site_model


def interior_lights(on):
    """Uplights hidden on top of the core (as in the real house) and a reading lamp."""
    c = coll('Light and cameras')
    for n, x0, x1, y, e in (('Uplight W', 41, 45.6, 19, 170), ('Uplight E', 59.2, 63.8, 19, 170), ('Uplight S', 46.5, 58, 13.8, 130), ('Uplight N', 46.5, 58, 22.8, 130)):
        o = bpy.data.objects.get(n)
        if not o:
            l = bpy.data.lights.new(n, 'AREA'); l.shape = 'RECTANGLE'
            l.size, l.size_y, l.color = (x1 - x0) * F, .25 if y in (13.8, 22.8) else 1.4, (1.0, .66, .36)
            o = bpy.data.objects.new(n, l); c.objects.link(o)
            o.location = ((x0 + x1) / 2 * F, y * F, (site_model.FL + 8.62 if y == 19 else site_model.FL + 8.05) * F)
            o.rotation_euler = (math.pi, 0, 0)
            o.visible_camera = False
        o.data.energy = e
        o.hide_render = not on


def apply(view):
    vs = bpy.context.scene.view_settings
    vs.view_transform, vs.look = 'AgX', 'AgX - Medium High Contrast'
    if view == '5':
        site_model.sun_sky(255, 1.0, 0.0, .30); interior_lights(True); vs.exposure = 1.75
    elif view == '4':
        site_model.sun_sky(152, 33); interior_lights(False); vs.exposure = 1.25
    else:
        site_model.sun_sky(152, 33); interior_lights(False); vs.exposure = 0.35
