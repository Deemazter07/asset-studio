# Materials and textures

Contents: [rules](#1-rules-that-keep-materials-believable) · [layers](#2-build-in-layers) ·
[kit](#3-the-material-kit) · [your own nodes](#4-your-own-nodes) · [colour](#5-colour-design) ·
[sharpness](#6-texture-sharpness) · [tileable textures](#7-tileable-textures) ·
[engines](#8-connecting-maps-in-each-engine) · [mistakes](#9-common-mistakes) · [finished](#10-finished-when)

## 1. Rules that keep materials believable

Game engines use **PBR** (physically based rendering) materials: base colour, roughness, metallic
and normal. The engine adds the light.

- **Base colour has no light in it:** no shadows, highlights or reflections. Baked light looks
  wrong as soon as the engine's light moves. Small contact dirt is fine because it's real colour.
- **Avoid extremes.** For non-metals keep sRGB values between about 40 and 240. Charcoal is about
  50 and fresh snow about 240. Pure black and white look fake under real lighting.
- **Metallic is 0 or 1** for each pixel. In-between values belong only where materials blend,
  such as dirt or rust edges. Paint, rust and dust on metal are non-metal.
- **Metal colours are bright,** because they tint reflections. Typical sRGB values: silver
  `#FCFAF5`, aluminium `#F5F6F6`, gold `#FFE29B`, copper `#FAD0C0`, iron `#C4C7C7`. Real-world
  grime darkens them, so adjust to the story.
- **Roughness does most of the work.** It separates wet from dry, polished from handled, and new
  from old. Variation in roughness matters more than extra colour detail.

| Surface | Roughness |
|---|---|
| polished metal, wet or glazed surfaces | 0.05-0.25 |
| varnish, plastic, worn steel | 0.25-0.5 |
| raw wood, leather, painted walls | 0.5-0.75 |
| stone, brick, cloth, rust, soil | 0.75-1.0 |

## 2. Build in layers

Each layer tells part of the story. Check each one at its real size before adding the next.

1. **Base:** the right colour, metallic and average roughness.
2. **Slow variation:** large, soft changes in brightness and roughness, so big areas are never
   one flat value.
3. **Structure:** grain, weave, brushing, cracks or pores, at their real scale.
4. **Differences between parts:** planks, bricks and tiles differ slightly in value and hue.
5. **Edge wear:** worn where things rub or hit. Wear collects at corners and on handles, and
   should be patchy and never a uniform outline. Worn paint shows what's underneath.
6. **Dirt and dust:** darker and rougher in crevices; dust on top; mud and damp near the ground.
7. **One special feature** at most: moss, rust streaks, decals, runes or glow. Tie it to a cause,
   such as rust below a bolt or soot above a torch.

Newer, cleaner or background assets need fewer layers.

## 3. The material kit

`kit.material(name, preset, size=, style=, **options)` builds layers 1-6. Set `size` to the asset's
overall size in metres: patterns, bumps, wear and dirt scale with it.

Presets: `wood`, `painted_wood`, `steel`, `iron` (hammered), `painted_metal` (worn to bare
metal), `gold`, `stone`, `plastic`, `rubber`, `leather`, `fabric`, `ceramic`.

| Option | What it changes |
|---|---|
| `color`, `color2` | main and secondary pattern colour, as `"#RRGGBB"` |
| `metallic`, `rough`, `rough_var` | metal (0 or 1), average roughness, and how much it varies |
| `pattern` | `wood`, `brushed`, `hammered`, `stone`, `leather`, `weave`, `noise` or `none` |
| `scale`, `contrast`, `bump` | larger `scale` = finer pattern; colour strength; height in metres (for a 1 m asset) |
| `edge_wear`, `edge_color`, `edge_rough`, `edge_metal`, `edge_width`, `edge_soft` | how much wear (0-1), what it exposes, how far it reaches, and its border: 0 = sharp chips (paint), 1 = gradual rubbing (wood, stone) |
| `dirt`, `dirt_color`, `dirt_width` | crevice dirt: amount, colour and reach |
| `tint_var`, `gradient` | difference between parts; darker toward each part's base |
| `emit` | glow strength, using the main colour |

```python
old_brass = kit.material("Brass", "gold", size=0.4, color="#D9B45F", color2="#8A6A2C", rough=0.42,
                         edge_wear=0.7, dirt=0.8, dirt_color="#2E3B2C")        # green-black in the recesses
new_crate = kit.material("CrateWood", "wood", size=1.2, edge_wear=0.15, dirt=0.2, tint_var=0.15)
sci_fi    = kit.material("Panel", "painted_metal", size=2.0, color="#D8DDE2", rough=0.32, edge_wear=0.35)
cartoon   = kit.material("ToyWood", "wood", size=1.0, style="stylized", color="#C98A4B")
```

Make at least two versions of any large material, such as a main wood and a darker structural
one. Presets are starting points: the same untouched preset everywhere looks generic, so adjust
them to the brief.

## 4. Your own nodes

The finishing script bakes any node setup, with these conditions:

- **One Principled BSDF** must feed the output. Use Mix nodes for colours, roughness, metallic
  and height, then connect the results. Mix Shader and Add Shader can't be baked, and the script
  stops with an error if it finds them.
- Use **Texture Coordinate → Object** (or Generated) for patterns. `blender_finish.py` stores
  these for each part before joining, along with Object Info → Random and object attributes.
  Other Object Info outputs, such as Location, change when parts are joined: avoid them, or use
  `--keep-parts`, which is slower to bake.
- Useful masks: **Ambient Occlusion** for dirt. With *Inside* and *Only Local* turned on, it finds
  outside edges for wear. Break up every mask with noise. The **Bevel** node gives rounded normals
  without more triangles.
- Moving parts are baked in the pose of the saved frame. If a lid is closed, dark contact shading
  can appear where it meets the box once it opens. Keep dirt subtle there, or save the file open.
- Transparent materials can't share the baked set. Use plain values or an image texture.

## 5. Colour design

- **Use about 60/30/10:** a main colour, a support colour and a small accent at the focal point.
- **Plan values first.** Convert the render to greyscale: neighbouring materials should differ
  clearly in brightness, roughness or both.
- **Put contrasting surfaces together:** rough next to smooth, and matt next to shiny. This does
  more for richness than extra texture.
- **Shift the hue as well as the brightness:** shadows often look cooler and highlights warmer,
  or the reverse. Adding only black or white looks dull. In PBR, keep this subtle and use it in
  wear, dirt and gradients.
- **Keep large areas less saturated** and save strong colour for accents and gameplay signals.
- Match the palette in `style.md`. Colours are sRGB hex. Blender needs linear values, and the kit
  converts them for you; in your own nodes, use `kit.rgb("#RRGGBB")`.

## 6. Texture sharpness

`stats.json` gives `texture_px_per_m`. Compare it with how close the camera gets:

| View | Pixels per metre |
|---|---|
| far or top-down, background | 128-256 |
| third person | 256-512 |
| close third person, important props | 512-1024 |
| first person, hand-held, inspected | 1024-2048+ |

Keep nearby assets within about 2×, because a mix of sharp and blurry surfaces stands out. To
raise it, first remove hidden faces. Then use `--max-tex 4096` where the target allows it. You can
also split a large asset into sections and export them separately, or use a tileable texture for
big surfaces. Roblox PBR maps are limited to 1024 px, so split large Roblox models.

## 7. Tileable textures

Use these for floors, walls and terrain. They must repeat in both directions without a visible
seam or an obvious repeated feature.

**In code,** build a height map first, then make every other map from it so they line up. Noise
made with an FFT tiles automatically:

```python
import numpy as np
from PIL import Image
n, rng = 1024, np.random.default_rng(4)
def tile_noise(power):                     # 1.0 = fine and grainy, 2.0 = broad and cloudy
    f = np.hypot(*np.meshgrid(np.fft.fftfreq(n) * n, np.fft.fftfreq(n) * n))
    f[f < 5] = np.inf                      # nothing bigger than 1/5 of the tile, or the repeat is obvious
    x = np.fft.ifft2(np.fft.fft2(rng.standard_normal((n, n))) / f ** power).real
    return (x - x.min()) / np.ptp(x)
height = 0.7 * tile_noise(1.8) + 0.3 * tile_noise(1.1)       # add joints, pebbles or cracks here, wrapping with % n
strength = 12.0                                              # height range in pixels
dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength / 2
dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength / 2
nrm = np.dstack([-dx, dy, np.ones_like(dx)]); nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
Image.fromarray(((nrm * 0.5 + 0.5) * 255).astype("uint8")).save("T_Ground_N.png")   # OpenGL (+Y)
```

Choose base colour and roughness from height and slope, so cracks are darker and rougher and high
spots are lighter or more polished. Add slow colour variation over large areas in the engine, with
a second texture at a different scale, because inside one tile it shows the repeat. For Unreal, flip
the normal map's green channel (`255 - green`).

**With an image generator:** "seamless tileable texture, top-down, flat even lighting, no shadows,
no highlights, no perspective". Use a material model for normal and roughness maps. Deriving them
from colour often turns stains into bumps.

**Check** with `tilecheck`, zoomed out as well as up close. Look for seams, and for any stain,
crack or bright spot that your eye picks out as repeating. Note the real size of one tile in the
manifest, such as "2 m".

## 8. Connecting maps in each engine

**GLB targets** (Godot, web, Blender) carry all the maps and need no setup. **FBX targets** get a
`textures/` folder. These steps haven't been tested in each editor, so check the first asset:

| Engine | Files | Setup |
|---|---|---|
| Unreal | `T_*_BC`, `T_*_N`, `T_*_ORM`, `T_*_E` | BC and E: sRGB on. N: compression Normalmap; green is already flipped for Unreal. ORM: sRGB **off**, compression Masks; R → Ambient Occlusion, G → Roughness, B → Metallic |
| Unity (URP Lit, Built-in Standard) | `*_BaseMap`, `*_Normal`, `*_MetallicSmoothness`, `*_Occlusion`, `*_Emission` | Normal: Texture Type = Normal map. MetallicSmoothness and Occlusion: sRGB **off**; Smoothness Source = Metallic Alpha. HDRP needs its own packed Mask Map |
| Roblox | `*_Color`, `*_Normal`, `*_Roughness`, `*_Metalness`, `*_Emission` | Put them in a `SurfaceAppearance` inside the MeshPart if the importer didn't. Use OpenGL normals, one material per mesh, and UVs from 0 to 1 |

Colour maps are sRGB. Data maps (normal, roughness, metallic, occlusion) are linear, and getting
that wrong is the most common reason an import looks too shiny or flat.

## 9. Common mistakes

| Looks like | Cause | Fix |
|---|---|---|
| plastic | roughness is one value | vary roughness and separate the materials |
| chalky or muddy | pure black, pure white or too much dirt | stay within the ranges above; use less dirt |
| a white outline on every edge | uniform edge wear | lower `edge_wear`; keep it patchy and place it with a purpose |
| noisy or busy | fine, strong patterns everywhere | lower `contrast`, `bump` or `scale`; keep calm areas |
| wrong size (giant wood grain) | wrong `size` or `scale` | set `size` to the asset in metres; compare with a real object |
| blurry | too few pixels per metre | section 6 |
| blank in the engine | nodes weren't baked | use the `.blend` as input and check the exported render |
| bumps look inside out | wrong normal direction | OpenGL everywhere except Unreal |
| too shiny or too flat after import | data map imported as sRGB | section 8 |
| dark metal | a dark base colour on metallic | use bright metal colours, and darken them with dirt and roughness |

## 10. Finished when

- Each material can be named from the render without reading its label.
- Close-up and real-size views both work, in colour and greyscale.
- Wear and dirt have causes, and there are calm areas.
- Values are in range, metallic is 0 or 1, and no light is painted into the colour.
- Sharpness suits the camera, and tiles show no seam or repeated feature.
- The exported render matches the source. Anything not checked in the engine is listed.
