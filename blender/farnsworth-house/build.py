"""Build the whole scene. In Blender's text editor / console: import build; build.main()
or headless: blender -b --factory-startup -P build.py -- farnsworth-house.blend"""
import bpy, sys, os
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)


def main(path=None):
    for n in ('common', 'materials', 'house', 'site_model', 'looks'):
        sys.modules.pop(n, None)
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    for c in list(bpy.data.collections): bpy.data.collections.remove(c)
    bpy.data.orphans_purge(do_recursive=True)
    import materials, house, site_model, looks
    bpy.context.scene.name = 'Farnsworth House'
    M = materials.build()
    house.build(M)
    site_model.trees(M); site_model.ground(M); site_model.cover(M)
    site_model.light_viewport()
    site_model.cameras()
    looks.apply('1')
    if path:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(path), compress=True)
    print(len(bpy.data.objects), 'objects')


if __name__ == '__main__':
    main(sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else None)
