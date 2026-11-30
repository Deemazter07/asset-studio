"""Worked example: a 0.9 m treasure chest that opens and closes (134 parts, 15.4k triangles).

  blender -b --factory-startup --python-exit-code 1 --python chest_build.py -- OUT_FOLDER
  blender -b --factory-startup --python ../scripts/blender_finish.py -- --in OUT_FOLDER/chest.blend \
      --out OUT_FOLDER/godot --name SM_Chest --target godot --max-tris 16000 --max-tex 2048 --collision

Read it for the method, not to copy the design:
- The big shapes come first (box body, arched lid), then construction (rim, frame, straps, hinges),
  then small fixings. The gold lock is the focal point, and the planks stay calm.
- Every part has a reason: straps hold the planks, rivets hold the straps, hinges carry the lid.
- Handmade parts vary slightly (seeded, so every build is the same). Metal parts line up.
- Straps and rims sit 1-2 cm above the planks. In the first version they sat too low, and plank
  corners poked through them. A close-up review caught it.
- Own collision boxes keep the chest hollow. One automatic hull would fill it in.
"""
import math, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import blender_kit as kit
import bpy
from mathutils import Matrix

OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "."
random.seed(7)
kit.reset(fps=30)

W, D, H = 0.90, 0.56, 0.36       # body width, depth, height
T = 0.035                        # plank thickness
R, SQUASH = D / 2, 0.78          # lid radius, and how flat its arch is
TOP = H + 0.02                   # where body and lid meet
QUARTER = math.pi / 2
STRAPS = (-0.27, 0.27)

def wobble(a):
    return random.uniform(-a, a)

# ---- materials: two woods and two metals, different in brightness and roughness
oak = kit.material("Oak", "wood", size=0.9)
dark = kit.material("DarkOak", "wood", size=0.9, color="#6B4526", color2="#33200F", edge_color="#9C7448")
iron = kit.material("Iron", "iron", size=0.9)
gold = kit.material("Gold", "gold", size=0.5, edge_wear=0.3)
hole = kit.material("Hole", "rubber", size=0.9, color="#08080A", dirt=0)

def rivet(name, loc, rot, r=0.011):
    """A domed head. Domes point along +Z, so rot has to turn them to face outward."""
    return kit.part(kit.lathe(name, [(r, 0), (r * 0.92, r * 0.35), (r * 0.55, r * 0.68), (0, r * 0.8)],
                              loc, rot, sides=12), iron)

# ---- body: three planks per side, with small gaps and small differences
plank = H / 3
for i in range(3):
    z = plank * (i + 0.5) + 0.02
    for side in (-1, 1):
        kit.part(kit.box(f"Front{side}{i}", (W - 0.01, T, plank - 0.006),
                         (wobble(.002), side * (D / 2 - T / 2) + wobble(.002), z), (0, wobble(.004), 0)),
                 oak, bevel=0.005)
        kit.part(kit.box(f"Side{side}{i}", (D - 2 * T, T, plank - 0.006),
                         (side * (W / 2 - T / 2) + wobble(.002), 0, z), (0, 0, QUARTER)), oak, bevel=0.005, grain="x")
kit.part(kit.box("Floor", (W - 2 * T, D - 2 * T, T), (0, 0, 0.04)), dark, bevel=0.003)
for x in (-1, 1):
    for y in (-1, 1):
        kit.part(kit.box(f"Foot{x}{y}", (0.09, 0.09, 0.05), (x * (W / 2 - 0.05), y * (D / 2 - 0.05), 0.015)),
                 dark, bevel=0.006, grain="x")
for side in (-1, 1):  # a darker rim for the lid to rest on
    kit.part(kit.box(f"RimF{side}", (W + 0.02, T + 0.014, 0.034), (0, side * (D / 2 - T / 2), TOP - 0.012)),
             dark, bevel=0.005)
    kit.part(kit.box(f"RimS{side}", (D - 2 * T, T + 0.014, 0.034), (side * (W / 2 - T / 2), 0, TOP - 0.012),
                     (0, 0, QUARTER)), dark, bevel=0.005, grain="x")

# ---- ironwork on the body
for k, x in enumerate(STRAPS):
    for side in (-1, 1):
        kit.part(kit.box(f"Strap{k}{side}", (0.055, 0.009, H - 0.02), (x, side * (D / 2 + 0.004), H / 2 + 0.012)),
                 iron, bevel=0.0025)
        for n in range(3):
            rivet(f"RivB{k}{side}{n}", (x, side * (D / 2 + 0.0085), 0.07 + n * 0.12), (-side * QUARTER, 0, 0))
    kit.part(kit.cyl(f"Hinge{k}", 0.014, 0.085, (x, D / 2 + 0.010, TOP + 0.004), (0, QUARTER, 0), sides=14),
             iron, bevel=0.002)
for x in (-1, 1):
    for y in (-1, 1):  # L-shaped corner brackets
        kit.part(kit.box(f"CornF{x}{y}", (0.075, 0.009, H - 0.02),
                         (x * (W / 2 - 0.033), y * (D / 2 + 0.004), H / 2 + 0.012)), iron, bevel=0.0025)
        kit.part(kit.box(f"CornS{x}{y}", (0.009, 0.075, H - 0.02),
                         (x * (W / 2 + 0.004), y * (D / 2 - 0.033), H / 2 + 0.012)), iron, bevel=0.0025)
        for n in range(3):
            rivet(f"RivC{x}{y}{n}", (x * (W / 2 - 0.035), y * (D / 2 + 0.0085), 0.07 + n * 0.12), (-y * QUARTER, 0, 0))
    # side handle: a plate, two lugs, and a ring that hangs from them
    px = x * (W / 2 + 0.005)
    kit.part(kit.box(f"HPlate{x}", (0.010, 0.17, 0.07), (px, 0, 0.23)), iron, bevel=0.003)
    for y in (-0.06, 0.06):
        kit.part(kit.box(f"HLug{x}{y}", (0.030, 0.020, 0.030), (px + x * 0.012, y, 0.235)), iron, bevel=0.004)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.062, minor_radius=0.0085, major_segments=24, minor_segments=8,
                                     location=(px + x * 0.022, 0, 0.185), rotation=(0, QUARTER, 0))
    bpy.context.object.name = f"HRing{x}"
    kit.part(bpy.context.object, iron, angle=60)

# ---- lid: planks along an arch, all attached to a pivot on the hinge line
hinge = kit.pivot("Lid", (0, D / 2 - 0.01, TOP + 0.008))
ZC, PLANKS, lid = TOP + 0.008, 7, []

def on_arch(a, r):
    """Point on the arch at angle a (0 = front, pi = back), and the X turn that faces +Z outward."""
    return (-math.cos(a) * r, ZC + math.sin(a) * r * SQUASH), math.atan2(math.cos(a), math.sin(a) / SQUASH)

def arch(r, steps=18):
    return [(-math.cos(math.pi * i / steps) * r, math.sin(math.pi * i / steps) * r * SQUASH) for i in range(steps + 1)]

for i in range(PLANKS):
    (y, z), turn = on_arch(math.pi * (i + 0.5) / PLANKS, R - T / 2)
    lid.append(kit.part(kit.box(f"LidPlank{i}", (W - 0.004, math.pi * R / PLANKS - 0.004, T), (0, y, z), (turn, 0, 0)),
                        oak, bevel=0.006))
for x in (-1, 1):
    lid.append(kit.part(kit.prism(f"LidCap{x}", arch(R - 0.012), 0.03, (x * (W / 2 - 0.02), 0, ZC), (0, 0, QUARTER)),
                        dark, bevel=0.003, grain="x"))
    lid.append(kit.part(kit.prism(f"LidEdge{x}", arch(R + 0.023) + arch(R - 0.045)[::-1], 0.022,
                                  (x * (W / 2 + 0.002), 0, ZC), (0, 0, QUARTER)), iron, bevel=0.0025))
for k, x in enumerate(STRAPS):
    lid.append(kit.part(kit.prism(f"LidStrap{k}", arch(R + 0.021) + arch(R - 0.002)[::-1], 0.055, (x, 0, ZC),
                                  (0, 0, QUARTER)), iron, bevel=0.002))
    for i in range(1, 6):
        (y, z), turn = on_arch(math.pi * i / 6, R + 0.020)
        lid.append(rivet(f"RivL{k}{i}", (x, y, z), (turn, 0, 0)))
for side in (-1, 1):
    lid.append(kit.part(kit.box(f"LidRim{side}", (W + 0.012, T, 0.03), (0, side * (R - T / 2), ZC + 0.012)),
                        dark, bevel=0.005))
hasp = [(-.035, .05), (.035, .05), (.035, -.045), (.02, -.075), (-.02, -.075), (-.035, -.045)]
lid.append(kit.part(kit.prism("Hasp", hasp, 0.010, (0, -D / 2 - 0.016, TOP)), iron, bevel=0.0025))
for x in (-0.02, 0.02):
    lid.append(rivet(f"RivH{x}", (x, -D / 2 - 0.021, TOP + 0.032), (QUARTER, 0, 0), 0.008))
for o in lid:
    kit.attach(o, hinge)

# ---- focal point: a gold shield-shaped lock plate with a raised keyhole
shield = [(-.085, .075), (.085, .075), (.088, -.01), (.06, -.07), (0, -.105), (-.06, -.07), (-.088, -.01)]
kit.part(kit.prism("LockPlate", shield, 0.012, (0, -D / 2 - 0.006, 0.255)), gold, bevel=0.003)
kit.part(kit.cyl("LockBoss", 0.036, 0.012, (0, -D / 2 - 0.014, 0.235), (QUARTER, 0, 0), sides=20), gold, bevel=0.003)
kit.part(kit.cyl("KeyTop", 0.010, 0.004, (0, -D / 2 - 0.0205, 0.242), (QUARTER, 0, 0), sides=12), hole)
kit.part(kit.prism("KeyBottom", [(-.004, 0), (.004, 0), (.008, -.026), (-.008, -.026)], 0.004,
                   (0, -D / 2 - 0.0205, 0.240)), hole)

# ---- the reward: one mound does most of the work, and loose coins break up its outline
mound = kit.lathe("Mound", [(0.42, 0), (0.34, 0.05), (0.2, 0.095), (0.08, 0.115), (0, 0.118)], (0, 0, 0.21), sides=20)
mound.data.transform(Matrix.Diagonal((0.92, 0.55, 1.0, 1.0)))
kit.part(mound, gold, angle=60)
for i in range(34):
    a, far = random.uniform(0, 2 * math.pi), math.sqrt(random.random())
    kit.part(kit.cyl(f"Coin{i}", 0.026, 0.005,
                     (math.cos(a) * far * 0.34, math.sin(a) * far * 0.19, 0.21 + 0.122 * (1 - far * far * 0.95)),
                     (wobble(.5), wobble(.5), 0), sides=14), gold, bevel=0.001, segments=1)

# ---- collision: five boxes, so the chest stays hollow
for name, size, loc in (("COL_floor", (W, D, 0.06), (0, 0, 0.03)),
                        ("COL_front", (W, 0.05, H), (0, -D / 2 + 0.02, H / 2)),
                        ("COL_back", (W, 0.05, H), (0, D / 2 - 0.02, H / 2)),
                        ("COL_left", (0.05, D, H), (-W / 2 + 0.02, 0, H / 2)),
                        ("COL_right", (0.05, D, H), (W / 2 - 0.02, 0, H / 2))):
    kit.box(name, size, loc).hide_render = True

# ---- animation: strain, fast opening with overshoot, hold, heavy drop, one small bounce, rest
deg = math.radians
kit.animate(hinge, "rotation_euler", [
    (1, (0, 0, 0), "SINE", "EASE_IN_OUT"),
    (8, (deg(-4), 0, 0), "SINE", "EASE_IN_OUT"),
    (12, (deg(-2), 0, 0), "BACK", "EASE_OUT"),
    (38, (deg(-104), 0, 0), "LINEAR"),
    (68, (deg(-104), 0, 0), "CUBIC", "EASE_IN"),
    (86, (0, 0, 0), "SINE", "EASE_OUT"),
    (90, (deg(-5), 0, 0), "SINE", "EASE_IN"),
    (95, (0, 0, 0), "LINEAR"),
    (120, (0, 0, 0))], clip="OpenClose-loop")

kit.save(os.path.join(OUT, "chest.blend"))
print("loop gap (m):", round(kit.loop_gap(1, 120), 6), "| parts:", len(kit.shown()))
