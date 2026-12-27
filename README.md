# House walks

Real-time 3D walks through famous modern houses, in the browser, on a phone and in VR.

**Open them: https://vvanghelue.github.io/house-walks/**

| | |
|---|---|
| [![Fallingwater above its waterfalls, rendered in Blender Cycles](fallingwater/preview.jpg)](https://vvanghelue.github.io/house-walks/fallingwater/) | [![The Farnsworth House from the south-west, rendered in Blender Cycles](farnsworth-house/preview.jpg)](https://vvanghelue.github.io/house-walks/farnsworth-house/) |
| **Fallingwater**, Frank Lloyd Wright, Mill Run, Pennsylvania, 1937 | **Farnsworth House**, Ludwig Mies van der Rohe, Plano, Illinois, 1951 |
| [![Veranda of the Suteki House at dusk, rendered in Blender Cycles](suteki-house/preview.jpg)](https://vvanghelue.github.io/house-walks/suteki-house/) | |
| **Suteki House**, Kengo Kuma, Happy Valley, Oregon, 2017 | |

## Controls

- **Computer:** drag to look, click the ground or use W A S D to walk, slide from day to dusk. It uses WebGPU, or WebGL 2 where WebGPU is missing.
- **Phone:** drag to look, tap the ground to walk.
- **VR headset (Meta Quest 3):** open the page in the headset browser and press "Enter VR". Hold the trigger (or pinch), aim at the ground and release to go there. Left stick walks, right stick turns by 30 degrees. A / X switches between day and dusk, B / Y opens the menu. If the ground feels too low or too high, choose "Match my real floor" in the menu and rest a controller on the floor. The picture size adapts to the load of each view.

## How it is made

- Each house is modelled by Python scripts in Blender (`blender/<house>/`).
- Daylight and dusk are computed in Blender Cycles and stored in textures, and in each leaf of the nearby trees.
- [three.js](https://threejs.org/) r186 draws the result. There is no build step: any static server can serve this folder.

Sources and limits:

- **Farnsworth House:** measured drawings of the Historic American Buildings Survey (HABS IL-1105, 2009, public domain). Furniture layout, curtains, trees, terrain and colours were set by eye from photographs.
- **Fallingwater:** main dimensions read from published plans and photographs. It is an interpretation, not a survey: many dimensions, the furniture, the rocks and the forest were set by eye.
- **Suteki House:** plan, levels and roof slopes read from the plans and sections [published by the architect](https://kkaa.co.jp/en/project/suteki-house/). Joinery, furniture, planting, stones and colours were set by eye from photographs. The compass orientation is an assumption: the top of the plan is taken as north. The garage and service rooms are closed.

## Folders

- `shared/`: the viewer, the headset mode, the colour curve and the walking grid used by every house.
- `<house>/`: the page, `house.js` (materials, scenery, viewpoints) and `data/` (geometry and baked light; the `-vr` files are the lighter scene for phones and headsets).
- `blender/<house>/`: modelling, baking and export scripts. The `.blend` files and raw bakes are not in the repository.
- `tools/`: local server, screenshots in Chrome, frame rate on a Quest 3 over USB.

```bash
node tools/serve.mjs 8123
```

Rebuild Fallingwater from `blender/fallingwater/` (Blender 5.2):

```bash
./build.sh                                        # model
blender -b fallingwater.blend -P web_prepare.py -- bake/web.blend   # scene for the bakes
blender -b bake/web.blend -P web_nav.py -- bake   # walking grid
./bake.sh                                         # light, one job at a time, can be resumed
blender -b bake/web.blend -P web_export.py -- bake ../../fallingwater/data
node web_pack.mjs                                 # needs meshoptimizer
```

The Suteki House is rebuilt with the same commands from `blender/suteki-house/`, with its own `.blend` and data folder. One more command goes before the export, to find the parts of the light maps hidden inside walls: `blender -b suteki-house.blend -P web_solid.py -- bake`.
