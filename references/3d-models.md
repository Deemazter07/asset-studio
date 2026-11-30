# 3D models

Read `materials.md` too: form and surface are judged together. For anything that moves, also read
`animation.md`.

Contents: [plan](#1-plan) · [build in stages](#2-build-in-stages) · [numbers](#3-numbers-that-look-right) ·
[techniques](#4-techniques) · [styles](#5-styles) · [recipes](#6-recipes-by-type) ·
[game-ready](#7-game-ready) · [generated models](#8-generated-models) · [mistakes](#9-common-mistakes) · [finished](#10-finished-when)

## 1. Plan

- **Real size.** Look up or estimate real dimensions in metres. Wrong scale looks wrong even when
  nobody can say why.
- **Construction.** Ask what each part is made from, how thick it is, what it's fixed to and with
  what. Planks need something to hold them. Doors need hinges. Blades run into handles. Heavy
  things need feet or wear where they stand. This is the biggest difference between a believable
  object and a pile of shapes.
- **Three sizes of shapes.** Big shapes give the silhouette (about 70% of what you notice),
  medium shapes the structure (20%), small ones the accents (10%). Avoid making everything the
  same size or spacing it evenly.
- **A focal point** (a lock, a face, a blade edge) gets the finest detail and strongest contrast.
  Leave calm areas around it.
- **History.** Who made it and how has it been used? Wear belongs where hands, feet, weather and
  impacts reach it.

## 2. Build in stages

Write one seeded script, `work/build.py`, that rebuilds everything, so each review is a small edit.

```python
import sys, math, random
sys.path.insert(0, r"<skill folder>/scripts"); import blender_kit as kit
random.seed(7); kit.reset(fps=30)
oak, iron = kit.material("Oak", "wood", size=0.9), kit.material("Iron", "iron", size=0.9)
for i in range(3):
    wobble = lambda a: random.uniform(-a, a)
    kit.part(kit.box(f"Plank{i}", (0.9, 0.035, 0.114), (wobble(.002), wobble(.002), 0.06 + i * 0.12),
                     (0, wobble(.004), 0)), oak, bevel=0.005)
kit.part(kit.lathe("Rivet", [(.011, 0), (.010, .004), (.006, .0075), (0, .009)], (0, -.02, .06),
                   (math.pi / 2, 0, 0), sides=8), iron)       # domes point along +Z, so turn them outward
kit.studio("work/stage1", beauty=False)                       # clay only: quick
kit.save("source/chest.blend")
```

Run it with `blender -b --factory-startup --python-exit-code 1 --python work/build.py`, so errors
aren't hidden.

1. **Block-out:** big shapes only. Render clay. Check the silhouette from every side and the size
   against the 1.8 m bar in `scale_clay.png`. Try a second version with different proportions,
   and keep the better one.
2. **Medium forms:** construction, overlaps and thickness. Parts should sit on, wrap around or
   slot into each other, not just touch.
3. **Small details:** fixings, trims and seams, mostly near the focal point. Check each detail
   faces the right way; check all four clay views, because details often end up inside the model.
4. **Materials:** follow `materials.md`, then render `beauty=("front",)` for quick checks and
   all three views for reviews.
5. **Export:** `blender_finish.py --in source/x.blend ...`. Review its `qa/` renders, which show
   the exported file. Bake one target while you iterate and the others at the end.

**For standard and hero models, read `examples/chest_build.py` before you start.** It's a complete,
tested example with big shapes, believable construction, moving parts, collision and animation.
Learn how it's built and how detailed it is, and don't reuse its design.

Every part goes through `kit.part()`. It applies the scale, shades edges cleanly and records the
grain direction and thickness that the materials use. Give every part its own clear name.

## 3. Numbers that look right

Real edges are never perfectly sharp: a bevel catches a thin highlight, which is what makes a hard
object look solid. Materials also add a tiny rounded edge (0.3% of `size`) to the normal map at no
triangle cost.

| Object size | Realistic bevel | Stylised bevel |
|---|---|---|
| hand-sized (5-30 cm) | 0.5-2 mm | 3-8 mm |
| furniture, crates (0.3-2 m) | 2-6 mm | 1-4 cm |
| vehicles, doors (2-5 m) | 5-15 mm | 3-8 cm |
| buildings | 1-3 cm on trims | 5-15 cm |

Use 1 segment for background, small or mobile parts, 2 by default, and 3 only for large edges
seen up close. Vary the width between materials: soft wood, crisp steel, thick cast metal.

| Round part on screen | Sides |
|---|---|
| tiny (rivets, bolts) | 6-8 |
| small (handles, pipes, coins) | 10-16 |
| medium (barrels, wheels) | 20-32 |
| large or the focal point | 32-64 |

- **Overlap parts by 1-3 mm** instead of leaving faces at the same depth, which flicker. Make
  gaps between planks or panels 2-6 mm and give them real depth.
- **Vary handmade things:** position ±1-3 mm, rotation ±0.2-0.5°, width ±3-8%. Machine-made
  things stay exact; show their age with wear instead.
- **Nothing is paper-thin:** sheet metal 1-3 mm, planks 2-4 cm, doors 4-5 cm, walls 15-30 cm. In
  stylised work, make them thicker.
- **Useful real sizes:** door 2.0-2.1 × 0.9 m, table 0.75 m high, seat 0.45 m, stair 0.18 m
  rise × 0.28 m tread, barrel 0.9 × 0.6 m, sword about 1 m, mug 10 cm, coin 2-3 cm.
- **Texture sharpness:** read `texture_px_per_m` in `stats.json` and compare it with
  `materials.md`.

## 4. Techniques

- **Shapes:** `kit.box`, `kit.cyl` (with `top=` for tapers and cones), `kit.lathe` for anything
  turned on an axis, and `kit.prism` for cut-out profiles. Use `bmesh` for custom forms.
- **Tapers and curves:** straight boxes look like code. Taper legs and handles, bow a long span
  slightly, curve a blade, and lean things a little.
- **Cut-outs:** add a Boolean modifier whose cutter has `hide_render = True`. The finishing
  script applies the cut and drops the cutter. Keep cutters simple, and avoid matching faces.
- **Symmetry and repeats:** Mirror and Array modifiers are applied on export. Break a perfect
  repeat with a few hand-placed differences. Parts created in a loop each get their own wood
  grain and tint; arrayed copies inside one object share theirs.
- **Cables, ropes and trims:** bevelled curves export as meshes.
- **Organic forms** (rocks, ground, cloth): an icosphere or grid, with a few strong noise
  displacements at two or three scales. Flatten some areas and sharpen a few edges, since even
  noise looks like a lump. Code handles this well, but not faces, hands or realistic creatures.
- **Remove what nobody sees:** backs against walls, buried ends, strap undersides. Every hidden
  face uses triangles and texture space. Keep anything an animation reveals.

## 5. Styles

| | Realistic | Stylised (hand-painted feel) | Faceted low-poly |
|---|---|---|---|
| Proportions | measured | key features 20-50% larger, thicker, tapered, fewer parts | simple and iconic |
| Edges | small, varied bevels | wide soft bevels | none; `part(..., flat=True)` |
| Small details | many, true to life | few, chunky, grouped | almost none; the silhouette does the work |
| Material | `style="realistic"` | `style="stylized"`: calm surfaces and a darker base | flat colours from a 6-12 colour palette |
| Variation | wear and dirt | size, tilt and colour | colour per face or part |

Stay in one style, including bevel size, level of detail and texture noise. Mixing styles is the
quickest way to make a set look like it came from different games.

## 6. Recipes by type

- **Crates, chests, furniture:** separate boards with depth, then a frame, then fixings at real
  stress points (corners, hinges, handles). Add feet or a worn base. Show what's inside if it opens.
- **Weapons:** build the silhouette from the side first and exaggerate it slightly. Blades need a
  real cross-section (edge bevel, ridge or groove) and a guard, grip and pommel that join
  properly. Put the grip's origin where the hand holds it.
- **Rocks:** 1 large, 2-3 medium and several small pieces, with clear top, side and bottom
  planes. Bury them slightly. Three good rocks, rotated and scaled, fill a scene.
- **Trees and plants:** a tapered, bent trunk, then branches that get thinner and spread out,
  then leaf clusters as clear masses with gaps between them. Use cut-out leaf cards for realism
  and solid clumps for stylised work. Vary each plant's height, lean and colour.
- **Modular buildings:** use a fixed grid (often 1, 2 or 4 m), with origins at a grid corner and
  identical edge profiles. Make straight, inner corner, outer corner, end, door and window
  pieces, and test them assembled before adding detail. Break up repeats with trims, props and
  wear. Finish each piece separately; `blender_finish.py` always moves a static asset's origin to
  its bottom centre, so set the grid corner pivot in the engine or a wrapper scene.
- **Vehicles and machines:** main body and stance first, then wheels or joints where they could
  actually work, then panel lines, vents, lights and handles. Attach moving parts to their pivots with `kit.attach`.
- **Characters:** code suits simple stylised characters (robots, blobs, toys, blocky figures).
  For anything else use a generator. Keep a clear head/torso/leg proportion, an A- or T-pose,
  limbs clear of the body, and more edge loops at bending joints.

## 7. Game-ready

- **Budgets:** use the table in `SKILL.md`. Reach them with sensible side counts, bevel segments
  and no hidden faces. Automatic reduction damages hard-surface shapes, so treat it as a fallback.
- **Parts:** the finishing script joins everything that moves together. For example, a chest
  becomes a body and a lid. `--keep-parts` turns that off.
- **Origin:** static assets end up at the bottom centre. Animated ones keep the origin and scale
  you built, so place them at the origin yourself. Pivots belong at hinges, axles and hand grips.
- **Collision:** `--collision` makes one convex hull per mesh, which fills in holes. For chests,
  tables, arches and anything hollow, add simple boxes named `COL_*` with `hide_render = True`.
  Each one becomes one collider. These are static shapes, so moving parts need an engine collider
  on the moving node.
- **Levels of detail:** use `--lods 0.5,0.25` for Unity only. Godot and Unreal make their own on
  import.
- **Baking** puts all procedural materials on one shared texture set. Each must be a single
  Principled BSDF. Glass and other see-through materials stay separate and use plain values.

## 8. Generated models

1. **Concept image:** one centred object, completely in frame, from the front or three-quarter
   view. Use even light on a plain light-grey background, without cast shadows or text. For
   characters, use an A- or T-pose with arms clear and hands empty, and make accessories separately.
2. **Get the concept approved,** because images cost much less than 3D. Use front, side and back
   views if the model accepts them, which fixes the unseen sides.
3. **Set the polygon target and remesh option** in the generator, close to the budget. That
   usually beats reducing a dense mesh afterwards.
4. Finish and review it like anything else. Check for holes, floating bits, melted fingers and
   faces, warped symmetry, shadows painted into the colour, and blurry backs.
5. **Mix methods:** use a generator for organic shapes and code for hard-surface parts that need
   to be exact, such as armour clasps, weapons, machines and bases.

## 9. Common mistakes

| Looks like | Cause | Fix |
|---|---|---|
| toy blocks | straight boxes, sharp edges, same-size parts | bevels, tapers, three sizes of shapes |
| floating details | parts only touch or face inward | overlap them and check all four clay views |
| busy and noisy | detail everywhere | remove half of it and keep calm areas near the focal point |
| plastic | one flat colour and roughness | material layers, see `materials.md` |
| blurry gradients on flat faces | smooth shading across hard edges | use `kit.part()`; check the exported render |
| copied and pasted | identical repeats | small seeded differences |
| wrong in the engine | scale, pivot or normal direction | check `size_m`; import one asset first |
| lumpy rocks | even noise | large planes first, a few hard edges |
| flat back or underside | only the front was designed | review the back view |
| huge triangle count | too many sides or segments on small parts | use the tables above |

## 10. Finished when

- It reads instantly at its in-game size, and each side looks intentional.
- Every part has a purpose, thickness and something holding it, with nothing floating or flickering.
- The exported beauty renders match the source, and close-ups hold up for the level you chose.
- `stats.json`: triangles are within budget, `size_m` is right, `hard_limit_ok` is true, materials
  are few, texture sharpness suits the camera, and every warning is understood.
- Collision, pivots and names suit the target, and the review targets are met.
- Anything not tested in the engine is listed as not tested.
