# Sound effects and ambience

You can't hear. Design from the physics, measure the result, look at its picture, and **ask the
user to listen**. Never describe how a result sounds.

Contents: [plan](#1-plan) · [layers](#2-design-in-layers) · [kit](#3-the-sound-kit) · [recipes](#4-recipes) ·
[variations](#5-variations) · [ambience](#6-ambience-and-loops) · [generators](#7-ai-sound-generators) ·
[finish](#8-finish-and-deliver) · [reading pictures](#9-check-the-picture) · [mistakes](#10-common-mistakes) · [finished](#11-finished-when)

## 1. Plan

Write one sentence: **what** hits or moves against **what**, its **size and material**, how
**hard or fast**, in **what space**, at **what distance**, and what it should **tell the player**.
"A 1 m iron-bound lid drops shut in a small stone room, close by, heavy and final" can be designed.
"Chest sound" can't.

- **Purpose:** UI and gameplay feedback should be short, consistent and easy to tell apart.
  Story sounds can be longer and more detailed. Rank what matters most, because not every sound
  can be loud.
- **Timing:** feedback starts within 5 ms of the file's start. For animated actions, work from the
  event frames: `seconds = frame / fps`.
- **Repetition:** the more often a sound plays, the shorter, softer, less tonal and more varied it
  should be.

| Type | Typical length |
|---|---|
| UI click or hover | 30-120 ms |
| pickup, confirm | 200-700 ms |
| footstep | 150-500 ms |
| impact, weapon hit | 200-900 ms |
| door, machine, ability | 0.5-3 s |
| explosion, large event | 2-5 s |

## 2. Design in layers

Most professional effects use 3-6 layers. Each has one job and its own time or frequency range:

| Layer | Job | When | Typical range |
|---|---|---|---|
| **Attack** | contact and sharpness | 0-20 ms | 2-10 kHz |
| **Body** | material and size | 5-400 ms | 150 Hz-3 kHz |
| **Weight** | force or size | 0-300 ms | 40-120 Hz |
| **Detail** | grit, rattles, debris, sparks | spread out, after the attack | 1-12 kHz |
| **Tail** | the space or ringing | after the body | depends on the space |
| **Sweetener** | character, such as magic or a game's signature | subtle | wherever there's room |

- **Start with the body,** then add one layer at a time and give each a reason to be there. If
  removing a layer changes nothing, leave it out.
- **Give layers separate ranges.** If two compete, filter one with `band` or delay it by 5-30 ms.
  One layer should own the low end. Roll off everything else below about 100-150 Hz.
- **Offset the layers slightly.** Real events are sequences: contact → give → rattle → settle. If
  everything starts on the same sample, it looks like one flat block.
- **Size:** larger objects have lower pitches, longer ringing and more weight.
- **Hardness:** harder contact has a faster attack and more high frequencies.
- **Damping:** wood and plastic stop quickly. Metal and glass ring. Cloth, dirt and flesh barely
  ring and are mostly low thuds and noise.
- **Distance:** farther away means fewer highs, less attack and more reverb, not just lower volume.
- **Contrast:** a tiny gap or a short rise makes the main hit feel stronger. Don't push everything
  to maximum.

## 3. The sound kit

`synth_kit.py` includes physically based starting points and tools. Write one seeded `work/build_sfx.py`:

| Function | Use |
|---|---|
| `impact(material, size, hardness, rng=)` | hits: wood, metal, glass, stone, plastic, ceramic |
| `footstep(surface, weight, rng=)` | wood, stone, metal, gravel, grass, snow |
| `whoosh(dur, low, high, pan, rng=)` | swings, dashes, flying objects, transitions |
| `click(pitch, rng=)`, `chime(notes, step, ring, rng=)` | UI, pickups, success or failure |
| `explosion(size, rng=)` | blasts, with debris |
| `osc`, `noise`, `adsr`, `decay` | building your own layers |
| `band`, `sweep`, `drive`, `shift` | filter, moving filter, saturation, change pitch and speed |
| `layer((sound, gain, start, pan), ...)` | mix; use a pan value only for stereo results |
| `reverb(x, seconds, mix, damp)` | add a space (the result is stereo) |
| `takes(make, count, seed)`, `save(path, x)` | real variations; 48 kHz 24-bit WAV |

Pass the same `rng` to every layer in a take. Envelopes matter more than waveforms: use `decay`
for things that are struck, and `adsr` for things that are held.

```python
import sys
sys.path.insert(0, r"<skill folder>/scripts"); import synth_kit as sk

def lid_slam(rng):
    wood  = sk.impact("wood", 1.0, 0.45, rng)                          # heavy body
    iron  = sk.band(sk.impact("metal", 0.35, 0.7, rng), 500) * 1.0     # fittings, kept out of the low end
    latch = sk.impact("metal", 0.06, 0.9, rng)
    parts = [(wood, 1.0), (iron, 0.28, 0.006), (latch, 0.35, rng.uniform(0.07, 0.10)),   # bounces shut
             (wood, 0.22, rng.uniform(0.11, 0.15))]
    for _ in range(6):                                                 # coins settling inside
        parts.append((sk.impact("metal", rng.uniform(0.02, 0.03), 0.8, rng), rng.uniform(0.02, 0.07),
                      rng.uniform(0.05, 0.35)))
    return sk.layer(*parts)

for i, x in enumerate(sk.takes(lid_slam, 3, seed=11)):
    sk.save(f"source/chest_close_{i + 1:02d}.wav", x)                  # mono and dry, for 3D sound
```

Synthesis works well for UI, retro, sci-fi, magic, impacts, whooshes, simple footsteps, rumbles
and machines. **For voices, animals, crowds, complex cloth, liquids or realistic weather, use
recordings or an AI sound generator,** and tell the user if none is available.

## 4. Recipes

| Sound | Layers |
|---|---|
| **Sword swing** | `whoosh` at 600-5000 Hz (0.2-0.35 s), and a very quiet high metallic ring near the fastest point. A heavier weapon is lower and longer |
| **Sword on armour** | hard metal impact (0.3-0.5 m), a short band of noise above 3 kHz, a low thump, then a smaller metal hit 15-40 ms later |
| **Punch** | thump falling from 150 to 55 Hz, a soft wood hit filtered below 1.5 kHz, and a 10 ms band of noise at 1-4 kHz. A whoosh 60-100 ms before it makes it feel bigger |
| **Wood breaking** | 3-6 wood impacts of falling size within 120 ms, 8-15 little cracks over 300 ms, and splinters as high bands of noise |
| **Glass breaking** | one large glass hit with a sharp attack, then 20-40 tiny glass hits (2-8 cm) that get quieter and further apart over 0.8 s |
| **Door** | latch click → creak (a pulse wave at 70-250 Hz with uneven pitch, filtered at 500-2500 Hz) → a heavy impact, latch and frame rattle |
| **Coin pickup** | `chime` with two rising notes (a fourth or fifth apart) 60-80 ms apart, and a tiny metal hit at the start. Keep it under 0.5 s |
| **UI set** | one family: hover (quiet, short), press (`click`), confirm (rising), back (falling), error (two low, close notes), disabled (dull, with no tone). Use shared pitches and layers |
| **Magic cast** | gather (a rising sweep with sparkle, 0.3-1 s) → release (whoosh, low drop and bright hit) → tail (detuned bell notes with long reverb). Each element gets its own texture: crackle for fire, glass for ice, noise bursts for lightning |
| **Laser** | a fast downward pitch slide (`osc` with an array of frequencies, about 2500 → 300 Hz in 80-150 ms), a sharp click, and light `drive` |
| **Gun, stylised** | 2-5 ms sharp click, a short burst of saturated noise, a low thump, small mechanical sounds 40-120 ms later and an outdoor or indoor tail |
| **Explosion** | `explosion(size)`. Up close: more crack and debris. Far away: filter out the highs, start the rumble later and use a longer tail |
| **Engine or machine** | a saw or pulse at the firing rate, with harmonics and noise that follow each pulse, and slight random variation. Make separate low, middle and high loops that the engine can crossfade |

## 5. Variations

Make **4-6** for common sounds (footsteps, hits, gunfire), **2-3** for occasional ones and 1 for UI
(which should be consistent). Change the hit position, the timing between layers, the pitch by
±1-3%, the ring time by ±10-20%, the detail layer and the balance. Don't just change the pitch of
one file.

Every take should have similar loudness, length and character, so none stands out. Compare the
pictures side by side: the general shape should match, and the details should differ. Suggest
these engine settings: random choice without repeats, ±5% pitch, ±1-2 dB volume, and a limit on
how many copies can play at once.

## 6. Ambience and loops

- Build it from **a steady bed** (air, room tone, distant wind), **slow movement** (gusts or waves
  over 8-30 s), and **occasional details** (drips, creaks, birds). Keep details as separate
  one-shot files for the engine to place at random, because in the loop they make repetition obvious.
- Make loops 30-90 s long. Avoid memorable moments, and don't make the start or end unusually
  loud or quiet. Use pink or brown noise with gentle, changing filters, because white noise is
  harsh over time.
- Use `finish --kind ambience --loop --xfade 3 --lufs -24` for sounds without a beat, such as
  natural beds. If the audio already loops exactly, use `--seamless`. For engines and machines,
  fit a whole number of cycles and use `--seamless`. A crossfade can make their tone waver.
- Check both loop values and the pictures. Then ask the user to listen to three or more repeats.

## 7. AI sound generators

- Describe the **source and material → action and force → sequence → space and microphone
  distance → length → what to leave out**: "Heavy iron-bound wooden chest lid slams shut, a
  metal latch rattles once, close and dry, small stone room, 1.2 seconds, no music, no voice."
- Ask for separate layers (body, latch, coins) when you need control. Generate 3-4, then build the
  final sound from the best parts. Ask for dry sounds in 3D games, because the engine adds the space.
- Check for background noise, cut-off ends, extra events, unwanted music and stereo width. Then
  trim and finish each one the same way.

## 8. Finish and deliver

```
audio_tool.py finish source/step_01.wav export/unity/sfx_step_wood_01 --kind sfx --mono --formats wav
audio_tool.py picture export/unity/sfx_step_wood_01.wav qa/step_wood_01.png
```

- **Mono and mostly dry** for sounds with a position in a 3D world, since the engine adds
  direction, distance and reverb. **Stereo** for UI, music, ambience and cutscenes. Check stereo
  files in mono as well, because opposite channels can cancel each other.
- `--kind sfx` makes every file's highest **peak** -1 dBFS, but equal peaks don't mean equal
  loudness. Balance the family in the engine, or export at the levels you planned with
  `save(..., peak_db=None)` and leave out the peak step. Say which one you used.
- Use WAV for short sounds. For compressed files, test that looping and start timing still work.
- **Roblox:** MP3, OGG, WAV or FLAC, up to 48 kHz, under 20 MB and under 7 minutes. Check the
  Creator Hub for upload limits.
- Use clear names, such as `sfx_chest_close_wood_heavy_01`. List the event, number of variations,
  mono or stereo, loop, space and the suggested settings in the manifest.

## 9. Check the picture

`audio_tool.py picture` shows the waveform above a spectrogram. Time runs left to right. Frequency
goes from 0 Hz at the bottom to 16 kHz at the top, and brighter means louder.

| What you see | What it means |
|---|---|
| a clear bright column at the very start | a strong attack. If it starts late, trim it |
| a thin, full-height line after the attack | a **click**, unless you put a layer there |
| the same brightness all the way through | no separate attack, body and tail |
| evenly spaced horizontal lines | a pitched sound. Uneven spacing suggests metal, glass or wood |
| almost nothing above 3-4 kHz | dull or distant. Is that intended? |
| bright everywhere, mostly at the top | harsh. Use fewer highs or a softer attack |
| bright at the very bottom, for a long time | too much low end, so shorten or filter it |
| a tall flat-topped waveform | clipping or too much drive |
| the picture stops suddenly | the end is cut off |
| takes look the same | not real variations |

Pictures can show structure and technical faults. They **can't tell you if it sounds good**.

## 10. Common mistakes

| Problem | Cause | Fix |
|---|---|---|
| thin | no body or weight | add a layer at 150-500 Hz, or a short thump |
| muddy | several layers own the low end | keep one, and filter the rest above 100-150 Hz |
| like one lump | every layer starts together | offset them by 5-40 ms, in physical order |
| toy-like or beepy | pure tones, smooth fades | uneven harmonics, noise and fast attacks |
| gets annoying | bright, tonal, long or no variation | shorter and softer, with real takes |
| feels late | silence at the start or a slow attack | check `leading_silence_s`; sharpen the attack |
| unreal in 3D | stereo or built-in reverb | mono and dry |
| clicks | layers cut off, or a loop that doesn't match | `layer` fades ends automatically; check the seam |
| all the same loudness | peaks matched without thinking about the mix | plan which sounds matter most |

## 11. Finished when

- The event, material, size and space match the brief, and the timing matches the animation.
- The layers have separate jobs and ranges, with no unexplained clicks or cut-off ends in the picture.
- Takes differ in their details, while their length and level stay consistent.
- Level, format, channel count, length and loop checks pass, and names and settings are listed.
- It's marked **"measured, pending a listen"**, with specific questions for the user, such as "Is
  the latch too loud compared with the lid?"
