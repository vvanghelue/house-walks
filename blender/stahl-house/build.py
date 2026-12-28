"""Build the scene in independent parts, then join them (see build.sh).
blender -b --factory-startup -P build.py -- house|site|forest|city part.blend
blender -b --factory-startup -P build.py -- join stahl-house.blend part1.blend part2.blend ..."""
import bpy, sys, os, time
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'shared')]


def main(what, path, *parts):
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    for c in list(bpy.data.collections): bpy.data.collections.remove(c)
    bpy.data.orphans_purge(do_recursive=True)
    import mats, house, site_model, looks
    t = time.time()
    if what != 'join':
        M = mats.build()
        if what == 'house': house.build(M)
        if what == 'site': site_model.ground(M); site_model.blades(M); site_model.slope_houses(M)
        if what == 'forest': site_model.trees(M); site_model.cover(M); site_model.light_viewport()
        if what == 'city': site_model.city(M)
    else:
        for p in parts:
            with bpy.data.libraries.load(os.path.abspath(p), link=False) as (src, dst):
                dst.collections = [n for n in src.collections if n not in ('Collection',)]
            top = [c for c in dst.collections if c.name.split('.')[0] == 'Site' or not any(c.name in q.children for q in dst.collections)]
            for c in top:
                name = c.name.split('.')[0]
                old = bpy.context.scene.collection.children.get(name)
                if old and old != c:
                    for q in list(c.children): old.children.link(q)
                    bpy.data.collections.remove(c)
                elif not old: bpy.context.scene.collection.children.link(c)
        for m in list(bpy.data.materials):                          # one copy of each material
            b = m.name.rsplit('.', 1)
            if len(b) == 2 and b[1].isdigit() and b[0] in bpy.data.materials: m.user_remap(bpy.data.materials[b[0]])
        bpy.data.orphans_purge(do_recursive=True)
        bpy.context.scene.name = 'Stahl House'
        site_model.cameras(); looks.apply('1')
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(path), compress=what == 'join')
    print(f'PART {what}: {len(bpy.data.objects)} objects, {time.time()-t:.0f}s', flush=True)


if __name__ == '__main__': main(*sys.argv[sys.argv.index('--') + 1:])
