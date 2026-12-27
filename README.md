# Farnsworth House walk

A real-time 3D walk through the Edith Farnsworth House (Ludwig Mies van der Rohe, Plano, Illinois, 1951), in the browser and in VR.

**Open it: https://vvanghelue.github.io/farnsworth-house/**

![The house from the south-west, rendered in Blender Cycles](preview.jpg)

## In a VR headset (Meta Quest 3)

Open the link in the headset browser and press "Enter VR".

- Hold the trigger (or pinch), aim at the ground, release to go there.
- Left stick walks, right stick turns by 30 degrees.
- A / X switches between day and dusk. B / Y (or a pinch towards the sky) opens the menu.

The target is 90 Hz. The picture size adapts to the load of each view, up to 2100 x 2200 per eye with MSAA 4x.

## On a phone

Drag to look, tap the ground to walk. Phones draw the lighter headset scene at the full definition of their screen.

## On a computer

Drag to look, click the ground or use W A S D to walk, slide from day to dusk. It uses WebGPU, or WebGL 2 where WebGPU is missing.

## How it is made

- Modelled in Blender from the measured drawings of the Historic American Buildings Survey (HABS IL-1105, 2009, public domain).
  Furniture layout, curtains, trees, terrain and colours were set by eye from photographs.
- Daylight and dusk are computed in Blender Cycles and stored in textures, and in each leaf of the nearby trees.
- Drawn with [three.js](https://threejs.org/) r186. No build step: any static server can serve this folder.

```bash
python3 -m http.server 8123 --bind 127.0.0.1
```

`app.js` is the scene, `vr.js` the headset mode, `grade.js` the colour curve. `data/*-vr.json` is the lighter scene for headsets.
