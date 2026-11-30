"""Modelling, material, animation and studio-render helpers for Blender build scripts (4.2+ / 5.x).

  import sys; sys.path.insert(0, r"<skill folder>/scripts"); import blender_kit as kit
  kit.reset()
  oak  = kit.material("Oak", "wood", size=1.0)                  # size = asset size in metres
  iron = kit.material("Iron", "iron", size=1.0)
  kit.part(kit.box("Plank", (1.0, 0.2, 0.04), (0, 0, 0.5)), oak, bevel=0.006)
  kit.studio("work/stage1", beauty=False)                       # quick clay check (seconds)
  kit.studio("work/stage3")                                     # clay + lit beauty renders
  kit.save("source/chest.blend")                                # then blender_finish.py --in ...

Run it headless: blender -b --factory-startup --python build.py
Materials are procedural, so blender_finish.py bakes them to textures on export. Each one is a
single Principled BSDF with colour variation, roughness variation, bump, edge wear and dirt.
"""
import math, os, re
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector

# colliders and extra LODs: exported, but never shown in renders or counted as the asset
HELPER = re.compile(r"^(UCX|UBX|USP|UCP)_|-(conv)?colonly(\.\d+)?$|_Collider(\.\d+)?$|_LOD[1-9]\d*(\.\d+)?$")

def reset(fps=30):
    """Empty scene in metres. Background Blender only, so an open scene is never wiped."""
    if not bpy.app.background:
        raise RuntimeError("Refusing to clear an open interactive scene: run with blender -b.")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = fps

def save(path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(path), compress=True)

def rgb(c):
    """'#RRGGBB' (sRGB, as in any palette) or a linear tuple -> the linear RGBA Blender expects."""
    if not isinstance(c, str):
        return tuple(c)[:3] + (1.0,)
    v = [int(c.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v) + (1.0,)

# ---------------------------------------------------------------- geometry

def _object(name, bm, loc, rot):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); o.location, o.rotation_euler = loc, rot
    bpy.context.scene.collection.objects.link(o)
    return o

def box(name, size, loc=(0, 0, 0), rot=(0, 0, 0)):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    return _object(name, bm, loc, rot)

def cyl(name, radius, height, loc=(0, 0, 0), rot=(0, 0, 0), sides=24, top=None):
    """Cylinder along Z; top=0 makes a cone, any other top radius a tapered cylinder."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=sides, radius1=radius,
                          radius2=radius if top is None else top, depth=height)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    return _object(name, bm, loc, rot)

def lathe(name, profile, loc=(0, 0, 0), rot=(0, 0, 0), sides=32):
    """Spin a [(radius, z), ...] profile around Z: bottles, barrels, columns, wheels, handles."""
    bm = bmesh.new()
    vs = [bm.verts.new((r, 0, z)) for r, z in profile]
    es = [bm.edges.new(p) for p in zip(vs, vs[1:])]
    bmesh.ops.spin(bm, geom=vs + es, cent=(0, 0, 0), axis=(0, 0, 1), angle=2 * math.pi, steps=sides,
                   use_merge=True)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)  # closes the poles
    return _object(name, bm, loc, rot)

def prism(name, outline, depth, loc=(0, 0, 0), rot=(0, 0, 0)):
    """Extrude an [(x, z), ...] outline along Y, centred: blades, brackets, signs, gears."""
    bm = bmesh.new()
    f = bm.faces.new([bm.verts.new((x, -depth / 2, z)) for x, z in outline])
    new = bmesh.ops.extrude_face_region(bm, geom=[f])["geom"]
    bmesh.ops.translate(bm, vec=(0, depth, 0), verts=[g for g in new if isinstance(g, bmesh.types.BMVert)])
    return _object(name, bm, loc, rot)

def sharpen(me, angle=30):
    """Smooth shading with sharp edges wherever faces meet at more than `angle` degrees."""
    bm = bmesh.new(); bm.from_mesh(me)
    for e in bm.edges:
        e.smooth = not (len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(angle))
    for f in bm.faces:
        f.smooth = True
    bm.to_mesh(me); bm.free()

def part(o, mat=None, bevel=0.0, segments=2, angle=30, grain=None, flat=False):
    """Finish one mesh: apply scale, shade it cleanly, set material and grain direction.
    bevel > 0: bevel + weighted normals (hard-surface look). bevel = 0: sharp edges by angle.
    flat=True: faceted low-poly. grain: 'x', 'y' or 'z' (default: the longest side)."""
    o.data.transform(Matrix.Diagonal((*o.scale, 1.0))); o.scale = (1, 1, 1)
    co = np.array([v.co for v in o.data.vertices])
    axis = "xyz".index(grain) if grain else int(np.argmax(np.ptp(co, axis=0)))
    o["grain"] = [0.9 if i == axis else 0.0 for i in range(3)]  # read by the materials below
    o["thin"] = float(np.ptp(co, axis=0).min())                 # keeps edge wear off thin parts' faces
    if flat or bevel > 0:
        for p in o.data.polygons:
            p.use_smooth = not flat
    else:
        sharpen(o.data, angle)
    if bevel > 0:
        m = o.modifiers.new("bevel", "BEVEL")
        m.width, m.segments, m.limit_method, m.angle_limit = bevel, segments, "ANGLE", math.radians(angle)
        if not flat:
            o.modifiers.new("weighted", "WEIGHTED_NORMAL").keep_sharp = True
    if mat:
        o.data.materials.clear(); o.data.materials.append(mat)
    return o

# ---------------------------------------------------------------- materials

BASE = dict(color="#8C8C8C", color2=None, metallic=0.0, rough=0.5, rough_var=0.15, pattern="noise",
            scale=1.0, contrast=0.3, bump=0.0005, edge_wear=0.0, edge_color="#FFFFFF", edge_rough=0.4,
            edge_metal=None, edge_width=0.022, edge_soft=0.7, dirt=0.3, dirt_color="#1C1610", dirt_width=0.06,
            tint_var=0.12, gradient=0.0, emit=0.0)
# widths and bump heights are for a 1 m asset and scale with size=
PRESETS = {
    "wood":          dict(color="#94683F", color2="#4B3019", rough=0.62, rough_var=0.25, pattern="wood", contrast=0.75,
                          bump=0.0022, edge_wear=0.45, edge_color="#CFA26C", edge_rough=0.75, dirt=0.55, tint_var=0.3),
    "painted_wood":  dict(color="#3F6E8C", rough=0.5, pattern="wood", contrast=0.18, bump=0.0012, edge_wear=0.85,
                          edge_soft=0.0, edge_color="#A87B4D", edge_rough=0.8, dirt=0.45),
    "steel":         dict(color="#A9AEB4", metallic=1.0, rough=0.34, rough_var=0.22, pattern="brushed", contrast=0.2,
                          bump=0.0002, edge_wear=0.5, edge_color="#E3E7EA", edge_rough=0.22, dirt=0.4),
    "iron":          dict(color="#6A6D73", color2="#4A4C51", metallic=1.0, rough=0.46, rough_var=0.3, pattern="hammered",
                          contrast=0.5, bump=0.0016, edge_wear=0.7, edge_color="#A4A9B0", edge_rough=0.3, dirt=0.5),
    "painted_metal": dict(color="#B5432E", rough=0.38, pattern="noise", contrast=0.15, bump=0.0003, edge_wear=0.8,
                          edge_soft=0.0, edge_color="#A9AEB4", edge_rough=0.35, edge_metal=1.0, dirt=0.4),
    "gold":          dict(color="#F6CB72", color2="#CF9440", metallic=1.0, rough=0.26, rough_var=0.2, contrast=0.35,
                          bump=0.0003, edge_wear=0.5, edge_color="#FFDF8A", edge_rough=0.15, dirt=0.5,
                          dirt_color="#4A2A0C"),
    "stone":         dict(color="#97938B", color2="#5E5A54", rough=0.86, rough_var=0.15, pattern="stone", contrast=0.8,
                          bump=0.009, edge_wear=0.55, edge_color="#BDB8AE", edge_rough=0.9, dirt=0.6),
    "plastic":       dict(color="#D9552B", rough=0.42, rough_var=0.1, pattern="none", contrast=0.05, bump=0.0,
                          edge_wear=0.12, edge_color="#F2A98D", dirt=0.12, tint_var=0.04),
    "rubber":        dict(color="#222326", rough=0.85, contrast=0.2, dirt=0.35, dirt_color="#5A5145", tint_var=0.05),
    "leather":       dict(color="#74452A", color2="#3B2012", rough=0.55, rough_var=0.25, pattern="leather", contrast=0.6,
                          bump=0.0012, edge_wear=0.5, edge_color="#A97852", edge_rough=0.5, dirt=0.4),
    "fabric":        dict(color="#7A2E3A", color2="#4A1822", rough=0.92, pattern="weave", contrast=0.5, bump=0.0008,
                          dirt=0.3),
    "ceramic":       dict(color="#E9E4D8", rough=0.14, rough_var=0.08, pattern="none", contrast=0.05, bump=0.0,
                          dirt=0.15, tint_var=0.04),
}

def _set(sock, v):
    if isinstance(v, bpy.types.NodeSocket):
        sock.id_data.links.new(v, sock)
    else:
        sock.default_value = v

def _node(nt, kind, *inputs, **kw):
    """Add a shader node. Positional args and names set inputs; _names set node properties."""
    n = nt.nodes.new("ShaderNode" + kind)
    for k, v in kw.items():
        if k[0] == "_":
            setattr(n, k[1:], v)
    for i, v in enumerate(inputs):
        _set(n.inputs[i], v)
    for k, v in kw.items():
        if k[0] != "_":
            _set(next(s for s in n.inputs if k in (s.identifier, s.name)), v)
    return n

def material(name, preset="plastic", size=1.0, style="realistic", **over):
    """Layered procedural PBR material.

    preset: see PRESETS. size: the asset's overall size in metres (scales pattern and wear).
    style='stylized': calmer surface, softer bump, darker toward the bottom (hand-painted feel).
    Override any key of BASE, e.g. color='#2F6B4F', edge_wear=0.2, pattern='stone', emit=3."""
    bad = set(over) - set(BASE)
    if bad or preset not in PRESETS:
        raise ValueError(f"unknown {sorted(bad) or preset}; presets: {list(PRESETS)}; options: {list(BASE)}")
    p = {**BASE, **PRESETS[preset]}
    breakup = 0.9  # how ragged the wear and dirt borders are
    if style == "stylized":
        p.update(contrast=p["contrast"] * 0.45, bump=p["bump"] * 0.5, rough_var=p["rough_var"] * 0.5,
                 dirt=p["dirt"] * 0.6, gradient=0.5)
        breakup = 0.25
    p.update(over)
    color = rgb(p["color"])
    # a darker, slightly cooler version of the main colour unless one is given
    color2 = rgb(p["color2"]) if p["color2"] else tuple(c * f for c, f in zip(color, (0.5, 0.5, 0.58))) + (1.0,)

    mat = bpy.data.materials.new(name)
    if mat.node_tree is None:
        mat.use_nodes = True  # Blender 4.x; 5.x always has nodes
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    k = p["scale"] / size
    M = lambda op, a, b=0.0, clamp=False: _node(nt, "Math", a, b, _operation=op, _use_clamp=clamp).outputs[0]
    V = lambda op, a, b: _node(nt, "VectorMath", a, b, _operation=op).outputs[0]
    R = lambda v, lo, hi, a=0.0, b=1.0: _node(nt, "MapRange", v, lo, hi, a, b).outputs[0]  # clamped
    mix = lambda f, a, b, blend="MIX": _node(nt, "Mix", _data_type="RGBA", _blend_type=blend, Factor_Float=f,
                                             A_Color=a, B_Color=b).outputs[2]
    noise = lambda vec, s, detail=4.0, rough=0.55: _node(nt, "TexNoise", Vector=vec, Scale=s * k, Detail=detail,
                                                         Roughness=rough).outputs[0]
    def voronoi(vec, s, feature):
        return _node(nt, "TexVoronoi", _feature=feature, Vector=vec, Scale=s * k).outputs["Distance"]
    def bands(vec, s, direction, **kw):
        return _node(nt, "TexWave", _bands_direction=direction, Vector=vec, Scale=s * k, **kw).outputs[1]

    # object-space coordinates, shifted per part so no two planks share the same grain
    tc = _node(nt, "TexCoord")
    rand = _node(nt, "ObjectInfo").outputs["Random"]
    grain = _node(nt, "Attribute", _attribute_type="OBJECT", _attribute_name="grain").outputs["Vector"]
    squash = V("SUBTRACT", (1.0, 1.0, 1.0), grain)  # (1,1,1) when the part has no grain set
    P = V("ADD", tc.outputs["Object"], M("MULTIPLY", rand, 57.0 * size))
    G = V("MULTIPLY", P, squash)

    pat = p["pattern"]
    if pat == "wood":
        rings = bands(G, 7.0, "DIAGONAL", Distortion=5.0, Detail=2.0, _wave_profile="SAW")
        h = M("ADD", M("MULTIPLY", rings, 0.35), M("MULTIPLY", noise(G, 60.0, 6.0, 0.68), 0.65))
    elif pat == "brushed":
        h = noise(V("MULTIPLY", G, squash), 150.0, 3.0)
    elif pat == "hammered":
        h = R(voronoi(P, 32.0, "SMOOTH_F1"), 0.1, 0.75)
    elif pat == "stone":
        warped = V("ADD", P, M("MULTIPLY", noise(P, 5.0), 0.25 * size))
        cracks = R(voronoi(warped, 3.0, "DISTANCE_TO_EDGE"), 0.0, 0.035, 0.25, 1.0)
        h = M("MULTIPLY", noise(P, 6.0, 9.0, 0.62), cracks)
    elif pat == "leather":
        h = R(voronoi(P, 70.0, "DISTANCE_TO_EDGE"), 0.0, 0.14)
    elif pat == "weave":
        h = M("DIVIDE", M("ADD", M("ADD", bands(P, 30.0, "X"), bands(P, 30.0, "Y")), bands(P, 30.0, "Z")), 3.0)
    elif pat == "noise":
        h = noise(P, 9.0, 6.0)
    else:
        h = noise(P, 120.0, 2.0)
    large = noise(P, 1.7, 2.0)  # slow variation, so big flat areas are never one dead value

    # colour: pattern, then per-part and large-scale variation, then an optional bottom gradient
    col = mix(M("SUBTRACT", 1.0, M("MULTIPLY", R(h, 0.7, 0.3), p["contrast"])), color2, color)
    value = M("ADD", M("MULTIPLY", M("SUBTRACT", rand, 0.5), p["tint_var"]),
              M("MULTIPLY", M("SUBTRACT", large, 0.5), p["tint_var"] * 1.5))
    col = _node(nt, "HueSaturation", Color=col, Value=M("ADD", value, 1.0),
                Hue=M("ADD", M("MULTIPLY", M("SUBTRACT", rand, 0.5), p["tint_var"] * 0.03), 0.5)).outputs[0]
    if p["gradient"]:
        z = _node(nt, "SeparateXYZ", tc.outputs["Generated"]).outputs[2]
        col = mix(R(z, 0.0, 0.8, p["gradient"], 0.0), col, (0.42, 0.36, 0.55, 1.0), "MULTIPLY")
    rough = M("ADD", M("MULTIPLY", M("SUBTRACT", M("ADD", h, large), 1.0), p["rough_var"]), p["rough"])
    metal, height = p["metallic"], h
    ragged = M("MULTIPLY", M("SUBTRACT", noise(P, 14.0, 6.0, 0.6), 0.5), breakup)

    if p["dirt"]:  # crevices: outside occlusion finds where parts meet
        ao = _node(nt, "AmbientOcclusion", Distance=p["dirt_width"] * size, _samples=6).outputs["AO"]
        d = M("MULTIPLY", R(M("ADD", M("SUBTRACT", 1.0, ao), ragged), 0.15, 0.75), p["dirt"])
        col = mix(d, col, rgb(p["dirt_color"]))
        rough = M("ADD", rough, M("MULTIPLY", d, 0.25))
        if p["metallic"]:
            metal = M("MULTIPLY", M("SUBTRACT", 1.0, M("MULTIPLY", d, 0.8)), metal)
    if p["edge_wear"]:  # convex edges: inside occlusion only darkens near outer edges, never in corners
        # rays must not reach a thin part's far side, or its whole face would count as an edge
        thin = _node(nt, "Attribute", _attribute_type="OBJECT", _attribute_name="thin").outputs[2]
        reach = M("ADD", M("MULTIPLY", thin, 0.45), M("LESS_THAN", thin, 1e-6))
        ai = _node(nt, "AmbientOcclusion", Distance=M("MINIMUM", reach, p["edge_width"] * size), _samples=6,
                   _inside=True, _only_local=True).outputs["AO"]
        patchy = R(noise(P, 4.0, 3.0), 0.4, 0.6, 1.0 - breakup * 0.85, 1.0)  # chips cluster; they don't outline edges
        near = M("MULTIPLY", R(M("SUBTRACT", 1.0, ai), 0.02, 0.32), patchy)
        half = 0.1 + 0.25 * p["edge_soft"]
        e = M("MULTIPLY", R(M("ADD", near, ragged), 0.48 - half, 0.48 + half), p["edge_wear"])
        col = mix(e, col, rgb(p["edge_color"]))
        rough = R(e, 0.0, 1.0, rough, p["edge_rough"])
        if p["edge_metal"] is not None:
            metal = R(e, 0.0, 1.0, metal, p["edge_metal"])
        height = M("SUBTRACT", h, M("MULTIPLY", e, 0.5))  # worn spots sit slightly lower

    _set(bsdf.inputs["Base Color"], col)
    _set(bsdf.inputs["Metallic"], metal)
    _set(bsdf.inputs["Roughness"], M("MAXIMUM", M("MINIMUM", rough, 1.0), 0.04))
    rounded = _node(nt, "Bevel", Radius=0.003 * size, _samples=4).outputs[0]  # tiny rounded edges, no extra tris
    if p["bump"]:
        _set(bsdf.inputs["Normal"], _node(nt, "Bump", Strength=1.0, Distance=p["bump"] * size, Height=height,
                                          Normal=rounded).outputs[0])
    else:
        _set(bsdf.inputs["Normal"], rounded)
    if p["emit"]:
        _set(bsdf.inputs["Emission Color"], color)
        _set(bsdf.inputs["Emission Strength"], p["emit"])
    mat.diffuse_color = color  # viewport and fallback colour
    return mat

# ---------------------------------------------------------------- animation

def pivot(name, loc=(0, 0, 0)):
    """An empty to rotate parts around: put it exactly on the real hinge or axle."""
    e = bpy.data.objects.new(name, None); e.location = loc
    bpy.context.scene.collection.objects.link(e)
    return e

def attach(o, parent):
    """Make `o` follow `parent` without moving it now."""
    bpy.context.view_layer.update()  # or the parent's position is still stale and the part jumps
    o.parent, o.matrix_parent_inverse = parent, parent.matrix_world.inverted()

def fcurves(o):
    act = o.animation_data.action
    if hasattr(act, "fcurves"):
        return act.fcurves                                      # up to Blender 4.x
    return act.layers[0].strips[0].channelbag(o.animation_data.action_slot).fcurves

def animate(o, path, keys, clip):
    """Keyframe o.<path>. keys: [(frame, value[, interpolation[, easing]]), ...]; the easing runs
    from that key to the next: 'SINE' (soft), 'BACK' (overshoot), 'BOUNCE', 'CUBIC', 'LINEAR',
    'CONSTANT' with 'EASE_IN', 'EASE_OUT' or 'EASE_IN_OUT'. Objects that share a clip name
    export as one animation (Blender 4.4+). End a clip name in '-loop' to make Godot loop it."""
    keys = sorted(keys, key=lambda k: k[0])
    ad = o.animation_data or o.animation_data_create()
    slots = hasattr(ad, "action_slot")
    name = clip if slots else f"{clip}_{o.name}"
    if ad.action is None or ad.action.name != name:
        act = bpy.data.actions.get(name) or bpy.data.actions.new(name)
        ad.action = act
        if slots:  # each object needs its own slot, or they would all share one motion
            ad.action_slot = (next((s for s in act.slots if s.name_display == o.name), None)
                              or act.slots.new("OBJECT", o.name))
    for k in keys:
        setattr(o, path, k[1]); o.keyframe_insert(path, frame=k[0])
    for fc in fcurves(o):
        if fc.data_path == path:
            for pt in fc.keyframe_points:
                k = next((k for k in keys if abs(k[0] - pt.co.x) < 0.01), ())
                pt.interpolation = k[2] if len(k) > 2 else "BEZIER"
                pt.easing = k[3] if len(k) > 3 else "AUTO"
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = min(sc.frame_start, int(keys[0][0])), int(keys[-1][0])
    sc.frame_set(sc.frame_start)

def points(objs):
    """World positions of every visible vertex, modifiers and animation included."""
    bpy.context.view_layer.update()  # new or moved objects have stale world positions until this runs
    dg, out = bpy.context.evaluated_depsgraph_get(), []
    for o in objs:
        e = o.evaluated_get(dg); me = e.to_mesh()
        a = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", a)
        w = np.array(e.matrix_world)
        out.append(a.reshape(-1, 3) @ w[:3, :3].T + w[:3, 3]); e.to_mesh_clear()
    return np.concatenate(out)

def loop_gap(first, last):
    """Largest vertex distance in metres between two frames: about 0 means a seamless loop."""
    def at(frame):
        bpy.context.scene.frame_set(frame)
        return points(shown())
    return float(np.linalg.norm(at(first) - at(last), axis=1).max())

# ---------------------------------------------------------------- studio renders

def cycles(samples):
    """Switch to Cycles, on the graphics card when there is one (ASSET_CPU=1 forces the CPU)."""
    sc = bpy.context.scene
    sc.render.engine, sc.cycles.samples, sc.cycles.device = "CYCLES", samples, "CPU"
    sc.cycles.use_denoising, sc.cycles.adaptive_threshold = True, 0.03
    if os.environ.get("ASSET_CPU"):
        return
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
        try:
            prefs.compute_device_type = kind
        except TypeError:
            continue
        prefs.get_devices()
        if any(d.type == kind for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type == kind
            sc.cycles.device = "GPU"
            return

def shown():
    return [o for o in bpy.context.scene.objects
            if o.type == "MESH" and not o.hide_render and not HELPER.search(o.name)]

def bounds(objs):
    """Lowest and highest corner. Measured on the vertices, because the bounding box of a rotated
    object is bigger than the object, which would throw off its scale, origin and framing."""
    pts = points(objs)
    return Vector(pts.min(0)), Vector(pts.max(0))

def studio(out, beauty=True, clay=True, frames=0, turn=0, res=640, samples=48):
    """Render QA images of the scene into `out`, then put the scene back as it was.

    *_clay.png    form and proportions from 4 sides; scale_clay.png adds a 1.8 m reference bar
    *_beauty.png  real materials under studio lights (Cycles): front, back and a close-up;
                  pass beauty=("front",) to render only some of them, or beauty=("icon",)
                  for one shot on a transparent background
    anim_NN.png   `frames` evenly spaced animation frames
    turn_NNNN.png `turn` frames of one full, seamless turntable rotation
    res is a square size or (width, height); the model always fits."""
    sc, objs = bpy.context.scene, shown()
    if not objs:
        raise RuntimeError("nothing to render: no visible meshes")
    os.makedirs(out, exist_ok=True)
    start, made = sc.frame_current, []
    hidden = [(o, o.hide_render) for o in sc.objects if o not in objs]
    r, vs, img = sc.render, sc.view_settings, sc.render.image_settings
    keep = [(sc, "camera"), (sc, "world"), (vs, "view_transform"), (img, "media_type"), (img, "file_format"),
            (img, "color_mode")] + [(r, k) for k in ("engine", "resolution_x", "resolution_y", "resolution_percentage",
                                                     "filepath", "film_transparent")]
    old = [(o, k, getattr(o, k)) for o, k in keep if hasattr(o, k)]
    wide, high = (res, res) if isinstance(res, int) else res
    def add(name, data):
        o = bpy.data.objects.new(name, data); sc.collection.objects.link(o); made.append(o)
        return o
    def aim(o, loc, target):
        o.location = loc
        o.rotation_euler = (target - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    def shoot(name):
        r.filepath = os.path.join(os.path.abspath(out), name + ".png")
        bpy.ops.render.render(write_still=True)
    try:
        for o, _ in hidden:
            o.hide_render = True
        times = [round(sc.frame_start + (sc.frame_end - sc.frame_start) * i / max(frames - 1, 1))
                 for i in range(frames)]
        lo, hi = bounds(objs)
        c, rad = (lo + hi) / 2, max((hi - lo).length / 2, 1e-4)
        r.resolution_x, r.resolution_y, r.resolution_percentage = wide, high, 100
        r.film_transparent = False
        if hasattr(img, "media_type"):
            img.media_type = "IMAGE"  # Blender 5: a scene set up for video can't write PNGs otherwise
        img.file_format, img.color_mode = "PNG", "RGBA"
        vs.view_transform = "Standard"  # AgX and PBR Neutral shift colours; QA needs the real ones
        cam = add("qa_cam", bpy.data.cameras.new("qa_cam")); sc.camera = cam
        cam.data.clip_start, cam.data.clip_end = rad * 0.01, rad * 200 + 100
        # measure the field of view on the shorter side, so wide or tall images don't crop the model
        cam.data.sensor_width = cam.data.sensor_height = 36
        cam.data.sensor_fit = "VERTICAL" if wide > high else "HORIZONTAL"

        lights = []  # key, fill and rim, placed relative to the camera in every shot
        for name, pos, watts, width in (("key", (-1.5, -2.2, 1.9), 105, 1.3), ("fill", (2.2, -1.6, 0.9), 66, 2.6),
                                        ("rim", (0.9, 2.3, 2.0), 70, 1.0)):
            li = add("qa_" + name, bpy.data.lights.new("qa_" + name, "AREA"))
            li.data.energy, li.data.size = watts * rad * rad, width * rad
            lights.append((li, Vector(pos) * rad * 1.35))
        world = bpy.data.worlds.new("qa_world"); sc.world = world
        if world.node_tree is None:
            world.use_nodes = True
        wt = world.node_tree
        bg = next((n for n in wt.nodes if n.type == "BACKGROUND"), None)
        if bg is None:
            bg, wo = wt.nodes.new("ShaderNodeBackground"), wt.nodes.new("ShaderNodeOutputWorld")
            wt.links.new(bg.outputs[0], wo.inputs[0])
        up = _node(wt, "SeparateXYZ", _node(wt, "TexCoord").outputs["Generated"]).outputs[2]
        _set(bg.inputs["Color"], _node(wt, "MapRange", up, -0.5, 0.9, 0.18, 0.8).outputs[0])  # metals need a gradient
        bg.inputs["Strength"].default_value = 0.8

        def view(direction, dist=1.0, target=c):
            d = Vector(direction).normalized()
            turn = Matrix.Rotation(math.atan2(d.y, d.x) + math.pi / 2, 3, "Z")
            for li, pos in lights:
                aim(li, c + turn @ pos, c)
            aim(cam, target + d * dist, target)

        if clay:
            bar = add("qa_bar", bpy.data.meshes.new("qa_bar"))
            bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bm.to_mesh(bar.data); bm.free()
            bar.scale, bar.location = (0.2, 0.2, 1.8), (hi.x + 0.3, c.y, lo.z + 0.9)
            bar.hide_render = True
            cam.data.type, override = "ORTHO", None
            def clay_views():
                cam.data.ortho_scale = rad * 2.1
                for name, d in (("front", (0, -1, .2)), ("right", (1, 0, .2)), ("back", (0, 1, .2)),
                                ("threequarter", (-1, -1, .7))):
                    view(d, rad * 6)
                    shoot(name + "_clay")
                if rad > 0.1:  # next to a coin, a 1.8 m bar tells you nothing
                    bar.hide_render = False
                    blo, bhi = bounds(objs + [bar])
                    span = (bhi - blo).length
                    cam.data.ortho_scale = span * 1.05
                    view((0, -1, .1), span * 3, (blo + bhi) / 2)
                    shoot("scale_clay")
                    bar.hide_render = True
            try:
                r.engine = "BLENDER_WORKBENCH"
                sh = sc.display.shading
                sh.light, sh.color_type, sh.show_cavity = "STUDIO", "SINGLE", True
                clay_views()
            except RuntimeError:  # no GPU context for Workbench: Cycles with a plain override
                cycles(16)
                override = bpy.data.materials.new("qa_clay")
                sc.view_layers[0].material_override = override
                clay_views()
            finally:
                sc.view_layers[0].material_override = None
                if override:
                    bpy.data.materials.remove(override)
                bar.hide_render = True
        cam.data.type, cam.data.lens = "PERSP", 70
        far = rad / math.sin(math.atan(18 / 70)) * 1.02
        hero = (0.6, -1.0, 0.45)
        if frames:
            try:
                r.engine = "BLENDER_WORKBENCH"
                sc.display.shading.light, sc.display.shading.color_type = "STUDIO", "TEXTURE"
            except (RuntimeError, TypeError):
                cycles(16)
            alo, ahi = lo, hi  # frame the whole motion, not just the first pose
            for f in times:
                sc.frame_set(f)
                a, b = bounds(objs)
                alo, ahi = Vector(map(min, alo, a)), Vector(map(max, ahi, b))
            view(hero, far * (ahi - alo).length / (2 * rad), (alo + ahi) / 2)
            for i, f in enumerate(times):
                sc.frame_set(f)
                shoot(f"anim_{i + 1:02d}")
            sc.frame_set(start)
        if beauty or turn:
            floor = add("qa_floor", bpy.data.meshes.new("qa_floor"))
            bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=rad * 60)
            bm.to_mesh(floor.data); bm.free()
            floor.location = (c.x, c.y, lo.z - rad * 0.001)
            fm = bpy.data.materials.new("qa_floor")
            if fm.node_tree is None:
                fm.use_nodes = True
            fb = next(n for n in fm.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            fb.inputs["Base Color"].default_value, fb.inputs["Roughness"].default_value = (.16, .165, .175, 1), 0.8
            floor.data.materials.append(fm)
            cycles(samples)
            wanted = ("front", "back", "close") if beauty is True else beauty or ()
            for name, d, dist, target in (
                    ("front", hero, far, c), ("back", (-0.6, 1.0, 0.45), far, c), ("icon", hero, far * 0.97, c),
                    ("close", hero, far * 0.42, c + Vector((0, 0, (hi.z - lo.z) * 0.12)))):
                if name in wanted:
                    floor.hide_render = r.film_transparent = name == "icon"
                    view(d, dist, target)
                    shoot(name + "_beauty")
            floor.hide_render = r.film_transparent = False
            for i in range(turn):  # the lights travel with the camera, so it looks like the model turns
                view(Matrix.Rotation(2 * math.pi * i / turn, 3, "Z") @ Vector(hero), far)
                shoot(f"turn_{i + 1:04d}")
    finally:
        for o in made:
            bpy.data.objects.remove(o)
        for o, was in hidden:
            o.hide_render = was
        for o, k, v in old:
            setattr(o, k, v)
        sc.frame_set(start)
