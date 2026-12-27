"""blender -b suteki-house.blend -P render.py -- --views 1,2 --width 1920 --samples 200 --out renders [--scale 1.0]"""
import bpy, sys, os, time, argparse
sys.dont_write_bytecode = True
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(H, '..', 'shared')]
a = argparse.ArgumentParser()
a.add_argument('--views', default='1,2,3,4,5,6,7'); a.add_argument('--width', type=int, default=1920); a.add_argument('--samples', type=int, default=200)
a.add_argument('--out', default='renders'); a.add_argument('--ext', default='png')
a = a.parse_args(sys.argv[sys.argv.index('--') + 1:])
import looks
s = bpy.context.scene
for o in bpy.data.objects: o.hide_viewport = False
p = bpy.context.preferences.addons['cycles'].preferences
p.compute_device_type = 'METAL'; p.get_devices()
for d in p.devices: d.use = d.type == 'METAL'
s.render.engine = 'CYCLES'; s.cycles.device = 'GPU'
s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = a.width, round(a.width * 9 / 16), 100
s.cycles.samples, s.cycles.use_adaptive_sampling, s.cycles.adaptive_threshold = a.samples, True, .015
s.cycles.use_denoising, s.cycles.denoiser = True, 'OPENIMAGEDENOISE'
s.cycles.max_bounces, s.cycles.transparent_max_bounces, s.cycles.sample_clamp_indirect = 10, 24, 8
s.cycles.caustics_reflective = s.cycles.caustics_refractive = False
s.render.use_persistent_data = True
s.render.image_settings.file_format = 'PNG' if a.ext == 'png' else 'JPEG'
for v in a.views.split(','):
    cam = next(o for o in bpy.data.objects if o.type == 'CAMERA' and o.name.split(' ')[0] == v)
    s.camera = cam
    looks.apply(v)
    s.render.filepath = os.path.join(os.path.abspath(a.out), cam.name.lower().replace(' ', '-') + '.' + a.ext)
    t = time.time(); bpy.ops.render.render(write_still=True)
    print(f'RENDERED {cam.name} {time.time()-t:.0f}s', flush=True)
