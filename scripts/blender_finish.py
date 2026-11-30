"""Clean, budget, bake, scale, export and QA-render one 3D asset for a target engine.

Run headless so the user's open scene is never touched:
  blender -b --factory-startup --python blender_finish.py -- \
      --in source/chest.blend --out export/unity --name SM_Chest --target unity \
      [--height 1.2] [--max-tris 8000] [--max-tex 2048] [--lods 0.5,0.25] [--collision]
      [--keep-parts] [--no-clean] [--no-render]

--in takes .blend (authored: modifiers are applied, procedural materials are baked to textures,
parts are joined into one mesh per moving part unless --keep-parts, and objects hidden from
render are dropped) or .glb/.gltf/.fbx/.obj (generated: geometry is left as
it is unless it is over budget). The input file is never modified.

Writes to <out>: the engine files; for FBX targets also textures/ (the full PBR set in the
engine's own packing, because FBX only carries part of it); and qa/ with *_beauty.png,
*_clay.png (1.8 m reference bar), anim_NN.png for animated assets, maps/ and stats.json.
The QA renders show the exported data read back in, so anything lost on export is visible.

--collision adds your own collider shapes, if the .blend has meshes named COL_* (each becomes
one convex hull; use several for hollow or concave assets), or else one hull per mesh, named for the engine's importer (Unreal UCX_,
Godot -convcolonly, others *_Collider; Roblox sets collision in Studio instead).
--no-clean skips welding imported meshes before they are decimated.
Exit code 2: a hard limit is still exceeded, or a material can't be baked. 1: any other error.
Tested with Blender 5.3; written for 4.2 and later.
"""
import argparse, json, math, os, sys, traceback, zlib
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector

sys.dont_write_bytecode = True  # no __pycache__ inside the skill folder
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blender_kit as kit

TARGETS = {  # formats + hard limits; soft budgets come from the caller (--max-tris)
    "blender": {"formats": ["blend", "glb"]},
    "roblox": {"formats": ["fbx"], "hard_tris_per_mesh": 20000, "max_tex": 1024, "split_materials": True},
    "unity": {"formats": ["fbx"]},
    "unreal": {"formats": ["fbx"]},
    "godot": {"formats": ["glb"]},
    "web": {"formats": ["glb_draco"], "max_tex": 2048},
}
KEEP_TRIS = 300  # meshes smaller than this are never decimated (budget or LODs): it only wrecks them
ATLAS = "asset_atlas"
SCENE = lambda: bpy.context.scene
MESHES = lambda: [o for o in SCENE().objects if o.type == "MESH"]
TRIS = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)

def activate(o):
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = o
    o.select_set(True)

# ---------------------------------------------------------------- load

def import_any(path):
    ext = os.path.splitext(path)[1].lower()
    if ext in (".glb", ".gltf"):
        # without this, rigs bring in an icosphere that would be exported as part of the asset
        known = bpy.ops.import_scene.gltf.get_rna_type().properties
        bpy.ops.import_scene.gltf(filepath=path, **({"disable_bone_shape": True} if "disable_bone_shape" in known else {}))
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=path)
    elif ext == ".obj":
        bpy.ops.wm.obj_import(filepath=path)
    else:
        raise SystemExit(f"unsupported input format: {ext}")

def realize(warn):
    """Authored scene: turn what you see into plain meshes. Objects hidden from render or in
    excluded collections are helpers (boolean cutters, guides): used, then dropped.
    Returns the corner points of any COL_* collider meshes."""
    layer = bpy.context.view_layer
    layer.update()
    colliders = []
    for o in [o for o in MESHES() if o.name.startswith("COL_")]:
        colliders.append([o.matrix_world @ v.co for v in o.data.vertices])
        bpy.data.objects.remove(o)
    helper = lambda o: o.hide_render or o.name not in layer.objects
    for o in SCENE().objects:
        if o.type == "EMPTY" and o.instance_type != "NONE":
            warn.append(f"{o.name}: collection instance not exported; make it real in the build script")
        if not helper(o):
            o.hide_viewport = o.hide_select = False
            o.hide_set(False)
    done = {}
    for o in MESHES():  # evaluate everything first: cutters and targets must still exist
        rig = [m for m in o.modifiers if m.type == "ARMATURE"]
        if helper(o):
            continue
        if len(o.modifiers) == len(rig):
            if o.data.users > 1:
                o.data = o.data.copy()
            continue
        if o.data.shape_keys:
            warn.append(f"{o.name}: has shape keys, so its modifiers were not applied")
            continue
        shown = [(m, m.show_viewport) for m in rig]
        for m, _ in shown:
            m.show_viewport = False
        dg = bpy.context.evaluated_depsgraph_get()
        done[o] = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        for m, was in shown:
            m.show_viewport = was
    for o, me in done.items():
        for m in [m for m in o.modifiers if m.type != "ARMATURE"]:
            o.modifiers.remove(m)
        o.data = me
    for o in [o for o in SCENE().objects if o.type in ("CURVE", "SURFACE", "FONT", "META") and not helper(o)]:
        activate(o)
        bpy.ops.object.convert(target="MESH")
    for o in [o for o in SCENE().objects if helper(o) and o.type != "ARMATURE"]:
        bpy.data.objects.remove(o)
    return colliders

# ---------------------------------------------------------------- geometry

def decimate(o, target, warn, weld=False):
    """Collapse to `target` tris. Meshes already within it are not touched at all, so their
    normals and hard edges survive exactly as made."""
    if TRIS(o) <= target:
        return
    if o.data.shape_keys:
        warn.append(f"{o.name}: has shape keys, not decimated ({TRIS(o)} tris)")
        return
    faceted = sum(not p.use_smooth for p in o.data.polygons) > 0.9 * len(o.data.polygons)
    if weld:  # importers split vertices at UV seams and hard edges, which makes decimation tear
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
        bm.to_mesh(o.data); bm.free()
    activate(o)
    for _ in range(2):  # collapse can overshoot; one corrective pass
        t = TRIS(o)
        if t <= target:
            break
        m = o.modifiers.new("budget", "DECIMATE")
        m.ratio = max(0.001, target / t * 0.98)
        bpy.ops.object.modifier_move_to_index(modifier=m.name, index=0)
        bpy.ops.object.modifier_apply(modifier=m.name)
    if o.data.has_custom_normals:  # they describe faces that no longer exist
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
    if not faceted:  # flat-shaded (low-poly) styles stay flat
        kit.sharpen(o.data, 50)
        m = o.modifiers.new("weighted", "WEIGHTED_NORMAL"); m.keep_sharp = True
        bpy.ops.object.modifier_move_to_index(modifier=m.name, index=0)
        bpy.ops.object.modifier_apply(modifier=m.name)

def reparent(o, parent):
    """Change parent without moving the object, even while it is animated."""
    old = o.parent.matrix_world @ o.matrix_parent_inverse if o.parent else Matrix()
    o.parent = parent
    o.matrix_parent_inverse = parent.matrix_world.inverted() @ old if parent else Matrix()
    if not parent:
        o.matrix_basis = old @ o.matrix_basis

def join_parts(name):
    """Join everything that moves together: one draw call per moving part, not one per plank."""
    def mover(o):  # the nearest animated object at or above this one
        while o and not (o.animation_data and (o.animation_data.action or o.animation_data.nla_tracks)):
            o = o.parent
        return o
    groups = {}
    for o in MESHES():
        if not (o.data.shape_keys or o.parent_type != "OBJECT" or any(m.type == "ARMATURE" for m in o.modifiers)):
            groups.setdefault(mover(o), []).append(o)
    for owner, objs in groups.items():
        target = owner if owner in objs else objs[0]
        others = [o for o in objs if o != target]
        for child in [c for c in SCENE().objects if c.parent in others and c not in objs]:
            reparent(child, target)
        if target != owner:
            reparent(target, owner)
            target.name = f"{name}_{owner.name}" if owner else name
        if others:
            activate(target)
            for o in others:
                o.select_set(True)
            bpy.ops.object.join()
    for o in [o for o in SCENE().objects if o.type == "EMPTY" and not o.children and not mover(o)]:
        bpy.data.objects.remove(o)

def split_by_material(o):
    if len(o.material_slots) > 1:
        activate(o)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.separate(type="MATERIAL")
        bpy.ops.object.mode_set(mode="OBJECT")

def normalize_transform(height, warn):
    """Scale to height (m), put bottom-centre at the origin, apply transforms; returns the move.
    Skipped for rigged/animated assets: applying scale there breaks animation."""
    if any(o.type == "ARMATURE" for o in SCENE().objects) or bpy.data.actions:
        warn.append("rigged/animated: scale and origin left as made, so build it at real size")
        return Matrix()
    roots = [o for o in SCENE().objects if o.parent is None]
    lo, hi = kit.bounds(MESHES())
    s = height / max(hi.z - lo.z, 1e-6) if height else 1.0
    if height:
        for r in roots:
            r.matrix_world = Matrix.Scale(s, 4) @ r.matrix_world
        lo, hi = kit.bounds(MESHES())
    shift = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
    for r in roots:
        r.matrix_world = Matrix.Translation(-shift) @ r.matrix_world
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.make_single_user(object=True, obdata=True)  # shared meshes can't be applied
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return Matrix.Translation(-shift) @ Matrix.Scale(s, 4)

COLLIDER = {"unreal": "UCX_{}_00", "godot": "{}-convcolonly"}  # importer naming; others: {}_Collider

def add_collision(target, meshes, custom, warn):
    """Convex hulls from the custom collider points, or one per mesh. Engines re-hull on import."""
    if target == "roblox":
        warn.append("roblox: set MeshPart.CollisionFidelity (Hull) in Studio; FBX collision is ignored")
        return
    pattern = COLLIDER.get(target, "{}_Collider")
    main = max(meshes, key=TRIS).name  # Unreal matches colliders to a render mesh by name
    hulls = ([(pattern.replace("_00", f"_{i:02d}").format(main if target == "unreal" else f"{main}{i}"), pts)
              for i, pts in enumerate(custom)]
             or [(pattern.format(o.name), [o.matrix_world @ v.co for v in o.data.vertices]) for o in meshes])
    for label, points in hulls:
        bm = bmesh.new()
        for co in points:
            bm.verts.new(co)
        bmesh.ops.convex_hull(bm, input=bm.verts)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
        c = bpy.data.objects.new(label, bpy.data.meshes.new("hull"))
        bm.to_mesh(c.data); bm.free()
        SCENE().collection.objects.link(c)
        decimate(c, 250, warn)

def make_lods(ratios, meshes):
    """Unity builds a LOD Group automatically from meshes named *_LOD0, *_LOD1, ..."""
    for o in meshes:
        base, t = o.name, TRIS(o)
        o.name = base + "_LOD0"
        for i, r in enumerate(ratios, 1):
            c = o.copy(); c.data = o.data.copy(); c.name = f"{base}_LOD{i}"
            for col in o.users_collection:
                col.objects.link(c)
            if t >= KEEP_TRIS:
                decimate(c, int(t * r), [])

def texel_density():
    """Average texture pixels per metre of surface (0 when nothing is textured)."""
    px = max((max(i.size) for i in bpy.data.images if i.type == "IMAGE"), default=0)
    uv_area = area = 0.0
    for o in kit.shown():
        if o.data.uv_layers:
            o.data.calc_loop_triangles()
            uv = o.data.uv_layers.active.data
            for t in o.data.loop_triangles:
                a, b, c = (uv[i].uv for i in t.loops)
                uv_area += abs((b - a).cross(c - a)) / 2
                area += t.area
    return round(px * math.sqrt(uv_area / area)) if area else 0

# ---------------------------------------------------------------- materials

# nodes the exporters understand as they are; anything else reaching the output gets baked
PLAIN = {"OUTPUT_MATERIAL", "BSDF_PRINCIPLED", "TEX_IMAGE", "NORMAL_MAP", "UVMAP", "SEPARATE_COLOR",
         "RGB", "VALUE"}

def source(sock):
    """The output socket feeding `sock` (through reroutes), or None when it is a plain value."""
    while sock.is_linked:
        frm = sock.links[0].from_socket
        if frm.node.type != "REROUTE":
            return frm
        sock = frm.node.inputs[0]
    return None

def output(mat):
    nt = mat.node_tree
    return nt and (nt.get_output_node("CYCLES") or nt.get_output_node("ALL"))

def principled(mat):
    out = mat and output(mat)
    src = out and source(out.inputs["Surface"])
    return src.node if src and src.node.type == "BSDF_PRINCIPLED" else None

def needs_bake(mat):
    out = mat and output(mat)
    todo, seen = [out] if out else [], set()
    while todo:
        n = todo.pop()
        if n.name in seen:
            continue
        seen.add(n.name)
        if n.type not in PLAIN:
            return True
        todo += [s.node for s in map(source, n.inputs) if s]
    return False

def see_through(mat):
    b = principled(mat)
    if not b:
        return False
    alpha, glass = b.inputs["Alpha"], b.inputs.get("Transmission Weight")
    return bool(alpha.is_linked or alpha.default_value < 0.999
                or (glass and (glass.is_linked or glass.default_value > 0.001)))

def pixels(img):
    a = np.empty(img.size[0] * img.size[1] * 4, np.float32)
    img.pixels.foreach_get(a)
    return a.reshape(img.size[1], img.size[0], 4)

def save_image(name, rgba, folder, data=True, alpha=False):
    """Write an HxWx4 array as <folder>/<name>.png and return it as a packed image."""
    h, w = rgba.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=alpha)
    img.alpha_mode = "CHANNEL_PACKED"
    if data:
        img.colorspace_settings.name = "Non-Color"
    img.pixels.foreach_set(np.ascontiguousarray(rgba, np.float32).ravel())
    os.makedirs(folder, exist_ok=True)
    img.filepath_raw, img.file_format = os.path.join(folder, name + ".png"), "PNG"
    img.save()
    img.pack()
    return img

def stack(r, g, b, a=None):
    return np.dstack([r, g, b, np.ones_like(r) if a is None else a])

def freeze_parts(objs):
    """Store each part's coordinates, random value and custom properties on its mesh, and point the
    materials at those copies. Then parts can be joined before baking (baking is slow per object)
    and every plank still keeps its own grain and colour. Returns the attribute names."""
    trees, todo, props, used = [], [s.material.node_tree for o in objs for s in o.material_slots
                                    if s.material and s.material.node_tree], set(), set()
    while todo:
        nt = todo.pop()
        if nt not in trees:
            trees.append(nt)
            todo += [n.node_tree for n in nt.nodes if n.type == "GROUP" and n.node_tree]
    for nt in trees:
        def stored(name, out):
            used.add(name)
            a = nt.nodes.new("ShaderNodeAttribute")
            a.attribute_type, a.attribute_name = "GEOMETRY", name
            return a.outputs[out]
        def swap(sock, name, out):
            for to in [link.to_socket for link in sock.links]:
                nt.links.new(stored(name, out), to)
        for n in list(nt.nodes):
            if n.type == "TEX_COORD" and not n.object:
                swap(n.outputs["Object"], "part_pos", 1)
                swap(n.outputs["Generated"], "part_gen", 1)
            elif n.type == "OBJECT_INFO":
                swap(n.outputs["Random"], "part_rand", 2)
            elif n.type == "ATTRIBUTE" and n.attribute_type == "OBJECT":
                n.attribute_type = "GEOMETRY"
                props.add(n.attribute_name)
            elif (n.type.startswith("TEX_") and n.type not in ("TEX_COORD", "TEX_IMAGE", "TEX_WHITE_NOISE")
                  and "Vector" in n.inputs and not n.inputs["Vector"].is_linked):
                nt.links.new(stored("part_gen", 1), n.inputs["Vector"])  # what an empty Vector means
    for o in objs:
        me = o.data
        n = len(me.vertices)
        co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(n, 3)
        low, span = co.min(0), np.maximum(np.ptp(co, axis=0), 1e-9)
        data = {"part_pos": co, "part_gen": (co - low) / span,
                "part_rand": np.full(n, zlib.crc32(o.name.encode()) / 2**32, np.float32)}
        for k in props:
            sample = next((x[k] for x in objs if k in x), 0.0)
            v = np.asarray(o.get(k, np.zeros_like(sample)), np.float32)
            data[k] = np.tile(v, (n, 1)) if v.ndim else np.full(n, v, np.float32)
        for k, v in data.items():
            if k in used or k in props:
                if k in me.attributes:
                    me.attributes.remove(me.attributes[k])
                a = me.attributes.new(k, "FLOAT_VECTOR" if v.ndim == 2 else "FLOAT", "POINT")
                a.data.foreach_set("vector" if v.ndim == 2 else "value", np.ascontiguousarray(v, np.float32).ravel())
    return used | props

def bake_materials(name, size, folder, warn):
    """Engines can't read procedural nodes, so bake every mesh that uses them onto one shared
    texture set: base colour, normal, ORM (occlusion, roughness, metallic) and emission."""
    objs = [o for o in MESHES() if any(needs_bake(s.material) for s in o.material_slots)]
    for o in objs:
        for s in o.material_slots:
            if s.material is None:
                warn.append(f"{o.name}: empty material slot filled with plain grey")
                s.material = bpy.data.materials.get("Blank") or bpy.data.materials.new("Blank")
                if s.material.node_tree is None:
                    s.material.use_nodes = True
    mats = list(dict.fromkeys(s.material for o in objs for s in o.material_slots))
    bad = [m.name for m in mats if principled(m) is None]
    if bad:
        print(f"ERROR: can't bake {bad}: the output must be one Principled BSDF. "
              "Mix colours and values into it instead of mixing shaders.")
        sys.exit(2)
    for m in mats:
        if see_through(m) and needs_bake(m):
            warn.append(f"{m.name}: transparent, so it keeps plain values only; its procedural nodes are lost")
    for o in objs:  # new UVs for the atlas; shaders keep reading the original layer until the bake is done
        o.data.uv_layers.active = o.data.uv_layers.new(name=ATLAS)

    pad = max(4, size // 256)  # pixels between islands, so mipmaps don't bleed across seams
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.reveal()
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.0)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()  # same texture sharpness on every part
    bpy.ops.uv.pack_islands(margin_method="FRACTION", margin=pad / size, rotate=True)
    bpy.ops.object.mode_set(mode="OBJECT")

    lo, hi = kit.bounds(objs)
    if SCENE().world is None:
        SCENE().world = bpy.data.worlds.new("bake")
    SCENE().world.light_settings.distance = (hi - lo).length * 0.15  # ambient occlusion reach

    def run(kind, samples, srgb=False, feed=None):
        """Bake one map. feed(bsdf, emission) sends a Principled input to an Emission shader,
        because Cycles can't bake metallic directly and bakes metals' base colour as black."""
        img = bpy.data.images.new("bake_" + kind, size, size, alpha=False)
        if not srgb:
            img.colorspace_settings.name = "Non-Color"
        added = []
        for m in mats:
            nt, bsdf, out = m.node_tree, principled(m), output(m)
            new = [nt.nodes.new("ShaderNodeTexImage")]
            new[0].image = img
            if feed:
                new.append(nt.nodes.new("ShaderNodeEmission"))
                feed(bsdf, new[1])
                nt.links.new(new[1].outputs[0], out.inputs["Surface"])
            for n in nt.nodes:
                n.select = False
            new[0].select, nt.nodes.active = True, new[0]
            added.append((nt, bsdf, out, new))
        kit.cycles(samples)
        bpy.ops.object.bake(type=kind, margin=pad // 2, use_clear=True, use_selected_to_active=False,
                            target="IMAGE_TEXTURES", uv_layer=ATLAS)
        for nt, bsdf, out, new in added:
            for n in new:
                nt.nodes.remove(n)
            nt.links.new(bsdf.outputs[0], out.inputs["Surface"])
        a = pixels(img)
        bpy.data.images.remove(img)
        return a

    def channel(key):
        def feed(bsdf, em):
            src, v = source(bsdf.inputs[key]), bsdf.inputs[key].default_value
            if src:
                em.id_data.links.new(src, em.inputs["Color"])
            else:
                em.inputs["Color"].default_value = (*v[:3], 1) if hasattr(v, "__len__") else (v, v, v, 1)
        return feed

    glow = max(principled(m).inputs["Emission Strength"].default_value for m in mats)
    def glow_feed(bsdf, em):
        channel("Emission Color")(bsdf, em)
        em.inputs["Strength"].default_value = bsdf.inputs["Emission Strength"].default_value / glow

    base = run("EMIT", 16, True, channel("Base Color"))
    rough = run("EMIT", 16, False, channel("Roughness"))[..., 0]
    metal = run("EMIT", 16, False, channel("Metallic"))[..., 0]
    normal = run("NORMAL", 16)
    ao = run("AO", 64)[..., 0]
    maps = {"BC": save_image(f"T_{name}_BC", base, folder, data=False),
            "N": save_image(f"T_{name}_N", normal, folder),
            "ORM": save_image(f"T_{name}_ORM", stack(ao, rough, metal), folder)}
    if glow > 0:
        maps["E"] = save_image(f"T_{name}_E", run("EMIT", 16, True, glow_feed), folder, data=False)

    new = bpy.data.materials.new("M_" + name)
    if new.node_tree is None:
        new.use_nodes = True
    nt, b = new.node_tree, principled(new)
    def tex(key):
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = maps[key]
        return t.outputs["Color"]
    nt.links.new(tex("BC"), b.inputs["Base Color"])
    orm = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(tex("ORM"), orm.inputs[0])
    nt.links.new(orm.outputs["Green"], b.inputs["Roughness"])
    nt.links.new(orm.outputs["Blue"], b.inputs["Metallic"])
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(tex("N"), nm.inputs["Color"])
    nt.links.new(nm.outputs[0], b.inputs["Normal"])
    if glow > 0:
        nt.links.new(tex("E"), b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = glow
    # the glTF exporter reads occlusion from a node group with exactly this name
    group = bpy.data.node_groups.get("glTF Material Output")
    if group is None:
        group = bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
        group.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    g = nt.nodes.new("ShaderNodeGroup"); g.node_tree = group
    nt.links.new(orm.outputs["Red"], g.inputs["Occlusion"])

    for o in objs:
        old = [s.material for s in o.material_slots]
        keep = [m for m in dict.fromkeys(old) if see_through(m)]  # glass stays a separate material
        index = np.empty(len(o.data.polygons), np.int32)
        o.data.polygons.foreach_get("material_index", index)
        table = np.array([keep.index(m) + 1 if m in keep else 0 for m in old], np.int32)
        o.data.materials.clear()
        for m in [new] + keep:
            o.data.materials.append(m)
        o.data.polygons.foreach_set("material_index", table[np.clip(index, 0, len(old) - 1)])
        for layer in [u.name for u in o.data.uv_layers if u.name != ATLAS]:
            o.data.uv_layers.remove(o.data.uv_layers[layer])
        o.data.uv_layers[ATLAS].active_render = True
        o.data.update()
    return {"size": size, "meshes": len(objs), "source_materials": len(mats), "maps": sorted(maps)}

def limit_textures(max_px, tex_dir):
    for img in bpy.data.images:
        w, h = img.size[:]
        if img.type != "IMAGE" or not w or max(w, h) <= max_px:
            continue
        k = max_px / max(w, h)
        img.scale(max(1, int(w * k)), max(1, int(h * k)))
        if img.packed_file:  # glTF imports pack images: repack the resized pixels from memory
            img.pack()       # (setting img.filepath here would reload the full-size original)
        else:                # external file: write a resized copy, never touch the source
            os.makedirs(tex_dir, exist_ok=True)
            img.filepath_raw = os.path.join(tex_dir, bpy.path.clean_name(img.name) + ".png")
            img.file_format = "PNG"
            img.save()

def trace(sock):
    """Follow a material input back to its (image, channel); (None, None) when there is none."""
    ch, src = None, source(sock)
    while src:
        n = src.node
        if n.type == "TEX_IMAGE":
            return n.image, ch
        if n.type == "SEPARATE_COLOR":
            ch = "RGB".index(src.name[0])
        src = next((s for s in map(source, n.inputs) if s), None)
    return None, None

def used_materials():
    return [m for m in dict.fromkeys(s.material for o in kit.shown() for s in o.material_slots) if principled(m)]

def flip_green():
    """Unreal reads DirectX normal maps; Blender, glTF, Unity, Godot and Roblox use OpenGL."""
    for img in {trace(principled(m).inputs["Normal"])[0] for m in used_materials()} - {None}:
        a = pixels(img)
        a[..., 1] = 1.0 - a[..., 1]
        img.pixels.foreach_set(a.ravel())
        img.update()
        img.pack()

def write_maps(target, folder):
    """Write each textured material's full PBR set, named and packed for the engine."""
    for mat in used_materials():
        b = principled(mat)
        found = {k: trace(b.inputs[k]) for k in ("Base Color", "Normal", "Roughness", "Metallic", "Emission Color")}
        extra = next((n for n in mat.node_tree.nodes if n.type == "GROUP" and n.node_tree
                      and n.node_tree.name.startswith("glTF") and "Occlusion" in n.inputs), None)
        found["AO"] = trace(extra.inputs["Occlusion"]) if extra else (None, None)
        sizes = [tuple(i.size) for i, _ in found.values() if i and i.size[0]]
        if not sizes:
            continue
        w, h = max(s[0] for s in sizes), max(s[1] for s in sizes)
        def fit(img):  # nearest-neighbour resize, so every map in the set has the same size
            a = pixels(img)
            return a[np.arange(h) * a.shape[0] // h][:, np.arange(w) * a.shape[1] // w]
        def grey(key, default):
            img, ch = found[key]
            return fit(img)[..., ch or 0] if img else np.full((h, w), default, np.float32)
        name = mat.name.removeprefix("M_")
        rough = grey("Roughness", b.inputs["Roughness"].default_value)
        metal = grey("Metallic", b.inputs["Metallic"].default_value)
        ao = grey("AO", 1.0)
        labels = {"unreal": ("T_{}_BC", "T_{}_N", "T_{}_E"), "unity": ("{}_BaseMap", "{}_Normal", "{}_Emission"),
                  "roblox": ("{}_Color", "{}_Normal", "{}_Emission")}[target]
        for key, label, data in zip(("Base Color", "Normal", "Emission Color"), labels, (False, True, False)):
            if found[key][0]:
                save_image(label.format(name), fit(found[key][0]), folder, data)
        if target == "unreal":
            save_image(f"T_{name}_ORM", stack(ao, rough, metal), folder)
        elif target == "unity":  # Unity keeps smoothness (1 - roughness) in the alpha channel
            save_image(f"{name}_MetallicSmoothness", stack(metal, metal, metal, 1.0 - rough), folder, alpha=True)
            save_image(f"{name}_Occlusion", stack(ao, ao, ao), folder)
        else:
            save_image(f"{name}_Roughness", stack(rough, rough, rough), folder)
            save_image(f"{name}_Metalness", stack(metal, metal, metal), folder)

# ---------------------------------------------------------------- export

def export(path, fmt, bake_axes=False):
    if fmt in ("glb", "glb_draco"):
        morphs = any(o.data.shape_keys for o in MESHES())  # export_apply would silently drop them
        bpy.ops.export_scene.gltf(filepath=path + ".glb", export_format="GLB", export_yup=True,
                                  export_apply=not morphs,
                                  export_draco_mesh_compression_enable=(fmt == "glb_draco"))
    elif fmt == "fbx":  # FBX_SCALE_UNITS + apply_unit_scale = 1 Blender metre lands as 1 m (100 cm in Unreal)
        bpy.ops.export_scene.fbx(filepath=path + ".fbx", apply_unit_scale=True,
                                 apply_scale_options="FBX_SCALE_UNITS", use_mesh_modifiers=True,
                                 object_types={"EMPTY", "ARMATURE", "MESH"}, mesh_smooth_type="FACE",
                                 use_triangles=True,  # the same triangles the normal map was baked on
                                 add_leaf_bones=False, bake_anim=bool(bpy.data.actions),
                                 path_mode="COPY", embed_textures=True,
                                 bake_space_transform=bake_axes)  # Unity: no -90° X on the root
    elif fmt == "blend":
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=path + ".blend", copy=True)

def main(cfg):
    if not bpy.app.background:
        raise SystemExit("Refusing to clear an open interactive scene: run with blender -b.")
    t, warn, colliders = TARGETS[cfg["target"]], [], []
    src, out, name = os.path.abspath(cfg["in"]), os.path.abspath(cfg["out"]), cfg["name"]
    qa = os.path.join(out, "qa")
    os.makedirs(qa, exist_ok=True)
    authored = src.lower().endswith(".blend")
    if authored:
        bpy.ops.wm.open_mainfile(filepath=src, load_ui=False, use_scripts=False)
        colliders = realize(warn)
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        import_any(src)
    for o in [o for o in SCENE().objects if o.type in ("CAMERA", "LIGHT", "LIGHT_PROBE", "SPEAKER")]:
        bpy.data.objects.remove(o)
    if not MESHES():
        raise SystemExit("no meshes to export")
    before = sum(map(TRIS, MESHES()))
    max_tex = min(x for x in (cfg.get("max_tex"), t.get("max_tex"), 8192) if x)
    procedural = authored and any(needs_bake(s.material) for o in MESHES() for s in o.material_slots)
    weld = cfg.get("clean", True) and not authored
    if t.get("split_materials") and not authored:
        for o in MESHES():
            split_by_material(o)
    if cfg.get("max_tris"):  # whole-asset budget: tiny meshes are kept, the rest shrink by one ratio
        small = sum(TRIS(o) for o in MESHES() if TRIS(o) < KEEP_TRIS)
        big = sum(map(TRIS, MESHES())) - small
        if small + big > cfg["max_tris"]:
            for o in MESHES():
                if TRIS(o) >= KEEP_TRIS:
                    decimate(o, int(TRIS(o) * max(cfg["max_tris"] - small, 0) / big), warn, weld)
    if t.get("hard_tris_per_mesh"):
        for o in MESHES():
            decimate(o, t["hard_tris_per_mesh"], warn, weld)
    frozen = freeze_parts(MESHES()) if procedural else ()
    if authored and not cfg.get("keep_parts"):
        join_parts(name)
    # bake before scaling: patterns, wear and dirt are sized for the asset as it was built
    baked = bake_materials(name, max_tex if cfg.get("max_tex") else min(max_tex, 2048), os.path.join(qa, "maps"), warn) if procedural else None
    for o in MESHES():
        for k in [k for k in frozen if k in o.data.attributes]:
            o.data.attributes.remove(o.data.attributes[k])
    if t.get("split_materials") and authored:
        for o in MESHES():
            split_by_material(o)
        for o in MESHES():
            decimate(o, t["hard_tris_per_mesh"], warn)
    moved = normalize_transform(cfg.get("height"), warn)
    colliders = [[moved @ co for co in points] for points in colliders]
    limit_textures(max_tex, os.path.join(out, "textures"))
    render_meshes = MESHES()
    after = sum(map(TRIS, render_meshes))  # budget check excludes colliders and LOD copies
    density = texel_density()
    lo, hi = kit.bounds(render_meshes)
    if cfg.get("collision"):
        add_collision(cfg["target"], render_meshes, colliders, warn)
    if cfg.get("lods"):
        make_lods(cfg["lods"], render_meshes)
    hard = t.get("hard_tris_per_mesh")
    stats = {
        "target": cfg["target"], "tris_before": before, "tris_after": after,
        "meshes": {o.name: TRIS(o) for o in MESHES()},
        "hard_limit_ok": not hard or all(TRIS(o) <= hard for o in MESHES()),
        "size_m": [round(v, 3) for v in (hi - lo)],
        "materials": sorted({s.material.name for o in MESHES() for s in o.material_slots if s.material}),
        "textures": {i.name: list(i.size) for i in bpy.data.images if i.type == "IMAGE" and i.size[0]},
        "texture_px_per_m": density, "baked": baked,
        "armatures": [o.name for o in SCENE().objects if o.type == "ARMATURE"],
        "actions": {a.name: list(a.frame_range) for a in bpy.data.actions},
        "warnings": warn,
    }
    path, fps = os.path.join(out, name), SCENE().render.fps
    preview = path + ".glb"
    if not any(f.startswith("glb") for f in t["formats"]):  # FBX drops PBR data, so preview a GLB twin
        preview = os.path.join(qa, "preview.glb")
        export(preview[:-4], "glb")
        if cfg["target"] == "unreal":
            flip_green()
        write_maps(cfg["target"], os.path.join(out, "textures"))
    static = not stats["armatures"] and not stats["actions"]
    for fmt in t["formats"]:  # baking axes into the mesh breaks rigs and animation
        export(path, fmt, cfg["target"] == "unity" and static)
    if cfg.get("render", True):  # judge what was exported, not what was in memory
        bpy.ops.wm.read_factory_settings(use_empty=True)
        SCENE().render.fps = fps
        import_any(preview)
        clips = [a.frame_range for a in bpy.data.actions]
        if clips:
            SCENE().frame_start = int(min(c[0] for c in clips))
            SCENE().frame_end = int(math.ceil(max(c[1] for c in clips)))
            stats["loop_gap_m"] = round(kit.loop_gap(SCENE().frame_start, SCENE().frame_end), 4)
        kit.studio(qa, frames=8 if clips else 0)
    with open(os.path.join(qa, "stats.json"), "w") as f:
        json.dump(stats, f, indent=2)
    print(json.dumps(stats, indent=2))
    if not stats["hard_limit_ok"]:
        sys.exit(2)

if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="in", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--name", required=True); ap.add_argument("--target", choices=TARGETS, required=True)
    ap.add_argument("--height", type=float); ap.add_argument("--max-tris", type=int)
    ap.add_argument("--max-tex", type=int)
    ap.add_argument("--lods", type=lambda s: [float(x) for x in s.split(",")])
    ap.add_argument("--collision", action="store_true")
    ap.add_argument("--keep-parts", action="store_true")
    ap.add_argument("--no-clean", dest="clean", action="store_false")
    ap.add_argument("--no-render", dest="render", action="store_false")
    try:
        main(vars(ap.parse_args(argv)))
    except Exception:  # Blender exits 0 after a Python error unless we say otherwise
        traceback.print_exc()
        sys.exit(1)
