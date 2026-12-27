# Edith Farnsworth House (Mies van der Rohe, 1951) in Blender

Modelled in feet from the HABS IL-1105 measured drawings (public domain, 2009): plan, elevations, sections, core.
Everything is procedural (no downloaded models or textures). Blender 5.2, Cycles.

- `farnsworth-house.blend`: the scene. Grass, litter and distant trees are hidden in the viewport only.
- `build.py`: rebuilds it: `blender -b --factory-startup -P build.py -- farnsworth-house.blend`
- `render.py`: `blender -b farnsworth-house.blend -P render.py -- --views 1,5 --width 2560 --samples 220 --out renders`
- `house.py` architecture and furniture, `site_model.py` ground, trees, cameras, `materials.py` shaders, `looks.py` light per view.

Not in git: `farnsworth-house.blend` (rebuilt by `build.py`), `renders/` (made by `render.py`) and the raw bakes. The exported light is in `farnsworth-house/data/`.

Not from the drawings: furniture layout, curtains, trees, terrain beyond the house, colours (matched by eye to photographs).

## Web version (`farnsworth-house/` and `shared/` at the root)

A real-time walk through the house: three.js on WebGPU (WebGL 2 fallback), light baked with Cycles for day and dusk.

Online: https://vvanghelue.github.io/house-walks/farnsworth-house/ (GitHub Pages serves the `main` branch, so a push updates the page).

```
blender -b farnsworth-house.blend -P web_prepare.py -- web.blend                 # join the house, light and texture UVs
blender -b web.blend -P web_bake.py -- --out bake --jobs cull                    # drop hidden faces, repack -> bake/web_final.blend
blender -b bake/web_final.blend -P web_bake.py -- --out bake --mode day  --jobs trees,litter,env,envin,ground,pano,A,B --samples 144
blender -b bake/web_final.blend -P web_bake.py -- --out bake --mode dusk --jobs trees,litter,env,envin,ground,pano,A,B --samples 144
blender -b bake/web_final.blend -P web_bake.py -- --out bake --jobs albedo,tex --samples 32
blender -b bake/web_final.blend -P web_export.py -- bake ../../farnsworth-house   # -> farnsworth-house/data
node web_pack_vr.mjs                                                             # -> data/*-vr.json, the lighter scene for headsets
```

- House: two light atlases per time of day (`A` structure and floors, `B` interior), colour textures rendered from the procedural materials.
- Trees within 40 m: every leaf is an instance that carries its own baked day and dusk colour. Farther away: a panorama.
- Reflections: a panorama of the garden, and one of the room re-projected on its walls.
- `web_export.py ... --light-only` re-encodes only the four light maps of the house (then run `web_pack_vr.mjs` again).

### Phones and tablets

They draw the headset scene (`geometry-vr.json`, WebGL 2, no post-processing) at 2.5 to 3 pixels per point. `Q` in `shared/viewer.js` lists the quality levels;
`govern` moves between them from the median frame time and gives the pixels back when a softer picture is not faster (30 Hz battery saver).

### Headset (WebXR, Meta Quest 3)

- `shared/vr.js` holds the VR mode, `shared/grade.js` the colour curve shared by the page and `web_pack_vr.mjs`. A headset browser gets the VR
  build by itself; `?vr` forces it on a computer. It runs on WebGL 2 with multiview, MSAA 4x and no post-processing.
- Controls: hold the trigger (or pinch), aim at the ground, release to go there; left stick walks, right stick turns by 30 degrees;
  A / X switches day and dusk; B / Y (or a pinch towards the sky) opens the menu.
- Target: 90 Hz. The full size is 2100 x 2200 per eye; when a view is too heavy the governor (`LEVELS` in `shared/vr.js`) first draws a slightly
  smaller picture, then softens the edge of the view and thins the leaves and grass. three.js r186 ignores the smaller viewport with
  multiview, so `vr.js` sets it on the render target itself.
- Layer quality is `text-optimized`: `graphics-optimized` sharpens the picture and turns straight edges into teeth.
- WebXR needs https or localhost. Test over USB (developer mode on) from the root of the repository; the headset does not have to be worn:

```bash
node tools/quest.mjs farnsworth-house --views=2,4
```
