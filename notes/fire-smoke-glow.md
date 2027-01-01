# Fire, smoke and glow: how it works and how to reuse it

Written 2027-01-01 from the version in `wreckin-n-blastin/index.html`. The first half is built and tested there. The Unreal half is a plan: nothing in it has been tried in an Unreal project yet.

## What makes it look good

1. **The fire lights its surroundings.** Walls, ground, water and dummies near a fire turn orange. This does most of the work.
2. **The smoke is lit from below.** Dark smoke with an orange belly reads as a big fire. Plain grey smoke does not.
3. **Halos.** A soft round glow in the air around the flames.
4. **The daylight drops.** A big fire takes the sun down by up to 42% and the sky light by 34%, slowly. Glow does not show in full sun.
5. **Embers.** Small, blinking, drifting up through the smoke.
6. **Smoke that matches the fire.** More burning pieces means thicker, darker, longer-lived smoke. Burnt pieces smoulder for a while.

## The trick: one light grid instead of hundreds of lights

- The site is covered by a coarse 3D grid: 36 x 16 x 24 cells, each about 2.5 m.
- About 20 times a second, every burning piece adds light to its cell, with a little random flicker.
- The grid is blurred once along each axis, so the light spreads.
- It is squashed to 0..1 with `1 - exp(-light * k)`, so 200 fires get brighter without blowing out to white.
- It is eased toward the new value, so the light breathes instead of popping.
- Every surface looks up the grid 1.7 m out from itself, along the direction it faces. That makes the side facing the fire the bright side.
- Smoke looks it up too, a little below each puff, which gives the orange belly.
- Colour runs from deep orange (dim) to yellow-orange (bright).

Five fires and 200 fires cost about the same. The catch: light passes through walls, because the grid does not know what is solid.

In the code: `glowAdd`, `glowBlur`, `glowTick` (the grid and halos), `lit()` (makes a material read it), `GLOW` (the lookup), `plume()` (smoke).

## Doing it in the Unreal isometric warfare game

It should carry over well: the ideas are not tied to the browser, and Unreal already has better tools for several of them. Do it in this order and stop when it looks right.

1. **Group the fires, then use real lights.** Split the map into cells of 3 to 4 m, add up the fire in each, and keep a small pool of point lights (start with 16) on the brightest cells. Flicker them. Turn off their shadows at first. Do not give every flame its own light.
2. **Bright flames plus bloom.** Emissive flame material, with bloom doing the halos.
3. **Light the smoke.** Use a smoke material that receives light from those point lights, and tint the bottom of the plume orange.
4. **Embers** in Niagara.
5. **Dim the sun** a little when a lot is burning. A dusk or night battle would show the glow best.
6. **Flowing smoke, last.** Simulate it once, bake it to a flipbook, and play that back on the particles.

What Epic's documentation says (checked 2027-01-01):
- Lumen lets emissive materials light the scene at no extra cost, but small, very bright ones cause noise, and placed lights are much easier for it to solve. Hence real lights in step 1. [Lumen](https://dev.epicgames.com/documentation/unreal-engine/lumen-global-illumination-and-reflections-in-unreal-engine)
- MegaLights is built for having far more shadowed lights on screen. Worth testing if the project's version has it. [MegaLights](https://dev.epicgames.com/documentation/unreal-engine/megalights-in-unreal-engine)
- Niagara Fluids has 2D and 3D gas. 3D costs more memory and GPU time, 2D suits effects such as torches facing the camera, and results can be baked to flipbooks for speed. [Niagara Fluids](https://dev.epicgames.com/documentation/unreal-engine/niagara-fluids-reference-in-unreal-engine)

If point lights turn out too slow, the same light grid can be built in Unreal as a volume texture that the materials sample. That is more work, so only if needed.

**Need to know first:** the Unreal version, whether the project uses Lumen, how many fires burn at once in a big battle, and the frame rate and graphics card it must run on.

**First test:** one burning building in an empty level, steps 1 to 3 only, with the frame rate written down before and after.
