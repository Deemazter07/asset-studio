# Pixel art

In real pixel art, every pixel has been placed on purpose at its final size. Shrinking a
normal picture gives blurry edges, too many colours and random pixels. **Always work at native
size, and enlarge only by whole numbers with nearest-neighbour.**

## 1. Plan

- **Size:** choose it from what must be readable, and keep the same pixel size across the game.
  Never mix scales or rotate sprites freely.

| Canvas | Good for |
|---|---|
| 8-16 px | tiny items, tiles, simple characters with a strong silhouette |
| 24-32 px | typical game characters and items |
| 48-64 px | detailed characters, large items, bosses |
| 96 px or more | portraits, key art, large bosses |

- **Display scale:** check that the canvas scales to the target screen by a whole number, such as
  320×180 ×6 = 1920×1080.
- **Palette:** choose it before drawing. Use 3-5 colours per material and about 8-16 for a small
  sprite or 16-48 for a game. Share colours between materials.
- **Colour ramps:** each step should change brightness, hue **and** saturation. Highlights usually
  shift toward the light's colour (often warm) and shadows toward the opposite (often blue or
  purple). Make clear jumps in brightness and keep the strongest saturation in the middle tones.
  Example skin ramp, dark to light: `#5B2A3C #9A4A48 #D3825F #F2B888 #FFE3B8`.
- **Outline:** use none, a full dark one, or a *selective outline* (dark versions of the nearby
  colours, lighter on the lit side). Don't change styles within a set.
- **Light:** one direction for everything, usually from the top-left.

## 2. Build in stages

1. **Silhouette** in a single colour at native size. It must read at 1×. Exaggerate the head,
   hands, weapon or other features that identify it, because small details disappear.
2. **Flat colours,** with clear value differences between neighbouring parts.
3. **Light and shade:** think in simple 3D shapes. Use one main shadow shape, one light shape
   and only a few highlights. Put the most contrast at the focal point.
4. **Clean up** every pixel, then compare it with the rest of the set at 1× and 4×.
5. **Animate** only after the still frame is approved.

Draw with a palette and rows of characters, so every pixel is intentional and changes are easy to
review:

```python
from PIL import Image
PAL = {".": (0, 0, 0, 0), "k": "#2B1B2E", "r": "#8E2B3A", "R": "#D1495B", "o": "#F79D65", "w": "#FFF1D0"}
ROWS = ["...kkkk.kkkk...",
        "..kRRRRkRRRRk..",
        ".kRowRRRRRRRrk.",
        ".kRooRRRRRRRrk.",
        ".kRRRRRRRRRRrk.",
        "..kRRRRRRRRrk..",
        "...kRRRRRRrk...",
        "....kRRRRrk....",
        ".....kRRrk.....",
        "......krk......",
        ".......k......."]
assert len({len(r) for r in ROWS}) == 1, "rows differ in length"
im = Image.new("RGBA", (len(ROWS[0]), len(ROWS)))
im.putdata([c if isinstance(c, tuple) else tuple(bytes.fromhex(c[1:])) + (255,) for r in ROWS for c in map(PAL.get, r)])
im.save("heart.png"); im.resize((im.width * 8, im.height * 8), Image.NEAREST).save("heart_8x.png")
```

For larger sprites, draw filled shapes **without anti-aliasing** at native size and then clean up
individual pixels. Or keep separate layers (body, head, arm, weapon) as their own grids, so
animation frames share them.

## 3. Craft

- **Clusters:** build forms from groups of same-coloured pixels with clear shapes. Single stray
  pixels look like noise, except for sparkles, eyes, deliberate texture or highlights.
- **Clean lines:** run lengths along a curve should change smoothly, such as 1-1-2-3-5-3-2-1-1.
  A sequence like 3-1-4-1 makes a bump (a *jaggy*). Straight diagonals look best with equal runs
  (1:1, 2:1 or 3:1).
- **Thin lines should be 1 px wide.** Remove extra corner pixels where a line becomes 2 px thick,
  unless it's a deliberate style.
- **Anti-aliasing:** add only a few in-between colours by hand, on stronger curves inside the
  sprite. Don't put them on outer edges, which have to work on any background. Never use
  half-transparent edges.
- **Avoid pillow shading** (shading evenly inward from the outline). Shade from a light direction.
- **Avoid banding,** where shadow bands follow the outline exactly. Make their shapes different.
- **Dithering** suits large areas, skies, rough textures and retro styles. Avoid it on small or
  animated sprites, where it flickers. Use a regular pattern.
- **Materials:** metal has strong, abrupt contrast and sharp reflections. Cloth has soft, broad
  steps. Skin has warm middle tones. Glass is mostly transparent-looking colour with two small
  highlights. Wood has a few broken lines along the grain. Stone has chunky planes.
- **Faces:** at 16-32 px, 1-2 pixels can change the expression, so compare several versions.

## 4. Animation

Use few frames with clear poses. Vary how long each frame lasts, instead of adding more frames.
Keep the sprite's volume, colours and details consistent, and keep the feet at the same baseline.

| Action | Frames | Time per frame |
|---|---|---|
| idle | 2-6 | 150-300 ms |
| walk | 4, 6 or 8 | 80-140 ms |
| run | 6-8 | 60-90 ms |
| attack | 4-8 | 80-150 ms wind-up, 30-60 ms strike, 80-120 ms recovery |
| hit or hurt | 2-3 | 60-100 ms, plus a white flash for one frame |
| death | 5-10 | 80-140 ms, with a long final frame |

- **8-frame walk:** contact, down, passing, up, then the same four with the other leg forward.
  The body moves down by 1 px on *down* and up on *up*. The arms swing opposite the legs. Hair,
  capes and tails follow one frame late.
- **Sub-pixel animation:** suggest movement smaller than 1 px by changing colours at an edge or
  highlight instead of moving the whole outline. Use it for breathing, hair and small idle moves.
- **Smears:** on the fastest frame, stretch the weapon or limb into a clean arc in 2-3 colours,
  for a single frame.
- Draw side-view directions separately if light, writing or the weapon hand matters, because
  flipping moves the light source.
- **Check** all frames in one row and as a nearest-neighbour GIF at 4×. Look for flickering stray
  pixels, changing volume, sliding feet and jumps in the loop. Pack them with `spritesheet`, and
  list each frame's duration. If the durations differ, set them in the engine, since the JSON
  frame map doesn't include them.

## 5. Tiles

- Use one size for the whole set (16 or 32 px). Edges must line up with every neighbour, not
  only with copies of themselves. Check a 5×5 sample with mixed tiles as well as `tilecheck`.
- Make a plain base and 3-5 subtle variations. Use the special ones for only about 5-15% of tiles.
  Strong details make the grid obvious.
- **Auto-tiles** use a fixed layout, such as 16 tiles (edges) or 47 tiles (edges and corners).
  Follow the target engine's template exactly and test every combination.
- Walkable areas should be calmer and clearly different in brightness from walls, characters and
  hazards. Check that a character stands out on every ground tile.

## 6. Other sources

- **AI images** usually have inconsistent pixel sizes, soft edges and too many colours. Use them
  for ideas, then redraw at native size, or: find the true grid, sample the **centre or most common
  colour** of each cell, make the transparency fully on or off, map every pixel to the fixed
  palette (`quantize` with the palette and `dither=Image.Dither.NONE`), then clean up by hand. Don't use a
  smoothing filter or count a simple downscale as finished.
- **From 3D:** render at native size with anti-aliasing off, use an orthographic camera and a
  fixed light, map it to the palette, then fix the outlines, faces, hands and flickering pixels.
  This is good for rotations and vehicles, but still needs clean-up to look hand-made.

## 7. Check and finish

`media_tool.py pixelcheck sprite.png` finds the native size, colour count, half-transparent pixels
and stray pixels. **Run it on every delivered frame.** Half-transparent pixels should be 0 unless
the style deliberately uses them. Look at each stray pixel and keep only the intentional ones. A
clean result shows the file is tidy, but doesn't prove the art is good.

| Looks like | Cause | Fix |
|---|---|---|
| a shrunken picture | smooth downscaling | redraw at native size |
| dirty or noisy | stray pixels, too many colours | merge them into clusters and reduce the palette |
| bumpy curves | uneven runs | fix the run lengths |
| puffy | pillow shading | choose a light direction |
| dull | only black and white added to colours | shift the hue in each ramp |
| blurry in the game | texture filtering, or scaling by a fraction | use point/nearest filtering, whole-number scaling and no lossy compression |
| shimmering while moving | sprite or camera between pixels | snap them to the pixel grid |

**Finished when:** it reads at 1×, uses the palette and light from `style.md`, passes `pixelcheck`,
and matches the set. Lines and clusters are clean. Animations keep their volume and baseline and
loop cleanly. Files are lossless PNG at native size, with any enlarged previews kept separate.
Give the developer the pixels-per-unit value, the filter mode (point or nearest), the pivot and
the frame times.
