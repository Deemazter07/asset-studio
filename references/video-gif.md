# Video and GIF

For the audio, also read `sfx.md` and `music.md`. For movement inside a shot, read `animation.md`.

Contents: [plan](#1-plan) · [shots](#2-shots-and-camera) · [choose a method](#3-choose-a-method) ·
[turntables](#4-turntables-and-3d-shots) · [motion graphics](#5-motion-graphics) · [AI video](#6-ai-video) ·
[edit](#7-edit) · [colour and sound](#8-colour-sound-and-titles) · [export](#9-assemble-and-export) ·
[GIF](#10-gifs) · [check](#11-check) · [mistakes](#12-common-mistakes) · [finished](#13-finished-when)

## 1. Plan

- **One message:** what should the viewer know, feel or do? Choose the most important frame and
  build the video around it.
- **Where it plays:** size, shape, length, sound on or off, captions, loop, file limit, and areas
  covered by buttons. Many people watch without sound, so the pictures should make sense alone.
- **The first 1-2 seconds** need the clearest image or change. Don't open on a slow logo, an empty
  scene or a black frame.
- **Make a shot list before rendering,** and get approval if generating or rendering will cost much:

| # | Time | What we see and why | Framing and camera | Movement | Sound, text | Transition |
|---|---|---|---|---|---|---|
| 1 | 0-2.0 s | closed chest, so we wonder what's inside | close, 70 mm, slow push in | latch rattles at 1.4 s | creak, low drone | cut on movement |
| 2 | 2.0-4.5 s | it opens, and this is the reveal | medium, low angle | lid swings and gold lights up | impact, chime | hold |

| Use | Typical shape and length |
|---|---|
| website hero loop | 16:9 or page shape, 6-12 s, no sound, under about 2-5 MB |
| turntable | 1:1 or 16:9, 5-8 s, seamless loop |
| product or game trailer | 16:9, 15-60 s |
| short social video | 9:16, 6-30 s, key content away from the edges |
| feature demo | shape of the screen, 5-20 s per feature |

## 2. Shots and camera

- **Each shot has one purpose.** Change the distance or angle enough to justify each cut: wide
  (where), medium (what's happening), close (detail or emotion).
- **Choose a composition:** use a clear focal point, depth, leading lines and space in the
  direction of movement or gaze. Keep it stable throughout the move, not only in the first frame.
- **Choose a lens:** 18-28 mm for energetic spaces, 35-50 mm for a natural view, and 70-100 mm
  for product or hero shots. Wide lenses up close distort objects.
- **Move the camera for a reason:** push in (importance), pull out (context), orbit (form), track
  (follow), crane (scale), or stay still (focus). Use one main movement per shot.
- **Ease the camera:** start and stop gradually over 10-25% of the shot, unless it's a continuous
  loop. Keep the focus at a steady pace.
- **Keep screen direction consistent:** if something exits right, it should enter from the left
  in the next shot. Keep the camera on one side of the action.
- **Light:** use one main direction and mood, separate the subject from the background, and
  match the light across cuts. A moving highlight or a slow light change can reveal materials.
- **Pace:** 1-2 s for energy, 2-4 s for general shots, and 4-8 s for calm or detailed ones. People
  need about 1 s plus roughly 0.3 s per word to read text. Vary the lengths.

## 3. Choose a method

| Method | Best for |
|---|---|
| **Blender render** | 3D assets, exact camera and lighting, consistent objects, turntables |
| **Web page (SVG, CSS, canvas)** | titles, UI demos, charts, logos you own, motion graphics |
| **Real engine or app capture** | gameplay and interfaces, which must be shown truthfully |
| **AI image-to-video** | natural movement and atmosphere, when exact details aren't critical |
| **ffmpeg** | assembling, timing, transitions, audio, simple movement, compression |

Use real gameplay when showing gameplay, and label concept footage as concept footage. You can
combine methods, but match the frame rate, perspective, light, grain and colour.

## 4. Turntables and 3D shots

```python
import sys
sys.path.insert(0, r"<skill folder>/scripts"); import blender_kit as kit, bpy
kit.reset()
bpy.ops.import_scene.gltf(filepath=r"C:\full\path\SM_Chest.glb")      # the exported file, so it shows what ships
kit.studio("work/turn", clay=False, beauty=False, turn=180, res=(1280, 720), samples=32)   # 6 s at 30 fps
```

`turn` is the number of frames in one full rotation. The last frame comes just before the first,
so it loops without a repeated frame. Before the full render, do a short test: `turn=6`, the final
size and a timer. Multiply to estimate the total, and **tell the user if it will take more than
a few minutes**. Files with baked textures render much faster than procedural source files.

For your own shots, use a separate script and only a background copy of the scene. Animate an
Empty for the camera to follow, and ease it with `kit.animate`. Render **numbered PNG frames** so
an interrupted render can continue. Start with a low-quality version, then check the first, middle
and last frames plus the fastest movement before the final render.

- Use motion blur with a 180° shutter (`scene.render.use_motion_blur = True`,
  `scene.render.motion_blur_shutter = 0.5`) for natural movement. Turn it off for pixel art,
  UI and very fast GIFs.
- For depth of field, focus on an object and keep the whole important area sharp.
- Denoising can flicker between frames. If so, use more samples and compare consecutive frames.
- Use the same view transform, exposure and lighting for a whole sequence.

## 5. Motion graphics

- Plan the timing first: the opening, an order for the information, a hold to read it, and then the
  exit. Elements can enter 60-120 ms apart. Entrances usually take 200-500 ms, and exits 150-300 ms.
- Use one motion style with 2-3 reusable easing curves and distances. Moves should have a purpose,
  such as showing where something came from or what changed. Avoid moving everything at once.
- Fade text together with a small movement (8-24 px), and keep it still while people read.
- Use the project's fonts and check their licences. Keep text at least 4-5% from the edges, use a
  4.5:1 contrast ratio, and add a background shape over changing footage.
- For exact web renders, calculate everything from a **frame number**, not real time
  (`t = frame / fps`). Then capture every frame in a browser, using the same size and scale, after
  the fonts have loaded. Normal screen recordings can drop frames.

## 6. AI video

1. **Approve a keyframe first.** It must already have the right character, composition, light and
   style, and no mistakes. Image-to-video keeps it more consistent than text alone.
2. **Write one shot per prompt:** subject's movement → camera movement → changes in the scene →
   speed and mood → what must stay the same. "The lid slowly rises on its rear hinge; gold coins
   catch warm light. Locked camera. The shape, straps and lock stay unchanged."
3. Keep shots to the model's comfortable length (often 5-10 s), with one main action and camera
   move. Use first and last frames if supported, especially to connect shots or make a loop.
4. Make 2 versions after the cost has been approved. Reject changing faces, hands, text, object
   counts or logos, as well as impossible physics, flicker and jumps. Trim weak beginnings and ends.
5. Keep reference images, seeds, frame rate and style consistent across shots. **Add text, logos
   and UI later.** Only upscale or add frames after approval, then check fast movement for warping.

Check the licence and follow the skill's rules about real people and brands.

## 7. Edit

- **Make a rough cut** using stills or low-quality shots, and settle the order and timing before
  the final renders.
- **Cut on movement,** impact, a look or the beat. Hard cuts are usually best. Use dissolves for
  time passing or a change of mood, and wipes or whip-pans only if they fit the style. Keep cuts
  off the same beat every time.
- **Start late and leave early:** remove set-up and leftover movement that doesn't add anything.
  Let important results stay on screen long enough.
- **Build it up:** hook → context → progress or proof → strongest moment → clear ending or
  seamless loop. Use quieter moments to make the main one stronger.
- **For a loop,** match the first and last positions, movement direction, speed, lighting and
  effects, not only the picture. A forward-and-back loop works only for motion that can naturally
  reverse. Otherwise crossfade two compatible moments, or design movement that repeats.

## 8. Colour, sound and titles

- **Colour:** match exposure, white balance, black level and saturation between shots first, then
  add one subtle look to the whole video. Protect skin, brand and gameplay colours. Check dark
  details and bright areas at delivery quality.
- **Sound:** start with the most important effects, then ambience, music and voice. Match hits to
  the **exact frame** (`frame / fps`). Sounds can start 2-8 frames before a cut or continue after
  it (J- and L-cuts). Make room for speech by lowering the music, and fade or finish it musically.
- Render the whole mix to one WAV and finish it with `--lufs -14` for online video, or the
  platform's target. Don't level every clip separately. Mark it **"measured, pending a listen"**.
- **Titles and captions:** add them after generating footage. Captions should match the speech,
  use 1-2 short lines and avoid covering important content. Provide a caption file if there's
  speech, and check spelling, timing and safe areas in every aspect ratio.

## 9. Assemble and export

All clips need the same size, frame rate, pixel format and colour settings before joining them.
Keep a high-quality master and create the smaller versions from it. Don't compress the same file
again and again.

```bash
# numbered frames to a high-quality master
ffmpeg -y -framerate 30 -i work/turn/turn_%04d.png -c:v libx264 -preset slow -crf 14 -pix_fmt yuv420p work/master.mp4

# crossfade two matching clips for 0.4 s (offset = first clip's length - 0.4)
ffmpeg -y -i a.mp4 -i b.mp4 -filter_complex "[0:v][1:v]xfade=transition=fade:duration=0.4:offset=3.6,format=yuv420p[v]" -map "[v]" -c:v libx264 -preset slow -crf 14 work/cut.mp4

# add the finished sound without re-compressing the picture
ffmpeg -y -i work/master.mp4 -i work/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -shortest work/final.mp4

python media_tool.py webvideo work/final.mp4 export/web/chest_turn --crf 20
```

- `-shortest` stops at the shorter track, so check that it doesn't cut off a fade or the final frame.
- `webvideo` makes MP4 (H.264) and WebM (VP9). Use `--mute` for silent loops. A lower CRF means
  better quality and a larger file, so compare fast, dark and detailed frames. Normal MP4s don't
  support transparency. For transparent web video, make a VP9 WebM with
  `-pix_fmt yuva420p` and test it in the target browsers.
- On the web, use `<video autoplay muted loop playsinline poster="...">`. Provide a still image
  and respect `prefers-reduced-motion`.

## 10. GIFs

GIFs have 256 colours per frame, rough transparency, large files and no sound. **Use MP4 or WebM
on websites.** Use GIF only where needed, such as READMEs, email and some chat apps.

- Use **one idea, 2-5 s**, with a clear first frame, a steady camera and a seamless loop. Crop
  closely and avoid film grain, gradients, big fades and full-frame movement, because they make
  files larger and show banding.
- GIF frame times are whole hundredths of a second. **10, 12.5, 20, 25, 33.3 and 50 fps** work
  exactly, but 15, 24, 30 and 60 don't and would play at the wrong speed. `media_tool.py gif`
  picks the nearest exact rate that isn't higher than the one you ask for. Use 20-25 for smooth
  motion, or 10-12.5 for simple demonstrations.
- If the file is too large, try these in order: make it shorter → crop → remove background
  movement → lower the size → lower the frame rate → use fewer colours. `media_tool.py gif` lowers
  the size and frame rate together to reach `--max-kb`, so check the size and speed it reports.
- Show the result for a moment before the loop starts again. Check text at its real size and
  playback speed. Some apps show only the first frame, so make it useful.
- Pixel art needs its exact palette, nearest-neighbour scaling by a whole number and no dithering.
  `media_tool.py gif` uses smooth scaling and dithering, so use Pillow or a custom ffmpeg command
  for pixel art.

## 11. Check

1. **Look at `vsheet`** for the order, composition, colour and consistency.
2. **Check the key moments** at full size: first and last frames, 3-5 frames on each side of every
   cut or loop, the fastest action, every title and any generated hands, faces or text.
   `ffmpeg -ss 2.4 -i clip.mp4 -frames:v 5 qa/cut_%02d.png` extracts five frames.
3. **Compare neighbouring frames** for flicker, jumping exposure, missing or repeated frames and warping.
4. **Use `ffprobe`** for size, frame rate, length, frame count, video and audio formats, pixel
   format and file size. Check the audio with `audio_tool.py`.
5. Check the sound against the shot list's frame times, and view the video at the size people will
   see it. Check each delivered version, including its safe areas.

Still images can't show pacing, smoothness or how the sound matches. Mark them **"pending
playback"**, and ask the user to watch it all, including three repeats for a loop.

## 12. Common mistakes

| Looks like | Cause | Fix |
|---|---|---|
| a slideshow | similar shots, all the same length | vary shot size, length, movement and purpose |
| aimless camera | movement without a reason | one purposeful move with soft starts and stops |
| cheap transitions | too many effects | hard cuts on movement |
| boring start | slow logo or empty shot | begin with the clearest image or change |
| floating object | no contact shadow, mismatched light | match the floor, light direction and perspective |
| flickering | noise, denoising or exposure changes | more samples, steady settings and frame checks |
| changing character | text-only AI video or long shots | approved keyframes, short shots and references |
| messy text | generated inside the video | add it in the edit |
| blocky or banded | compressed too much or several times | export from the master, with a lower CRF |
| loop hitches | a repeated end frame or speed mismatch | leave out the duplicate; match both position and speed |
| sound feels late | timing was estimated | place it by frame and allow for delay in the sound file |
| huge or odd-speed GIF | too much movement, or an unsupported frame rate | shorten and crop it; use an exact rate (section 10) |

## 13. Finished when

- The message and focal point are clear without sound, and the start, main moment and ending work.
- Shots have a purpose and a consistent direction, colour, light and style. Loops match in
  position and speed.
- There are no unwanted artifacts, text errors, flicker, missing frames or cut-off audio, and
  titles are in safe areas with good contrast.
- The size, frame rate, length, formats, audio level and file size match the target, and
  `vsheet`, the key frames and all versions have been checked.
- It's marked **"pending playback"** for pacing and sync, with specific questions for the user.
