#!/usr/bin/env python3
"""Smoke test for every helper script. Run it from a project folder:

  python selftest.py                  everything (a few minutes when Blender is found)
  python selftest.py audio synth      only some parts: audio, synth, media, blender

It opens the exported files and checks what is inside them, because a file can exist and still
have lost its materials. Outputs go to a throwaway folder under the current directory (deleted
afterwards), like real use, so temp-dir-on-another-drive bugs show up. Needs ffmpeg, Pillow and
numpy; the blender part also needs Blender (on PATH, or set BLENDER=path/to/blender).
"""
import io, json, os, shutil, struct, subprocess, sys, tempfile

sys.dont_write_bytecode = True
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"  # no __pycache__ inside the skill folder
import numpy as np
from PIL import Image, ImageStat

HERE = os.path.dirname(os.path.abspath(__file__))
BLENDER = os.environ.get("BLENDER") or shutil.which("blender")

def run(*cmd, code=0):
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    assert p.returncode == code, (f"exit {p.returncode}, expected {code}: {' '.join(cmd)[:600]}\n"
                                  f"{p.stdout[-2500:]}\n{p.stderr[-2500:]}")
    return p.stdout

def tool(script, *args):
    return run(sys.executable, os.path.join(HERE, script), *args)

def ff(*args):
    run("ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args)

def pixels(*path):
    return np.asarray(Image.open(os.path.join(*path)).convert("RGBA")).astype(int)

# ---------------------------------------------------------------- audio

def audio(d):
    o = lambda n: os.path.join(d, "out", n)
    def finish(src, dst, *args):
        return json.loads(tool("audio_tool.py", "finish", src, o(dst), *args))
    hit, beat = os.path.join(d, "hit.wav"), os.path.join(d, "beat.wav")
    ff("-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo:d=0.3", "-f", "lavfi", "-i", "sine=f=440:d=1",
       "-filter_complex", "[1]aformat=channel_layouts=stereo[s];[0][s]concat=n=2:v=0:a=1", hit)
    q = finish(hit, "sfx_hit", "--kind", "sfx", "--mono", "--formats", "wav,ogg")["qa"]
    assert q["channels"] == 1 and q["leading_silence_s"] < 0.01 and -1.5 < q["true_peak_dbtp"] < -0.5, q
    assert os.path.getsize(o("sfx_hit.ogg")) > 0
    # 8 bars at 120 BPM = 16 s: quiet pad, loud kicks (these peaks push loudnorm into dynamic mode)
    import synth_kit as sk
    t = sk.seconds(16)
    x = 0.06 * (np.sin(sk.TAU * 220 * t) + np.sin(sk.TAU * 330 * t))
    for b in range(32):
        x[b * 24000:b * 24000 + 12000] += 0.85 * sk.osc(60, 0.25) * sk.decay(0.25, 0.055)
    sk.save(beat, x)
    r = finish(beat, "beat", "--kind", "music", "--seamless", "--formats", "wav,mp3")
    q = r["qa"]
    assert q["duration_s"] == 16 and abs(q["integrated_lufs"] + 16) < 0.5 and q["true_peak_dbtp"] <= -0.9, q
    assert q["loop_click_ratio"] < 1.2 and "warning" in r, r
    # the mix balance must not change: kick-to-pad ratio before and after
    def ratio(path):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "48000", "-f", "f32le", "-"],
                             capture_output=True, check=True).stdout
        a = np.frombuffer(raw, np.float32)
        early, late = a[:96000], a[-96000:]
        return [np.abs(p).max() / np.sqrt((p[18000:23000] ** 2).mean()) for p in (early, late)]
    start, end = ratio(o("beat.wav"))
    assert abs(start / end - 1) < 0.05, ("level drifts over time", start, end)
    q = finish(beat, "bars", "--kind", "music", "--loop", "--bpm", "120", "--formats", "wav")["qa"]
    assert q["duration_s"] % 2 == 0 and q["loop_click_ratio"] < 1.2, q  # whole 2 s bars
    tool("audio_tool.py", "picture", o("beat.wav"), o("beat.png"))
    assert Image.open(o("beat.png")).size == (1200, 700)

def synth(d):
    import synth_kit as sk
    rng = lambda: np.random.default_rng(1)
    made = {f"hit_{m}": sk.impact(m, 0.4, rng=rng()) for m in sk.MATERIALS}
    made |= {f"step_{s}": sk.footstep(s, rng=rng()) for s in sk.SURFACES}
    made |= {"whoosh": sk.whoosh(pan=0.5, rng=rng()), "click": sk.click(rng=rng()),
             "chime": sk.reverb(sk.chime(rng=rng()), 0.5), "boom": sk.explosion(0.5, rng())}
    for name, x in made.items():
        assert np.isfinite(x).all() and np.abs(x).max() > 0.01, name
        assert np.abs(x[-1]).max() < 0.01 * np.abs(x).max(), f"{name}: cut off before silence (clicks)"
    a, b = sk.takes(lambda r: sk.footstep("wood", rng=r), 2, seed=3)
    n = min(len(a), len(b))
    assert abs(np.corrcoef(a[:n], b[:n])[0, 1]) < 0.95, "takes are nearly identical"
    for name, voice in sk.INSTRUMENTS.items():  # in tune: strongest partial near the written pitch
        f = sk.hz("A4")
        x = voice(f, 1.0, 0.7, rng())[4800:48000]
        spec, fr = np.abs(np.fft.rfft(x * np.hanning(len(x)), 1 << 18)), np.fft.rfftfreq(1 << 18, 1 / sk.SR)
        near = (fr > f * 0.94) & (fr < f * 1.06)
        assert abs(1200 * np.log2(fr[near][spec[near].argmax()] / f)) < 20, f"{name} is out of tune"
    assert sk.midi("C4") == 60 and sk.midi("Bb3") == 58 and sk.chord("Am7") == [69, 72, 76, 79]
    led = sk.voice_lead(["C", "F", "G", "C"])
    assert all(sum(abs(p - q) for p, q in zip(x, y)) <= 9 for x, y in zip(led, led[1:])), led
    song = sk.Song(bpm=120, bars=2, seed=1)
    song.play("pad", [(0, 8, "C3", 0.6)]).play("bell", [(7.5, 0.5, "C5", 0.9)])  # rings past the end
    song.drums({"kick": "x...x...", "hat": "x.x.x.xo"})
    out = song.render()
    assert out.shape == (4 * sk.SR, 2) and set(song.stems()) == {"pad", "bell", "drums"}
    path = os.path.join(d, "song.wav")
    sk.save(path, out)
    q = json.loads(tool("audio_tool.py", "qa", path))
    assert q["duration_s"] == 4 and q["loop_click_ratio"] < 1.5, q
    for bad in (lambda: sk.save(path, np.zeros(100)), lambda: sk.midi("H4"), lambda: sk.chord("Cfoo"),
                lambda: song.play("bell", [(99, 1, "C4", 1)])):
        try:
            bad()
        except ValueError:
            continue
        raise AssertionError("bad input was accepted")

# ---------------------------------------------------------------- media

def media(d):
    o = lambda n: os.path.join(d, "out", n)
    clip = os.path.join(d, "clip.mp4")
    ff("-f", "lavfi", "-i", "testsrc2=s=640x360:d=3:r=30", "-f", "lavfi", "-i", "sine=d=3", "-shortest", clip)
    frames = []
    for n, c in ((5, (200, 60, 60)), (10, (60, 200, 60)), (15, (60, 60, 200))):
        frames.append(os.path.join(d, f"frame_{n}.png"))
        Image.new("RGBA", (64, 48), c + (255,)).save(frames[-1])
    q = json.loads(tool("media_tool.py", "gif", clip, o("clip.gif"), "--max-kb", "300", "--fps", "30"))
    assert q["under_limit"], q
    with Image.open(o("clip.gif")) as g:  # a rate GIF can't store would change the length
        total = 0
        for i in range(g.n_frames):
            g.seek(i)
            total += g.info["duration"]
    assert abs(total - 3000) <= 100, f"3 s clip became {total} ms"
    tool("media_tool.py", "webvideo", clip, o("clip"))
    tool("media_tool.py", "vsheet", clip, o("vsheet.png"))
    tool("media_tool.py", "isheet", o("isheet.png"), *frames)
    tool("media_tool.py", "tilecheck", frames[0], o("tile.png"))
    tool("media_tool.py", "sizes", frames[0], o("sizes.png"))
    tool("media_tool.py", "spritesheet", o("walk.png"), *sorted(frames))  # shell-glob order: 10, 15, 5
    sheet = json.load(open(o("walk.json")))
    assert list(sheet["frames"]) == ["frame_5.png", "frame_10.png", "frame_15.png"], sheet["frames"]
    assert Image.open(o("walk.png")).size == (128, 96)
    for f in ("clip.mp4", "clip.webm", "vsheet.png", "isheet.png", "tile.png", "sizes.png"):
        assert os.path.getsize(o(f)) > 0, f
    art = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    art.paste((200, 50, 50, 255), (2, 2, 12, 12))
    art.putpixel((14, 14), (50, 50, 200, 255))      # a stray pixel
    art.putpixel((0, 8), (50, 200, 50, 128))        # a half-transparent one
    art.resize((64, 64), Image.NEAREST).save(o("pixel.png"))
    q = json.loads(tool("media_tool.py", "pixelcheck", o("pixel.png")))
    assert q["scale"] == 4 and q["size"] == [16, 16] and q["colours"] == 3, q
    assert q["semi_transparent_pixels"] == 1 and q["stray_pixels"] == 2, q

# ---------------------------------------------------------------- blender

IMPORTED = """
import bpy, sys
bpy.ops.mesh.primitive_monkey_add(location=(2, 0, 0))   # plus the startup cube: two meshes
o = bpy.context.object
o.modifiers.new("s", "SUBSURF").levels = 2                # ~15.7k tris
bpy.ops.object.shade_smooth()
img = bpy.data.images.new("T_Test", 2048, 2048); img.generated_type = "UV_GRID"
mat = bpy.data.materials.new("M_Test")
if mat.node_tree is None: mat.use_nodes = True
t = mat.node_tree.nodes.new("ShaderNodeTexImage"); t.image = img
mat.node_tree.links.new(t.outputs[0], mat.node_tree.nodes["Principled BSDF"].inputs[0])
o.data.materials.append(mat)
bpy.ops.export_scene.gltf(filepath=sys.argv[-1], export_apply=True)
"""

RIGGED = """
import bpy, sys
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.mesh.primitive_cylinder_add(depth=2, location=(0, 0, 1)); body = bpy.context.object
bpy.ops.object.armature_add(); rig = bpy.context.object
body.select_set(True)
bpy.ops.object.parent_set(type="ARMATURE_AUTO")
bpy.ops.export_scene.gltf(filepath=sys.argv[-1])
"""

# authored scene: hard edges, metal, glow, glass, a hidden boolean cutter, a curve, own colliders, a moving lid
AUTHORED = """
import sys; sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[-3])
import blender_kit as kit, bpy
kit.reset()
oak, gold = kit.material("Oak", "wood"), kit.material("Gold", "gold")
lamp = kit.material("Lamp", "plastic", color="#FFAA33", emit=4.0)
def plain(name):
    m = bpy.data.materials.new(name)
    if m.node_tree is None: m.use_nodes = True
    return m
glass = plain("Glass")
next(n for n in glass.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Transmission Weight"].default_value = 1
kit.part(kit.box("Aslant", (.2, .5, .1), (0, -.3, .4), (.8, 0, 0)), oak)
for i in range(3):
    kit.part(kit.box(f"Plank{i}", (1, .3, .05), (0, i * .31, .025)), oak)
bar = kit.part(kit.box("Bar", (.2, .2, .2), (0, 0, .2)), gold, bevel=.01)
cutter = kit.box("Cutter", (.1, .5, .1), (0, 0, .2)); cutter.hide_render = True
m = bar.modifiers.new("cut", "BOOLEAN"); m.object, m.operation = cutter, "DIFFERENCE"
kit.part(kit.box("Bulb", (.1, .1, .1), (.3, 0, .2)), lamp)
kit.part(kit.box("Pane", (.3, .02, .3), (-.3, 0, .25)), glass)
bpy.ops.curve.primitive_bezier_circle_add(radius=.2, location=(0, .3, .3))
bpy.context.object.data.bevel_depth = .01
for i in range(2):
    kit.box(f"COL_{i}", (1, .4, .05), (0, i * .5, .025)).hide_render = True
lid = kit.part(kit.box("Lid", (.4, .3, .04), (.3, .5, .3)), oak, bevel=.005)
knob = kit.part(kit.lathe("Knob", [(.02, 0), (.03, .02), (0, .04)], (.3, .5, .32)), gold)
if sys.argv[-1] == "moving":
    knob.parent = lid
    knob.location = (0, 0, .02)
    kit.animate(lid, "rotation_euler", [(1, (0, 0, 0), "SINE", "EASE_IN_OUT"), (15, (1, 0, 0), "BACK", "EASE_OUT"),
                                        (30, (0, 0, 0))], clip="Open-loop")
if sys.argv[-1] == "broken":   # two shaders mixed together can't be baked
    nt = oak.node_tree
    mix, emit = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeEmission")
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    nt.links.new(emit.outputs[0], mix.inputs[1]); nt.links.new(mix.outputs[0], out.inputs[0])
kit.save(sys.argv[-2])
"""

INSPECT = """
import bpy, json, sys
bpy.ops.wm.read_factory_settings(use_empty=True)
path = sys.argv[-1]
(bpy.ops.import_scene.fbx if path.endswith("fbx") else bpy.ops.import_scene.gltf)(filepath=path)
out = {"images": sorted(i.name for i in bpy.data.images if i.size[0]), "normals": {}, "size": {}, "materials": {}}
for o in bpy.context.scene.objects:
    if o.type == "MESH":
        out["normals"][o.name] = len({tuple(round(x, 1) + 0.0 for x in n.vector) for n in o.data.corner_normals})
        out["size"][o.name] = [round(x, 2) for x in o.dimensions]
        out["materials"][o.name] = [s.material.name for s in o.material_slots if s.material]
print("\\nINSPECT" + json.dumps(out))
"""

def glb(path):
    """(parsed JSON, sizes of the embedded images)"""
    data = open(path, "rb").read()
    n = struct.unpack_from("<I", data, 12)[0]
    j, start = json.loads(data[20:20 + n]), 20 + n + 8
    views = [j["bufferViews"][i["bufferView"]] for i in j.get("images", [])]
    return j, [Image.open(io.BytesIO(data[start + v.get("byteOffset", 0):][:v["byteLength"]])).size for v in views]

def blender(d):
    scene = lambda script, *args: run(BLENDER, "-b", "--factory-startup", "--python-exit-code", "1",
                                      "--python-expr", script, "--", *args)
    def finish(src, target, *extra, code=0, tag=""):
        out = os.path.join(d, "3d", target + tag)
        run(BLENDER, "-b", "--factory-startup", "--python", os.path.join(HERE, "blender_finish.py"), "--",
            "--in", src, "--out", out, "--name", "SM_Test", "--target", target, *extra, code=code)
        return out, (json.load(open(os.path.join(out, "qa", "stats.json"))) if code == 0 else None)
    def inspect(path):
        return json.loads(scene(INSPECT, path).split("\nINSPECT")[1].splitlines()[0])
    def authored(kind):
        path = os.path.join(d, kind + ".blend")
        scene(AUTHORED, HERE, path, kind)
        return path

    # generated input: only touched where it is over budget
    src = os.path.join(d, "imported.glb")
    scene(IMPORTED, src)
    out, st = finish(src, "godot", "--max-tex", "512", "--max-tris", "4000", "--collision", "--height", "1", tag="_in")
    assert st["meshes"]["Cube"] == 12 and st["tris_after"] <= 4200 and abs(st["size_m"][2] - 1) < 0.01, st
    assert sum(n.endswith("-convcolonly") for n in st["meshes"]) == 2, st
    assert max(map(max, glb(os.path.join(out, "SM_Test.glb"))[1])) <= 512, "exported textures not downscaled"
    seen = inspect(os.path.join(out, "SM_Test.glb"))
    assert seen["normals"]["Cube"] == 6, ("hard edges were smoothed", seen["normals"])
    for view in ("front_beauty", "close_beauty", "threequarter_clay", "scale_clay"):
        img = Image.open(os.path.join(out, "qa", view + ".png")).convert("L")
        assert ImageStat.Stat(img).stddev[0] > 4 and ImageStat.Stat(img).mean[0] > 25, f"{view}: blank or black"
        assert (np.asarray(img) > 253).mean() < 0.04, f"{view}: overexposed, so pale materials can't be judged"
    print("  imported model ok")

    src = os.path.join(d, "rigged.glb")
    scene(RIGGED, src)
    out, st = finish(src, "unity", "--no-render", tag="_rig")
    assert len(st["meshes"]) == 1 and len(st["armatures"]) == 1, ("extra bone shapes exported?", st)
    print("  rigged model ok")

    # authored and animated: procedural materials must arrive as textures
    out, st = finish(authored("moving"), "godot", "--max-tex", "256", "--collision")
    assert set(st["materials"]) == {"M_SM_Test", "Glass"} and st["baked"]["maps"] == ["BC", "E", "N", "ORM"], st
    assert {n for n in st["meshes"] if "conv" not in n} == {"SM_Test", "Lid"}, st["meshes"]
    assert sum("-convcolonly" in n for n in st["meshes"]) == 2 and st["loop_gap_m"] < 0.001, st
    assert os.path.exists(os.path.join(out, "qa", "anim_08.png"))
    j, sizes = glb(os.path.join(out, "SM_Test.glb"))
    mat = next(m for m in j["materials"] if m["name"] == "M_SM_Test")
    assert {"baseColorTexture", "metallicRoughnessTexture"} <= set(mat["pbrMetallicRoughness"]), mat
    assert {"normalTexture", "occlusionTexture", "emissiveTexture"} <= set(mat), mat
    assert set(sizes) == {(256, 256)} and [a["name"] for a in j["animations"]] == ["Open-loop"], (sizes, j["animations"])
    colour, orm = (pixels(out, "qa", "maps", f"T_SM_Test_{k}.png") for k in ("BC", "ORM"))
    metal = orm[..., 2] > 200
    assert metal.mean() > 0.005 and colour[metal][:, 0].mean() > 120, "metal parts baked black"
    assert colour[..., :3].std() > 10 and orm[..., 1].std() > 5 and orm[..., 0].std() > 3, "baked maps are flat"
    print("  authored, animated model ok")

    out = os.path.join(d, "example")
    log = run(BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "--python",
              os.path.join(HERE, "..", "examples", "chest_build.py"), "--", out)
    assert "loop gap (m): 0.0 | parts: 134" in log, log[-600:]
    _, st = finish(os.path.join(out, "chest.blend"), "godot", "--max-tris", "16000", "--max-tex", "256",
                   "--collision", "--no-render", tag="_chest")
    assert {n for n in st["meshes"] if "conv" not in n} == {"SM_Test", "SM_Test_Lid"}, st["meshes"]
    # worked out by hand from the script's dimensions; a part that jumped would change them
    assert st["tris_before"] == st["tris_after"], st
    assert all(abs(a - b) < 0.01 for a, b in zip(st["size_m"], (0.972, 0.611, 0.641))), st["size_m"]
    print("  worked example ok")

    static = authored("static")
    quick = ("--max-tex", "256", "--no-render")
    out, st = finish(static, "unreal", *quick, "--collision")
    assert {"UCX_SM_Test_00", "UCX_SM_Test_01", "SM_Test"} == set(st["meshes"]), st["meshes"]
    ours, theirs = pixels(out, "textures", "T_SM_Test_N.png"), pixels(out, "qa", "maps", "T_SM_Test_N.png")
    assert np.abs(ours[..., 1] - (255 - theirs[..., 1])).max() <= 2, "Unreal normal map not flipped"
    assert np.abs(ours[..., 0] - theirs[..., 0]).max() <= 1
    seen = inspect(os.path.join(out, "SM_Test.fbx"))
    assert {"T_SM_Test_BC", "T_SM_Test_N"} <= {n.split(".")[0] for n in seen["images"]}, seen["images"]
    assert abs(seen["size"]["SM_Test"][0] - 1) < 0.02, ("wrong scale", seen["size"])
    finish(os.path.join(out, "SM_Test.fbx"), "web", "--no-render", tag="_fbx")  # FBX as input
    print("  unreal ok")

    out, st = finish(static, "godot", *quick, "--height", "1", tag="_size")
    j, _ = glb(os.path.join(out, "SM_Test.glb"))
    spans = [j["accessors"][p["attributes"]["POSITION"]] for m in j["meshes"] for p in m["primitives"]]
    low, high = (min(a["min"][1] for a in spans), max(a["max"][1] for a in spans))  # glTF is Y-up
    assert abs(low) < 0.002 and abs(high - 1) < 0.002, ("not 1 m tall and standing on the ground", low, high)
    print("  size and origin ok")

    out, st = finish(static, "unity", *quick, "--lods", "0.5", "--collision")
    assert {"SM_Test_LOD0", "SM_Test_LOD1"} <= set(st["meshes"]), st["meshes"]
    smooth, orm = pixels(out, "textures", "SM_Test_MetallicSmoothness.png"), pixels(out, "qa", "maps", "T_SM_Test_ORM.png")
    assert np.abs(smooth[..., 3] - (255 - orm[..., 1])).max() <= 2 and np.abs(smooth[..., 0] - orm[..., 2]).max() <= 1
    print("  unity ok")

    out, st = finish(static, "roblox", "--no-render", "--max-tex", "256")
    assert st["hard_limit_ok"] and all(len(m) == 1 for m in inspect(os.path.join(out, "SM_Test.fbx"))["materials"].values())
    assert {f"SM_Test_{k}.png" for k in ("Color", "Normal", "Roughness", "Metalness")} <= set(os.listdir(os.path.join(out, "textures")))
    print("  roblox ok")

    out, _ = finish(static, "web", *quick)
    assert "KHR_draco_mesh_compression" in glb(os.path.join(out, "SM_Test.glb"))[0]["extensionsUsed"]
    out, _ = finish(static, "blender", *quick)
    assert all(os.path.getsize(os.path.join(out, "SM_Test." + e)) > 0 for e in ("blend", "glb"))
    print("  web and blender ok")

    finish(authored("broken"), "godot", *quick, code=2, tag="_broken")  # must fail loudly, not export blank
    print("  unbakeable material is refused ok")

if __name__ == "__main__":
    sys.path.insert(0, HERE)
    parts = {"audio": audio, "synth": synth, "media": media, "blender": blender}
    chosen = sys.argv[1:] or list(parts)
    if set(chosen) - set(parts):
        sys.exit(f"unknown part; choose from {list(parts)}")
    with tempfile.TemporaryDirectory(dir=os.getcwd(), prefix="_selftest_") as d:
        os.makedirs(os.path.join(d, "out"))
        for name in chosen:
            if name == "blender" and not BLENDER:
                print("blender skipped: put blender on PATH or set BLENDER=path/to/blender")
                continue
            parts[name](d)
            print(name, "ok")
