# 3D and motion animation

Contents: [plan](#1-plan) · [build in stages](#2-build-in-stages) · [what makes it feel right](#3-what-makes-it-feel-right) ·
[timing](#4-timing) · [easing](#5-easing-with-the-kit) · [recipes](#6-recipes) · [loops](#7-loops) ·
[characters](#8-characters) · [engines](#9-engines) · [mistakes](#10-common-mistakes) · [finished](#11-finished-when)

## 1. Plan

- **Purpose:** feedback, gameplay, mood or story? Gameplay motion has to read clearly and respond
  quickly, so realism comes second. Players feel delay more than they notice smoothness.
- **The physical story:** what drives it (muscle, spring, motor or gravity), how heavy it is, what
  slows or stops it, and what moves as a result.
- **Set the facts:** frame rate (30 is a good default, 60 for very fast motion), length, whether it
  loops, which parts move and around which pivot, and how it starts and ends. Clips that connect
  must share their first or last pose exactly.
- **Find reference:** name a real example ("an old cast-iron oven door") and describe its motion
  as seconds and angles before making any keys.

## 2. Build in stages

1. **Key poses:** start, anticipation, extreme, impact and rest. They should tell the story as
   still images, each with a clear silhouette. Check the pivots here.
2. **Timing:** decide how long each pose is held and how long the moves take. Test this before
   polishing any curves, since it makes the biggest difference.
3. **Arcs and secondary motion:** rotations normally make arcs. Let loose parts follow a little
   late, then add overshoot and settling.
4. **Loop and export:** review the exported `anim_01.png` to `anim_08.png` together in an `isheet`.
   Eight frames can miss the fastest moment, so render that moment separately, for example with
   `kit.studio("work/impact", clay=False, beauty=(), frames=12)` after narrowing the frame range.

## 3. What makes it feel right

- **Anticipation:** a small move the opposite way first, about 10-25% of the main move. The bigger
  the action, the more it needs. Skip it, or use 1-3 frames, where the player needs an instant response.
- **Weight:** heavy things start slowly, build up speed, stop hard and barely bounce. Light things
  start fast and flutter or bounce. **Timing shows weight, so size alone doesn't.**
- **Spacing:** frames close together look slow, and frames far apart look fast. Constant spacing
  looks mechanical, so use it only for machines, conveyors and constant spins.
- **Overshoot and settle:** go 3-10% past the target, come back, and settle in one or two smaller
  moves. Each is roughly 30-50% of the one before. Heavy, stiff or damped things overshoot less.
- **Follow-through and overlap:** different parts shouldn't all start and stop together. Offset
  handles, chains, cloth, tails and antennae by 2-5 frames, and more toward the tip.
- **Arcs:** joints and thrown objects move in curves. Straight paths look robotic.
- **Contacts:** feet, hands and lids stop exactly on surfaces, without sliding or passing
  through them. A small reaction sells the impact: a shake, dust, a bounce or a sound.
- **Holds:** give the eye 6-15 frames to read an important pose, with a tiny drift instead of a freeze.
- **Squash and stretch:** keep the volume (stretch 1.1 in length means about 0.95 in each other
  direction). Use it for soft or stylised things, at 5-20%. Rigid objects shouldn't deform.

## 4. Timing

Starting points at 30 fps. Change them to fit the subject and the gameplay:

| Action | Frames | Notes |
|---|---|---|
| button or lever press | 3-6 in, 5-8 out | quick in, softer out |
| UI panel or pop-up | 5-9 (150-300 ms) | exits are about 30% faster than entrances |
| light attack: wind-up / strike / recover | 4-8 / 2-4 / 8-14 | the strike is the fastest part |
| heavy attack: wind-up / strike / recover | 12-24 / 3-5 / 18-30 | 2-4 frames of hold on impact |
| jump: crouch / leave the ground / land / recover | 3-5 / 1-2 / 1-2 / 6-10 | air time comes from gameplay physics |
| light door | 12-20 | accelerates fast, small bounce |
| heavy door or gate | 45-90 | slow start, shudder on stopping |
| chest opening | 20-35 | strain, fast swing, overshoot, settle |
| pickup bob and spin | 60-120 loop | 3-8 cm bob, and one full turn per loop |
| walk cycle (two steps) | 24-32 loop | matches the movement speed |
| run cycle (two steps) | 16-22 loop | both feet leave the ground |
| idle | 60-150 loop | breathing, with one small unexpected move |

## 5. Easing with the kit

`kit.animate(obj, path, keys, clip=)`: each key is `(frame, value[, interpolation[, easing]])`, and
its easing controls the move **to the next key**. Rotations are in radians.

| Feel | Interpolation, easing |
|---|---|
| natural start and stop | `"SINE"` or `"CUBIC"`, `"EASE_IN_OUT"` |
| gravity, falling or slamming | `"QUAD"` or `"CUBIC"`, `"EASE_IN"` |
| thrown up or slowing from drag | `"QUAD"` or `"CUBIC"`, `"EASE_OUT"` |
| snappy, with overshoot | `"BACK"`, `"EASE_OUT"` |
| rubber or a bouncing ball | `"BOUNCE"`, `"EASE_OUT"`; add bounces by hand for control |
| spring wobble | `"ELASTIC"`, `"EASE_OUT"`; use rarely, as it looks cartoonish |
| motors and constant spin | `"LINEAR"` |
| switches and stepped poses | `"CONSTANT"` |

```python
d = math.radians
kit.animate(lid, "rotation_euler", [
    (1,   (0, 0, 0), "SINE", "EASE_IN_OUT"),
    (8,   (d(-4), 0, 0), "SINE", "EASE_IN_OUT"),     # strains, stuck
    (12,  (d(-2), 0, 0), "BACK", "EASE_OUT"),        # gives way and overshoots
    (34,  (d(-104), 0, 0), "LINEAR"),                # holds open
    (64,  (d(-104), 0, 0), "CUBIC", "EASE_IN"),      # falls under its own weight
    (82,  (0, 0, 0), "SINE", "EASE_OUT"),            # hits, then a small bounce
    (86,  (d(-5), 0, 0), "SINE", "EASE_IN"),
    (91,  (0, 0, 0), "LINEAR"),
    (120, (0, 0, 0))], clip="OpenClose-loop")
```

- **Moving parts:** build each part where it belongs, then use `hinge = kit.pivot("Lid", (x, y, z))`
  and `kit.attach(part, hinge)`. Nothing jumps, and you animate only the pivot. Put the pivot
  exactly on the real hinge or axle.
- Parts sharing a clip name export as one clip in Blender 4.4 and later. Keep one clip per file if
  you're unsure how the engine handles several.
- Calling `animate` again with a new clip name for the same object replaces its active clip. If an
  object needs several clips, build and export each one separately.
- **Overlap:** copy the keys to the second part, start them 2-5 frames later and reduce the movement.
- Code is good at mechanical, prop, camera and UI motion. Complex character acting isn't a good
  fit for it; see section 8.

## 6. Recipes

- **Pickup:** one constant full spin, plus a bob on a pivot with sine easing. Don't start both at
  their extreme. When it's collected, use a 2-3 frame squash, a fast rise and a shrink over 6-8
  frames.
- **Lever or switch:** resist for 2-4 frames, snap past the middle, hit the stop, then vibrate by
  1-2° for 4-6 frames. The connected part reacts 2-3 frames later.
- **Heavy door or gate:** the lock first, then a small drop or shudder, a slow start, steady
  movement with slight irregularity, a hard stop and some settling dust.
- **Wheels and gears:** linear rotation, with every gear speed set by its tooth count and
  alternating direction. A rolling wheel turns `distance / radius` radians. Forward and reverse
  gears must mesh exactly.
- **Turret:** quick turn, small overshoot, then settle. When it fires, the barrel recoils in 1-2
  frames and returns in 8-12, while the base rocks slightly later.
- **Machine idle:** layers at different speeds, such as a slow sway, a quicker piston and an
  occasional hiss or stutter. Every layer must repeat a whole number of times per loop.
- **Pendulum, sign or lantern:** a sine swing, with chain links and decorations following 2-4
  frames behind. It swings less over time unless something keeps driving it.
- **Destruction:** a few large pieces that share one impact direction. Pieces near the impact
  move first, small pieces fly farther, and heavy ones barely leave the ground.

## 7. Loops

- The first and last keys have the same value. A full spin can end at exactly one turn (2π),
  since the pose is the same. Speeds must match across the seam too: a smooth pose with a
  sudden change in speed still looks like a hitch. Linear curves suit constant motion; a loop
  can also start and end on a hold or at the end of a swing.
- `loop_gap_m` in `stats.json` should be about 0. It compares **poses only**, so check the frames
  next to the seam for speed.
- Every repeating layer must fit a whole number of times: in 120 frames, use 120, 60, 40, 30 or 24.
- Don't put one very noticeable event in a short idle, because repetition makes it obvious. Use a
  longer loop, or make a separate clip to play occasionally.
- If a clip name ends in `-loop` or `-cycle`, Godot loops it automatically. Elsewhere, turn looping
  on in the engine.

## 8. Characters

Use a rigging tool and a motion library or text-to-motion model, then spend the effort on
clean-up. Auto-rigging is mostly reliable for ordinary two-legged characters in a clean A- or
T-pose. Options include the generator's rigging tool, Roblox `auto_setup_avatar` or Mixamo
(used by the user).

1. **Check the rig first:** bend the elbows, knees, shoulders, hips and neck to about 90° and look
   for collapsed joints. Use no more than 4 bones per vertex, which is Roblox's limit too.
2. **Retarget,** then check proportions, hand positions and foot contact.
3. **Choose in-place or root motion** before making the clips. In-place suits responsive gameplay
   controllers. Root motion suits attacks, climbs and cinematics. Use the same choice across a set.
4. **Clean up:** foot sliding, body parts passing through each other, twisted wrists, noise,
   twinned poses (both arms moving identically) and pops at the loop.
5. **Walk cycle poses,** then the same four mirrored: *contact* (legs widest), *down* (lowest, with
   the body's weight on the front foot), *passing* (legs cross), *up* (highest). Hips rotate
   opposite the shoulders, and arms swing opposite the legs and slightly late. The head stays the
   steadiest part.
6. **Match speed:** `speed = distance covered in one full cycle / cycle length`. Give this number
   to the developer, because a mismatch is what makes feet slide.
7. **Idles** need breathing, a shift in weight and small head or hand movement. **Attacks** need
   a clear line of action and a pose the player can read before the strike.

## 9. Engines

These are setup notes. Check the first import in the engine.

- **Godot:** animations are inside the `.glb`. Use `-loop` names. Put colliders for moving parts
  on the moving node.
- **Unity:** use the Generic rig for props and mechanical objects, and Humanoid for characters
  that need retargeting. Turn on Loop Time, and Loop Pose if needed, for each clip.
- **Unreal:** import a character's skeleton once, then import later animations onto it. For a
  simple moving prop, it's often easier to use its separate meshes and move the pivot in a
  Blueprint Timeline. Give the developer the key times and angles.
- **Roblox:** character animations are imported through the Animation Editor or 3D Importer, with
  one track per file. Doors, chests and pickups are usually simpler with their separate MeshParts
  and `TweenService` or constraints. Give the developer a table of time, angle and easing.
- **Web:** GLB clips play in three.js (`AnimationMixer`) and Babylon.js. Motion on a web interface
  should use CSS or the Web Animations API. Move it with `transform` and `opacity` only, and
  respect `prefers-reduced-motion`.

For every game clip, list: **name, frame rate, length, whether it loops, root motion, and event
frames** (footsteps, hit, sound, effects). Put the list in the manifest.

## 10. Common mistakes

| Looks like | Cause | Fix |
|---|---|---|
| robotic | constant speed, or everything moving together | easing, plus 2-5 frame offsets |
| floaty | slow falls, soft impacts | accelerate downward, stop hard |
| weightless | starts instantly | anticipation and a slower start |
| mushy | soft easing everywhere | add sharp changes and holds |
| cartoonish when it shouldn't be | too much elastic or overshoot | smaller settles, adjusted for weight |
| sluggish controls | a long wind-up on a player action | 1-3 frames of anticipation; spend the time on recovery |
| feet slide | speed doesn't match | section 8, step 6 |
| parts detach or orbit | wrong pivot or parent | use `kit.attach`; check the pivot is on the axle |
| hitch in the loop | pose or speed differs | section 7 |
| gears pass through each other | wrong ratio or phase | set by tooth count; check close up |

## 11. Finished when

- The story reads from the key poses, and the weight fits the object.
- Nothing starts, stops or moves together unless it should. Contacts don't slide or intersect.
- Loops match in both pose and speed, and every layer repeats a whole number of times.
- The exported file has the expected clip names, lengths and moving parts.
- The frame strip and the fastest moment have been checked. **Frames can't show how motion feels
  in real time, so mark it "pending playback" and ask the user to watch it.**
