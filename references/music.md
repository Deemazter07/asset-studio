# Music

You can't hear. Build from sound musical structure, check the notes, levels, loop and picture, and
**ask the user to listen**. Never describe how a result sounds.

Contents: [plan](#1-plan) · [harmony](#2-harmony) · [melody](#3-melody) · [rhythm and bass](#4-rhythm-and-bass) ·
[arrangement](#5-arrangement) · [performance and mix](#6-performance-and-mix) · [the kit](#7-the-music-kit) ·
[loops and adaptive music](#8-loops-and-adaptive-music) · [other sources](#9-other-sources) ·
[check](#10-check-and-finish) · [mistakes](#11-common-mistakes) · [finished](#12-finished-when)

## 1. Plan

- **Where it plays:** menu, exploring, combat, victory, trailer or background. Music under
  dialogue or gameplay needs fewer notes between 1 and 4 kHz and a calmer melody.
- **Length and repeats:** how long will people hear it? For a 10-minute session, use a longer
  loop (60-120 s) with two or three sections. Very short loops become tiring quickly.
- **Choose:** tempo, time signature, key or mode, instruments (about 4-7 parts), how the energy
  changes, and one memorable idea.
- If the user gives a reference song, describe its tempo, groove, instruments, density and mood.
  Don't copy its melody, recognisable riff or arrangement.

| Mood | Tempo (BPM) | Key or mode | Typical sounds |
|---|---|---|---|
| calm, cosy | 65-95 | major, Lydian or Mixolydian; 7th and 9th chords | keys, pluck, soft pad, light drums |
| wonder, exploring | 75-110 | Lydian or major, with open chords | strings, bells, pluck |
| adventure, heroic | 110-145 | Dorian, Mixolydian or major | strings, strong rhythm, toms |
| sad, reflective | 55-80 | natural minor | keys, strings, lots of space |
| mystery, stealth | 70-105 | minor, Phrygian or chromatic notes | low bass, sparse pluck, pad |
| combat | 130-175 | minor or Phrygian | driving bass, drums, short strings |
| funny, playful | 105-150 | major, with chromatic steps | pluck, short notes, gaps |
| retro arcade | 120-170 | major or minor, with strong hooks | chip, simple drums |
| victory sting | 110-150 | major, clear ending, 2-5 s | bells, strings, rising melody |

## 2. Harmony

- **Use a progression with a direction,** usually home → move away → tension → home. Loops need
  a last chord that leads back to the first, such as the V chord or a chord one step away.
- **Use `voice_lead`.** Good chords change by keeping shared notes and moving the others by
  small steps. Jumping blocks of notes are one of the clearest signs of an amateur arrangement.
- **Change chords at a musical pace:** every 1-2 bars is a good start. Change faster before a
  section ends, and slower for ambient music.
- Keep close chord notes **above about C3** (MIDI 48). Below that, use single notes, octaves or
  fifths to avoid mud. Use 7ths, 9ths, sus2 and sus4 for colour, with some plain chords for contrast.

| Feel | Progressions, in the key of C or A minor |
|---|---|
| warm | `Cmaj7 Am7 Fmaj7 G7`, `Fmaj7 Em7 Dm7 Cmaj7` |
| hopeful | `C G Am F`, `F G Em Am` |
| bittersweet | `Am7 Fmaj7 C G`, `Dm7 G7 Cmaj7 Am7` |
| adventurous | `Am G F G`, `C Bb F G` (Mixolydian) |
| dark | `Am F Dm E7`, `Am Bb Am E` (Phrygian colour) |
| mysterious | `Am9 Fmaj9 Dm9 E7`, or only `Am9 Fmaj9`, changing slowly |

Change common progressions with substitutions, bass notes, rhythm or a surprising chord, and keep
the voices moving smoothly. Section B should use a different start, rhythm or chord pace.

## 3. Melody

- **Start with a motif** of 2-5 notes with a clear rhythm. Rhythm is usually easier to remember
  than pitch. Repeat it 2-4 times with changes: move it, turn it upside down, stretch it, or
  change the ending. Too many new ideas make a melody hard to remember.
- **Form:** 4-bar phrases that ask a question and then answer it (A A' B A'') work well. Finish
  the first phrase on a tension note and the last on a chord note, unless the loop should keep going.
- **Shape:** mostly steps with a few jumps. After a big jump, usually step back the other way. Use
  one clear high point, often 60-75% of the way through.
- **Chord fit:** use chord notes on strong beats. Between them, use passing and neighbouring
  notes. Dissonant notes should resolve by step.
- **Leave space:** rest for about 20-40% of the time. Give another part a short reply in the gap,
  instead of playing two melodies at once.
- Stay in a comfortable range (usually 1-1.5 octaves). Game loops often need a light melody, or
  one that doesn't appear in every section.

## 4. Rhythm and bass

- **Choose the groove first,** then keep it recognisable and make small changes every 2, 4 or
  8 bars. Use ghost notes, rests and fills, but avoid a full fill every time.
- Patterns use 16 steps for a bar of 4/4:

| Groove | Kick | Snare or clap | Hat |
|---|---|---|---|
| steady rock/pop | `x.......x.......` | `....x.......x...` | `x.x.x.x.x.x.x.x.` |
| relaxed (`swing=0.15`) | `x.......x.x.....` | `....x.......x..o` | `x.o.x.o.x.o.x.xo` |
| four-on-the-floor | `x...x...x...x...` | `....x.......x...` | `..x...x...x...x.` |
| half-time | `x.........x.....` | `........X.......` | `x.x.x.x.x.x.x.xo` |
| driving combat | `X..x..x.X..x..x.` | `....X.......X..o` | `x.xxx.xxx.xxx.xx` |
| marching or adventure | toms `X..x..x.X.x.x.x.` | `....x.......x.oo` | none |

- **Bass and kick should work together:** share the main hits, but don't always play exactly the
  same notes. Use the root on beat 1, then fifths, octaves, passing notes and rests. Keep the bass
  mostly between E1 and G3. Short notes leave room for the kick, and long ones suit slower music.

## 5. Arrangement

Give each part a **role** and **its own pitch range**: foundation (bass, kick), harmony (pad, keys),
rhythm (hat, pluck), lead (melody), and accents (bells, fills). Usually have 3-4 active parts, and
no more than two that demand attention.

| Range | Usually used for |
|---|---|
| below 100 Hz | kick and bass only |
| 100-300 Hz | bass and low warmth; keep it uncluttered |
| 300 Hz-1 kHz | chords, body |
| 1-4 kHz | melody, attacks; also speech and important effects |
| above 5 kHz | hats, shimmer, air |

**Plan the energy before writing notes,** for example for a 32-bar loop:

| Bars | 1-4 | 5-8 | 9-16 | 17-20 | 21-28 | 29-32 |
|---|---|---|---|---|---|---|
| Energy (1-5) | 2 | 3 | 4 | 2 | 5 | 3 |
| What changes | chords, motif | + bass, light drums | full groove and melody | drums drop out, new chords | all parts, higher melody | parts drop out, leading back |

- Change something **every 4 or 8 bars:** add or remove a part, change its register or rhythm, use
  a counter-melody, or leave out the drums. Removing parts is as powerful as adding them.
- Use a short pickup, fill, rise or silence to lead into a new section.
- Don't double the melody all the time. Save octaves or thirds for the strongest section.
- The ending must lead naturally back into the beginning, in energy as well as harmony.

## 6. Performance and mix

- **Velocity is expression:** bar starts 0.75-0.9, other notes 0.5-0.7, ghost notes 0.2-0.4.
  Make phrases build and relax. If every note has the same velocity, it looks mechanical.
- **Timing:** `humanize=0.3-0.6` suits acoustic styles and 0-0.2 suits electronic or chip music.
  Adjust note lengths too, so phrases have gaps to breathe. Add 0.1-0.25 of swing if the style
  needs it.
- **Balance:** start with `play(..., gain=)` near lead 0.5, bass 0.5, chords 0.3-0.4, accents
  0.2-0.3, and drums 0.55-0.75. Then check the balance in the pictures of each stem.
- **Panning:** keep kick, snare, bass and lead near the centre. Put supporting parts ±0.2-0.5 to
  the sides and balance left with right. It should still work in mono.
- **Reverb:** bass 0, drums 0.05-0.1, lead 0.15-0.25, chords 0.25-0.4, and bells up to 0.5. Use one
  `room` for every part: 0.6-1.0 s for close and lively, 1.2-1.8 s for general music and 2.5-4 s
  for large or ambient music. Fast music needs less reverb.
- Leave headroom and dynamics. Loudness comes last, and being louder doesn't fix an arrangement.

## 7. The music kit

`sk.Song(bpm, bars, beats=4, swing=0, humanize=0.5, room=1.4, seed=0)` makes a song that is
**exactly** the right length. Notes, releases and reverb that continue past the end wrap around
to the beginning, so it loops without a crossfade.

Instruments: `pluck`, `keys`, `bell`, `pad`, `strings`, `bass`, `lead`, `chip`. Each note is
`(start beat, length in beats, pitch, velocity)`. Beats begin at **0** and count from the start of
the song, so bar 3 in 4/4 starts at beat 8. Pitch can be `"C#4"`, a MIDI number or a chord list.

```python
import sys
sys.path.insert(0, r"<skill folder>/scripts"); import synth_kit as sk

song = sk.Song(bpm=92, bars=16, swing=0.12, room=1.5, seed=5)
A, B = ["Am7", "Fmaj7", "C", "G"], ["Dm7", "Am7", "Fmaj7", "E7"]     # E7 leads back to Am7
names = A + A + B + A[:3] + ["E7"]
chords = sk.voice_lead(names, octave=4)

song.play("pad", [(b * 4, 4, c, 0.5) for b, c in enumerate(chords)], gain=0.32, reverb=0.4)
song.play("pluck", [(b * 4 + i * 0.5, 0.45, c[(i * 2) % len(c)] + 12, (0.75, 0.4, 0.55, 0.45)[i % 4])
                    for b, c in enumerate(chords) for i in range(8) if b >= 4 and i not in (3, 7)],
          gain=0.34, pan=-0.3, reverb=0.25)
song.play("bass", [(b * 4 + s, l, sk.chord(n, 2)[0] + up, v) for b, n in enumerate(names) if b >= 2
                   for s, l, up, v in ((0, 1.3, 0, .85), (1.75, .5, 0, .55), (2.5, 1.2, 7 if b % 4 == 3 else 0, .75))],
          gain=0.5, reverb=0)
motif = [(0, 1, "E5"), (1, 0.5, "D5"), (1.5, 1.25, "C5")]                       # same rhythm each time ...
answer = [(0, 1, "E5"), (1, 0.5, "G5"), (1.5, 2, "A5")]                         # ... with a new ending
song.play("bell", [(bar * 4 + s, l, p, 0.75) for bar, phrase in ((4, motif), (6, answer), (12, motif), (14, answer))
                   for s, l, p in phrase], gain=0.28, pan=0.2, reverb=0.45)
groove = {"kick": "x.......x.x.....", "snare": "....x.......x..o", "hat": "x.o.x.o.x.o.x.xo"}
song.drums(groove, gain=0.6, bars=[b for b in range(4, 16) if b not in (8, 9, 15)])      # leaves space for the new section
song.drums({"kick": "x.......x.......", "tom": "..........x.x.xx"}, gain=0.6, bars=[15], name="fill")
sk.save("source/theme.wav", song.render())
```

The bass example moves up a fifth (+7) to vary every fourth bar. Change notes that clash with
the chord, such as when using `m7b5`. Check every melody note on a strong beat against the
current chord. Write a small script to list any that aren't in the chord, and decide whether each
one is intentional.

**Try the structure before the production:** render chords, bass and melody first, then add the
rhythm and the rest. If the idea only works with effects, improve the idea.

## 8. Loops and adaptive music

- Use a whole number of bars. Finish `Song.render()` audio with `--seamless`. **Don't use `--loop`
  on it,** because that shortens the music and changes its beginning.
- For audio that doesn't loop, use `finish --loop --bpm 120 --beats 4`, which removes whole bars.
  Trim the source to a whole number of bars first. A crossfade can still combine chords that
  don't match, so check the harmony and ask the user to listen.
- **Loop the WAV or OGG version.** MP3 and M4A add silence, so use them only for music that plays
  once. If there's an intro, make separate intro and loop files that meet at a bar line.
- **Layered (vertical):** use `song.stems()`, for example for explore, tension and combat. All
  the stems have the same length and tempo, so the engine can fade each one up or down. **Give
  every stem the same gain when exporting** (the example below does this). Don't run
  `audio_tool.py finish` on individual stems, because that changes their balance. Check that each
  planned combination works. `render()` also removes rumble and adds light saturation, so the
  stems together won't match it exactly.

```python
import numpy as np
stems = song.stems()
top = np.abs(sum(stems.values())).max()                      # one shared level, so the balance is kept
for name, x in stems.items():
    sk.save(f"export/godot/theme_{name}.wav", x / top * 0.5, peak_db=None)
```

- **Sections (horizontal):** make sections that can follow each other in any planned order. End
  each one on a bar line and use a shared tempo, key relationship and short transition pieces.
  List the allowed changes and where they can happen, such as every 2 bars.
- **Stings:** 1-5 s, in the same or a related key. State whether they play over the music or
  replace it.

## 9. Other sources

- **MIDI + soundfont:** better for realistic acoustic instruments. If `fluidsynth` and a soundfont
  with a suitable licence are installed, write MIDI and render it. Record the soundfont's licence.
  Otherwise use the music kit, and say that its instruments are synthesised.
- **AI music generators:** state **purpose and mood → tempo, key and time signature → instruments
  and their roles → section-by-section energy → melody, groove and production → length →
  instrumental, and what to avoid**. Ask for stems and exact bar lengths if supported, but check
  them, because models often ignore these instructions. Keep 2 versions, and check their structure,
  ending, level and extra voices. Check the licence for the planned use.

## 10. Check and finish

```
audio_tool.py finish source/theme.wav export/godot/mus_theme --kind music --seamless --formats wav,ogg
audio_tool.py picture export/godot/mus_theme.wav qa/mus_theme.png
```

- **Level:** -16 LUFS for game music, or the project's level. `finish` uses one fixed gain plus a
  peak limiter. If a lot of limiting is needed, fix the arrangement or use a quieter target.
- **Length:** `bars × beats × 60 / BPM` seconds, to the nearest millisecond. `loop_click_ratio`
  should be about 1 or less. A level jump is normal when the loop starts on a drum hit.
- **Picture:** you should see the energy plan, with sections starting on time and silences left
  clear. One dense block means there's no contrast. Bright vertical lines between drum hits can be
  clicks. If the very bottom is always bright, there may be too much low end. Compare the pictures
  of each stem to find which parts overlap.
- **Notes:** check the key, ranges, voice leading, chord notes on strong beats, rests, velocity
  range, motif repeats and changes every 4 or 8 bars.
- Listen checks for the user: melody, harmony, groove, balance, harsh or low sounds, emotion, and
  **at least three repeats of the loop**, on speakers and headphones.

## 11. Common mistakes

| Problem | Cause | Fix |
|---|---|---|
| forgettable | no motif, or too many | one short idea, repeated with changes |
| blocky harmony | every chord jumps | `voice_lead`, shared notes and varied rhythm |
| repetitive | identical bars, no energy plan | change something every 4-8 bars and add a B section |
| crowded | every part plays all the time | give each part a role and range, and remove some |
| mechanical | fixed velocity, timing and note lengths | shape phrases and use a little humanising |
| muddy | low chords, reverb on bass, long kick and bass notes | raise the chords, dry the bass, use shorter notes |
| tiring | bright, busy melody on a short loop | a longer loop, with fewer highs and notes |
| wrong notes | strong-beat notes outside the chord | check them, then resolve them by step or change them |
| skips a beat | `--loop` without `--bpm`, or a wrong length | whole bars and `--seamless` |
| gap in the loop | an MP3 or M4A file | use WAV or OGG |
| stems don't balance | levelled separately | the same gain for every stem |

## 12. Finished when

- It supports its scene, and the motif, sections and energy changes are clear in the notes and picture.
- The voices move smoothly, and the parts keep to their roles and ranges. Every unusual note is
  intentional.
- The length, loop, level, formats, peaks, stems and licence are correct and recorded.
- It's marked **"measured, pending a listen"**, with specific questions for the user.
