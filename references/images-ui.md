# Images, icons and UI art

For seamless textures, read `materials.md`. For pixel art, read `pixel-art.md`.

Contents: [choose a method](#1-choose-a-method) · [composition, value and colour](#2-composition-value-and-colour) ·
[icons](#3-icons) · [building icons](#4-building-icons) · [UI](#5-game-and-app-ui) ·
[illustrations and thumbnails](#6-illustrations-key-art-and-thumbnails) · [generator prompts](#7-image-generator-prompts) ·
[mistakes](#8-common-mistakes) · [finished](#9-finished-when)

## 1. Choose a method

| Method | Best for | Avoid for |
|---|---|---|
| **SVG** | flat or graphic icons, logos, interfaces, patterns, diagrams | painterly or realistic subjects |
| **Rendered from 3D** with the kit | inventory items, pickups, props, matching sets with real light | flat symbols |
| **Image generator** | characters, scenes, painterly or realistic art | exact layouts, text, precise sets |
| **Pillow / numpy** | exports, sprite work, tiling, effects | drawing complex subjects |
| **HTML/CSS** | layouts, text, previewing UI states | standalone illustrations |

Combining them often works best: generate the art, then add layout and text in HTML or SVG.

## 2. Composition, value and colour

- **One clear focal point.** It should have the strongest contrast, sharpest edges and most
  saturated colour. Everything else supports it.
- **Start with a few small options.** Make 3-6 tiny black-and-white thumbnails of different
  compositions, and pick the one that reads best before adding any detail.
- **Plan values in 3-5 groups** and keep them separate, with light, middle and dark areas. If it
  doesn't work in greyscale, colour won't fix it.
- **Use one main light.** Choose its direction and colour and apply it to every object. A bounce
  light and a thin rim light give depth. Contact shadows are darkest where objects touch, and
  they soften with distance.
- **Shift colour with light:** warm light with cooler shadows, or the reverse. Don't make shadows
  just by adding black. Use roughly 60/30/10 for the main, support and accent colours.
- **Vary the edges:** sharp at the focal point, softer elsewhere. If every edge is equally sharp,
  it looks like clip art.
- **Vary the spacing and sizes,** leave space around the subject, and avoid accidental touching
  edges.

## 3. Icons

A set should look as if one person drew it. Put these rules in `style.md` before drawing any icon:

| Rule | Typical choice |
|---|---|
| Canvas and safe area | 512 px master, with about 8-10% empty on every side |
| Balance | match visual weight, so circles and points extend 3-5% beyond squares |
| View | front or three-quarter, the same across the set |
| Light | top-left, the same in every icon |
| Outline | none, or one thickness for the whole set (2-4% of the canvas) |
| Corners | one corner-radius family |
| Detail | how many value steps, and the smallest allowed feature |
| Palette | shared colours, with a clear accent for each item or rarity |

- **Silhouette first.** Fill each icon with black. If you can't tell what it is, redesign it.
  Tilting long items 30-45° fills the square better.
- **Exaggerate what makes it recognisable** (a key's teeth, a potion's neck) and leave out the
  rest.
- **The smallest feature** must be at least 1.5-2 px at the smallest display size. At 32 px, that
  means 24-32 px in a 512 px master. Make simpler versions for 16-24 px.
- **Build up form in this order:** base colour → broad light side → shadow side and contact
  shadows → bounce light → rim light → one or two sharp highlights. Highlights should follow the
  material: tight on metal and glass, broad on cloth and wood.
- **Judge the whole set together** on light and dark backgrounds, using `isheet`, and check every
  icon with `sizes`. Look for any icon that is bigger, darker, busier or more saturated than the rest.
- Don't rely on colour alone for meaning. Give rarity or status a shape, frame or symbol too.

## 4. Building icons

**SVG:** define gradients, filters and highlights once in a shared template, and use them in
every icon so the set stays consistent. Draw each item as separate closed shapes: base, shadow,
light and highlights. Clip the shading to the silhouette. Use curves (`C`, `Q`, `A`) as well as
circles and rectangles, since an icon built from basic shapes looks like a placeholder. Keep a
`viewBox`, avoid external fonts, and give groups clear names.

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
  <defs>
    <linearGradient id="glass" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#BFF3EA"/><stop offset=".55" stop-color="#3FB7A6"/><stop offset="1" stop-color="#1B5F6B"/></linearGradient>
    <clipPath id="body"><path id="shape" d="M212 96h88v86c0 22 20 37 43 58 30 27 48 60 48 98 0 74-60 122-135 122s-135-48-135-122c0-38 18-71 48-98 23-21 43-36 43-58z"/></clipPath>
  </defs>
  <path d="M212 96h88v86c0 22 20 37 43 58 30 27 48 60 48 98 0 74-60 122-135 122s-135-48-135-122c0-38 18-71 48-98 23-21 43-36 43-58z" fill="url(#glass)"/>
  <g clip-path="url(#body)">
    <path d="M100 470h320V250c-30 110-120 170-250 160z" fill="#123B52" opacity=".35"/>   <!-- shadow side -->
    <path d="M160 300c10-34 34-58 60-78-18 48-30 92-28 150-22-14-38-38-32-72z" fill="#fff" opacity=".55"/>  <!-- highlight -->
  </g>
  <rect x="198" y="72" width="116" height="34" rx="12" fill="#A4713F"/>
</svg>
```

To make a PNG from an SVG, use an installed browser and check the transparency:
`msedge --headless --screenshot="C:\full\path\icon.png" --window-size=512,512 --default-background-color=00000000 "file:///C:/full/path/icon.svg"`
(Chrome and Chromium use the same options). `cairosvg` or `resvg` also work if they're installed.

**From 3D:** build the item with the kit, then use
`kit.studio("work/icon", clay=False, beauty=("icon",), res=1024)`. It saves `icon_beauty.png` on a
transparent background, with the same camera and lighting every time, so a set matches
automatically. Exaggerate proportions, use thicker parts and bigger bevels, and simplify small
details, because real proportions look thin at 64 px. Turn each item to its most recognisable
angle. Build items at similar sizes, then compare their visual weight.

**Export:** resize from the master with Lanczos, and check the small sizes separately, because
some need a simplified version. Check the edges on black, white and a strong colour to catch
halos. For app stores, get the current required sizes from the official documentation.

## 5. Game and app UI

- **Text belongs in code,** so it stays sharp, translatable and accessible. Generated art should
  be text-free.
- **Design every state before polishing:** normal, hover, pressed, focused, selected and disabled,
  plus loading or error where needed. Change at least two things, such as brightness and position:

| State | Typical change |
|---|---|
| hover | 5-10% brighter, slightly stronger edge or glow |
| pressed | 2-4% smaller or moved down 1-3 px, darker, shorter shadow |
| keyboard or controller focus | a clear outline, not only a colour change |
| selected | an accent, plus a marker or different frame |
| disabled | less saturation and contrast, with no highlight, but still readable |

- **Materials should match the game's world** (wood, brass, paper, hologram), but keep the area
  behind text calm. Build a panel in this order: drop shadow → outer frame → inner border →
  background gradient → subtle texture → top highlight → inner shadow. Put ornaments in corners.
- **9-slice panels:** keep detail in the four corners, make edges that can stretch or repeat,
  and leave the centre plain. Record the four border sizes in pixels. Preview a small, wide and
  tall version with CSS `border-image` before delivering.
- **Spacing:** use a 4 or 8 px grid. Touch targets should be at least 44-48 px, with 8 px between
  them. Keep important items clear of notches, rounded corners and TV edges.
- **Contrast:** at least 4.5:1 for body text, and 3:1 for large text, icons and control borders.
  Check it over the brightest and darkest game backgrounds.
- **Hierarchy:** one primary action per view. Use size, value, position and space before adding
  decoration.
- Export at 1×, 2× and 4× if the engine needs them. List each file's size, slice borders, state
  and text area in the manifest.

## 6. Illustrations, key art and thumbnails

- **Say it in one sentence:** who is doing what, where, and how should it feel? Remove anything
  that doesn't support that.
- **Choose the camera on purpose:** a low angle feels powerful, a high angle feels small or
  strategic, a wide lens feels energetic and a long lens feels calm. Overlap foreground, middle
  and background to create depth. Distant objects have less contrast and shift toward the sky colour.
- **Guide the eye** with light, faces, pointing shapes, and contrast. Check that the focal point
  still stands out in a blurred version.
- **Thumbnails:** use 1 subject, or 3 at most. Make the main face or object about 30-50% of the
  frame's height, separate it clearly from the background, and keep text to 0-4 words added
  afterwards. Judge it at about 160-320 px wide, beside similar thumbnails. Leave space where the
  platform puts timestamps or buttons. It must show what's really in the product.
- **Characters:** check hands, eyes, symmetry, how objects are held, clothing logic and whether
  the line of action is clear.
- Get the composition approved before making high-resolution or multiple versions.

## 7. Image generator prompts

Write a description, not a list of keywords, in this order:

> **subject** and identifying features → **action or pose** → **setting** → **composition and
> camera** → **lighting** → **materials and colour** → **medium and style** → **must keep** →
> **must avoid**

- Put the `style.md` prefix and approved reference images in every prompt. Reuse seeds if the
  model supports them, and **change one thing at a time**, so you learn what worked.
- Give positive instructions ("plain light-grey background"). Use a negative prompt only if the
  model supports one.
- **Sprites and icons:** "single centred object, entire object visible, plain solid background that
  contrasts with the subject, no text". Remove the background with a proper model and inspect the edges.
- **Consistent characters:** make an approved character sheet first (front, side, three-quarter,
  expressions and colours), then use it as a reference every time.
- Fix a small problem with inpainting or editing, not by regenerating the whole image. Upscale
  only after the art is approved, then check for invented texture.
- Don't name living artists, real people or brands. Describe the visual qualities instead.

## 8. Common mistakes

| Looks like | Cause | Fix |
|---|---|---|
| clip art | basic shapes, equal edges, default gradients | custom curves, varied edges and one light source |
| muddy | values too similar | regroup into 3-5 clear values |
| flat | no light direction or overlap | add light and shadow sides, contact shadows and overlaps |
| noisy at small sizes | too much detail | fewer, larger shapes and a simpler small version |
| mismatched set | rules made per icon | write the icon rules first, then compare everything together |
| pale outline | leftover background colour | clean up the edge colour and check on three backgrounds |
| typical AI look | glow everywhere, centred composition, plastic skin, random detail | choose the light, camera and story; simplify |
| UI looks good, but is hard to use | decoration competes with text | plain centre, stronger contrast, all states |
| stretched corners | not designed for 9-slice | detail in the corners only; test three sizes |

## 9. Finished when

- The subject reads immediately at its real size, in colour and greyscale.
- Light, perspective, materials and edges are consistent within the image and across the set.
- Icons have been checked as a set, at every delivery size, and on light and dark backgrounds.
- UI has every needed state, readable contrast, tested slices and no text inside the artwork.
- You've checked anatomy, objects, unwanted text and transparent edges at full size.
- Dimensions, transparency, colour format (sRGB) and file size match the target.
