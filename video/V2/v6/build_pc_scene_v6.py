# video/V2/blender/build_pc_scene.py — v4.0 ACCURATE MOVING LIGHTS + ALL-4K TRUE QD-OLEDS + 4K PBR STUDIO
# Indistinguishable-from-real dark architectural creator studio for Blender 5.2.3 LTS (Cycles OPTIX + AgX).
#
# Key v4.0 Upgrades:
#   1. Accurate Synchronized Moving-Light Shaders (matching media_1798784811234_29298247.jpg 1:1):
#      - Multi-lane staggered meteor-packet Lian Li Strimer Plus V2 shader (dark milky frosted silicone troughs +
#        4 staggered racing white-core comet lanes along ATX 24-pin, GPU 12-rib arch & AIO tube collar!)
#      - World-space synchronized traveling light wave across all 9 UNI FANs (with 3-layer recessed side infinity
#        mirror rails!), O11D EVO RGB perimeter L-strips, GPU accents, DDR5 RAM & subtle architectural desk/wall coves!
#      - Breathing phase shimmer across the 3 tilted radial-glow GPU fans.
#   2. All 3 Displays Upgraded to True Glossy 4K QD-OLEDs (Is Camera Ray 1:1 color-calibrated under AgX Base Contrast):
#      - Main 32" Flagship 1000R Curved Glossy QD-OLED (R=1.05m) with true 4K UHD (3840x2160) portfolio captures!
#      - Curved 90-deg TRYX Panorama CPU OLED (3840x1920) with custom Crimson/Blue Anime Girl + wrapping katana
#        slash & kinetic animated blade energy shimmer synced to WavePhase!
#      - Under-Monitor Ultra-Wide OLED Mini-Bar (3840x880) with custom Crimson/Blue Anime Eclipse Samurai +
#        sweeping sakura trails + live 112 BPM OLED spectrum HUD!
#   3. 4K Poly Haven CC0 PBR Surfaces + Architectural Studio Polish:
#      - Auto-loads 4K PBR maps (smoked_walnut_veneer, plaster_grey_04, concrete_panels, herringbone_parquet, wool_boucle).
#      - 13 vetted free BlenderKit high-poly models + 9 Poly Haven CC0 assets (100% customizable).
#      - High architectural smoked-walnut display ledge above monitor, gallery art picture-light graze, ceiling cove wash,
#        and braided matte-black audio/speaker/headphone cables.
import bpy
import bmesh
import math
import os
import sys
import time
from mathutils import Vector, Euler, Matrix

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
V2_DIR = os.path.dirname(SCRIPT_DIR)
BLENDER_DIR = os.path.join(V2_DIR, "blender")
TEX_DIR = os.path.join(BLENDER_DIR, "textures")
CACHE_DIR = os.path.join(BLENDER_DIR, "assets_cache")
BK_DIR = os.path.join(CACHE_DIR, "blenderkit")
PH_MOD_DIR = os.path.join(CACHE_DIR, "polyhaven_models")
PREV_DIR = os.path.join(SCRIPT_DIR, "previews")
POLY_BLEND = os.path.join(CACHE_DIR, "polyhaven_pack.blend")
OUT_BLEND = os.path.join(SCRIPT_DIR, "pc_setup_v6.blend")
os.makedirs(PREV_DIR, exist_ok=True)

# 100% Customizable Theme & Room Presets — v6 Deep Blood-Crimson AgX Calibration (zero salmon/pink shift!)
ACCENTS = {
    "crimson": {
        "rgb": (1.0, 0.004, 0.004),        # deep saturated blood-crimson (stays ruby under AgX!)
        "hot": (1.0, 0.055, 0.030),        # vibrant ruby-red crest (no peach/pink desaturation!)
        "soft": (0.92, 0.008, 0.006),
        "light": (1.0, 0.010, 0.008),
        "sconce": (1.0, 0.038, 0.020),
        "key_acc": (0.34, 0.010, 0.010),
        "aio": "aio_panorama_crimson.png",
        "minibar": "minibar_crimson.png",
        "topdock": "topdock_crimson.png",
        "streamdeck": "streamdeck_crimson.png",
    },
    "blue": {
        "rgb": (0.0, 0.56, 1.0),
        "hot": (0.42, 0.88, 1.0),          # crisp ice-white electric cyan meteor core (exact photo match!)
        "soft": (0.0, 0.42, 0.95),
        "light": (0.02, 0.54, 1.0),
        "sconce": (0.10, 0.60, 1.0),
        "key_acc": (0.015, 0.14, 0.36),
        "aio": "aio_panorama_blue.png",
        "minibar": "minibar_blue.png",
        "topdock": "topdock_blue.png",
        "streamdeck": "streamdeck_blue.png",
    },
}

POLY_CACHE_ROOT = os.path.join(os.path.expanduser("~"), ".cache", "blender-cli", "polyhaven")

DYNAMIC_HOOKS = {
    "mouse_rgb": [],
    "sconce_em": [],
    "kb_accent_keys": [],
    "kb_switch_glow": [],
    "kb_legend_glow": [],
    "dac_led": [],
    "dualsense_led": [],
}

# ---------- COLLECTION & GEOMETRY HELPERS ----------
def get_col(name):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c

def link_obj(obj, col_name):
    c = get_col(col_name)
    for old in list(obj.users_collection):
        old.objects.unlink(obj)
    c.objects.link(obj)
    return obj

def set_smooth(obj):
    if obj.type != "MESH":
        return
    for p in obj.data.polygons:
        p.use_smooth = True

def add_bevel(obj, width=0.0025, segments=2, angle_deg=32.0):
    b = obj.modifiers.new("Bevel", "BEVEL")
    b.limit_method = "ANGLE"
    b.angle_limit = math.radians(angle_deg)
    b.width = width
    b.segments = segments
    b.use_clamp_overlap = True
    try:
        wn = obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
        wn.keep_sharp = True
    except Exception:
        pass
    set_smooth(obj)
    return obj

def make_box(name, size, loc, col, mat=None, rot=(0, 0, 0), bevel=0.0025, segments=2, parent=None, uv_box=False, uv_scale=0.9):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if uv_box:
        uv = bm.loops.layers.uv.new("UVMap")
        for f in bm.faces:
            n = f.normal
            for l in f.loops:
                co = l.vert.co
                if abs(n.z) > 0.7:
                    l[uv].uv = (co.x * uv_scale + 0.5, co.y * uv_scale + 0.5)
                elif abs(n.y) > 0.7:
                    l[uv].uv = (co.x * uv_scale + 0.5, co.z * uv_scale + 0.5)
                else:
                    l[uv].uv = (co.y * uv_scale + 0.5, co.z * uv_scale + 0.5)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(rot, "XYZ")
    link_obj(obj, col)
    if parent:
        obj.parent = parent
    if mat:
        obj.data.materials.append(mat)
    if bevel > 0:
        add_bevel(obj, width=bevel, segments=segments)
    return obj

def make_cyl(name, r, depth, loc, col, mat=None, rot=(0, 0, 0), verts=36, bevel=0.0018, parent=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=verts, radius1=r, radius2=r, depth=depth)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(rot, "XYZ")
    link_obj(obj, col)
    if parent:
        obj.parent = parent
    if mat:
        obj.data.materials.append(mat)
    if bevel > 0:
        add_bevel(obj, width=bevel, segments=2)
    else:
        set_smooth(obj)
    return obj

def make_ring_mesh(name, r_out, r_in, depth, loc, col, mat=None, rot=(0, 0, 0), segs=48, parent=None):
    bm = bmesh.new()
    top_out, top_in, bot_out, bot_in = [], [], [], []
    hz = depth * 0.5
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        top_out.append(bm.verts.new((ca * r_out, sa * r_out, hz)))
        top_in.append(bm.verts.new((ca * r_in, sa * r_in, hz)))
        bot_out.append(bm.verts.new((ca * r_out, sa * r_out, -hz)))
        bot_in.append(bm.verts.new((ca * r_in, sa * r_in, -hz)))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((top_out[i], top_out[j], top_in[j], top_in[i]))
        bm.faces.new((bot_in[i], bot_in[j], bot_out[j], bot_out[i]))
        bm.faces.new((bot_out[i], bot_out[j], top_out[j], top_out[i]))
        bm.faces.new((top_in[i], top_in[j], bot_in[j], bot_in[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(rot, "XYZ")
    link_obj(obj, col)
    if parent:
        obj.parent = parent
    if mat:
        obj.data.materials.append(mat)
    set_smooth(obj)
    return obj

def make_curve_tube(name, pts, radius, col, mat, parent=None, bevel_res=6, use_uv=False):
    cd = bpy.data.curves.new(name, type="CURVE")
    cd.dimensions = "3D"
    cd.resolution_u = 24
    cd.bevel_depth = radius
    cd.bevel_resolution = bevel_res
    cd.use_fill_caps = True
    if use_uv:
        cd.use_uv_as_generated = True
    sp = cd.splines.new("NURBS")
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (p[0], p[1], p[2], 1.0)
    sp.use_endpoint_u = True
    sp.order_u = min(4, len(pts))
    obj = bpy.data.objects.new(name, cd)
    link_obj(obj, col)
    if parent:
        obj.parent = parent
    if mat:
        obj.data.materials.append(mat)
    return obj

# ---------- OPEN-SOURCE .BLEND ASSET LOADER ----------
def import_blend_asset(blend_path, prefix, col_name, loc, rot_deg=(0, 0, 0), scale=1.0,
                       ground_z=None, drop_names=(), keep_only_names=None, center_xy=False):
    if not os.path.exists(blend_path):
        print(f"WARN: Missing asset {blend_path}", flush=True)
        return None, []
    with bpy.data.libraries.load(blend_path, link=False) as (df, dt):
        if keep_only_names is not None:
            dt.objects = [n for n in df.objects if n in keep_only_names]
        else:
            dt.objects = [n for n in df.objects if n not in drop_names]

    loaded = [o for o in dt.objects if o is not None]
    clean = []
    for o in loaded:
        if o.type in ("CAMERA", "LIGHT"):
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        if any(o.name == d or o.name.startswith(d + ".") for d in drop_names):
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        clean.append(o)

    if not clean:
        return None, []

    root = bpy.data.objects.new(f"{prefix}_Root", None)
    link_obj(root, col_name)

    loaded_set = set(clean)
    for o in clean:
        o.name = f"{prefix}_{o.name}"
        link_obj(o, col_name)
        if o.parent is None or o.parent not in loaded_set:
            o.parent = root

    if isinstance(scale, (int, float)):
        root.scale = Vector((scale, scale, scale))
    else:
        root.scale = Vector(scale)
    root.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
    root.location = Vector((0, 0, 0))
    bpy.context.view_layer.update()

    meshes = [o for o in clean if o.type == "MESH"]
    if meshes:
        mins = Vector((1e9, 1e9, 1e9))
        maxs = Vector((-1e9, -1e9, -1e9))
        for m in meshes:
            for c in m.bound_box:
                wc = m.matrix_world @ Vector(c)
                mins.x = min(mins.x, wc.x); mins.y = min(mins.y, wc.y); mins.z = min(mins.z, wc.z)
                maxs.x = max(maxs.x, wc.x); maxs.y = max(maxs.y, wc.y); maxs.z = max(maxs.z, wc.z)
        off = Vector((0, 0, 0))
        if center_xy:
            off.x = -0.5 * (mins.x + maxs.x)
            off.y = -0.5 * (mins.y + maxs.y)
        if ground_z is not None:
            off.z = ground_z - mins.z
        root.location = Vector(loc) + off
        if ground_z is not None:
            root.location.z = ground_z - mins.z
    else:
        root.location = Vector(loc)

    bpy.context.view_layer.update()
    return root, clean

def tint_asset_principled_mats(objs, val_mult=0.45, sat_mult=0.90, rough_add=0.0, coat=None, mat_filter=None):
    seen = set()
    for o in objs:
        if o.type != "MESH":
            continue
        for m in o.data.materials:
            if not m or m.name in seen or not m.node_tree:
                continue
            if mat_filter and not mat_filter(m.name):
                continue
            seen.add(m.name)
            nt = m.node_tree
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if not bsdf:
                continue
            bc_in = bsdf.inputs["Base Color"]
            if bc_in.is_linked:
                src_sock = bc_in.links[0].from_socket
                nt.links.remove(bc_in.links[0])
                hsv = nt.nodes.new("ShaderNodeHueSaturation")
                hsv.inputs["Saturation"].default_value = sat_mult
                hsv.inputs["Value"].default_value = val_mult
                nt.links.new(src_sock, hsv.inputs["Color"])
                nt.links.new(hsv.outputs["Color"], bc_in)
            else:
                r, g, b, a = bc_in.default_value
                bc_in.default_value = (r * val_mult, g * val_mult, b * val_mult, a)
            if rough_add != 0.0 and not bsdf.inputs["Roughness"].is_linked:
                bsdf.inputs["Roughness"].default_value = max(0.05, min(0.98, bsdf.inputs["Roughness"].default_value + rough_add))
            if coat is not None and "Coat Weight" in bsdf.inputs:
                bsdf.inputs["Coat Weight"].default_value = coat

# ---------- PHOTOREALISTIC & ACCURATE MOVING-LIGHT SHADERS ----------
def make_pbr_mat(name, base_color, metallic=0.0, rough_lo=0.22, rough_hi=0.36, noise_scale=45.0, bump_str=0.04, coat=0.0, coat_rough=0.12):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = coat_rough
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = noise_scale
    n1.inputs["Detail"].default_value = 7.0
    n1.inputs["Roughness"].default_value = 0.65
    n2 = nt.nodes.new("ShaderNodeTexNoise")
    n2.inputs["Scale"].default_value = noise_scale * 0.14
    n2.inputs["Detail"].default_value = 3.0
    mix_r = nt.nodes.new("ShaderNodeMath")
    mix_r.operation = "MULTIPLY_ADD"
    mix_r.inputs[1].default_value = 0.65
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])
    nt.links.new(n1.outputs["Fac"], mix_r.inputs[0])
    nt.links.new(n2.outputs["Fac"], mix_r.inputs[2])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.45
    mr.inputs["From Max"].default_value = 1.15
    mr.inputs["To Min"].default_value = rough_lo
    mr.inputs["To Max"].default_value = rough_hi
    nt.links.new(mix_r.outputs["Value"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
    if bump_str > 0:
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump_str
        bp.inputs["Distance"].default_value = 0.0012
        nt.links.new(n1.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m

def make_emissive_mat(name, rgb, strength=8.0, rough=0.14):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Emission Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Emission Strength"].default_value = strength
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.4
        bsdf.inputs["Coat Roughness"].default_value = 0.08
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m

def _add_comet_envelope(nt, phase_sock, tail_start=0.48, peak_pos=0.88, tail_pow=2.4):
    """Builds an authentic asymmetric L-Connect meteor/comet pulse envelope in [0, 1] from any scalar coordinate:
    dark translucent valley (0..tail_start) -> exponential glowing tail (tail_start..peak_pos) -> sharp leading head (peak_pos..1)."""
    fr = nt.nodes.new("ShaderNodeMath")
    fr.operation = "FRACT"
    nt.links.new(phase_sock, fr.inputs[0])

    # Trailing tail ramp: tail_start -> peak_pos maps 0 -> 1
    tail = nt.nodes.new("ShaderNodeMapRange")
    tail.clamp = True
    tail.inputs["From Min"].default_value = tail_start
    tail.inputs["From Max"].default_value = peak_pos
    tail.inputs["To Min"].default_value = 0.0
    tail.inputs["To Max"].default_value = 1.0
    nt.links.new(fr.outputs["Value"], tail.inputs["Value"])

    tail_p = nt.nodes.new("ShaderNodeMath")
    tail_p.operation = "POWER"
    tail_p.inputs[1].default_value = tail_pow
    nt.links.new(tail.outputs["Result"], tail_p.inputs[0])

    # Sharp front drop-off: peak_pos -> 1.0 maps 1 -> 0
    head = nt.nodes.new("ShaderNodeMapRange")
    head.clamp = True
    head.inputs["From Min"].default_value = peak_pos
    head.inputs["From Max"].default_value = 0.995
    head.inputs["To Min"].default_value = 1.0
    head.inputs["To Max"].default_value = 0.0
    nt.links.new(fr.outputs["Value"], head.inputs["Value"])

    # Combine via MIN -> true directional comet packet!
    comb = nt.nodes.new("ShaderNodeMath")
    comb.operation = "MINIMUM"
    nt.links.new(tail_p.outputs["Value"], comb.inputs[0])
    nt.links.new(head.outputs["Result"], comb.inputs[1])
    return comb.outputs["Value"]

def make_strimer_meteor_mat(name, rgb, hot_rgb, phase=0.28):
    # ACCURATE Lian Li Strimer Plus V2 Multi-Lane Meteor Shader (matches media_1798784811234_29298247.jpg 1:1!):
    # Each parallel rib carries its staggered lane offset in UV.x; between bright racing white-core meteor packets,
    # the translucent frosted milky-silicone ribs drop to dim 0.25 glow so real physical ribbed silicone depth shows!
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.48, 0.54, 0.60, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.26
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.40
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.60
        bsdf.inputs["Coat Roughness"].default_value = 0.12

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])

    ph = nt.nodes.new("ShaderNodeValue")
    ph.name = "WavePhase"
    ph.outputs[0].default_value = phase

    # Scale UV.x by 1.25 so ~1.25 staggered comet cycles sit along each curved Strimer ribbon!
    mul_u = nt.nodes.new("ShaderNodeMath")
    mul_u.operation = "MULTIPLY"
    mul_u.inputs[1].default_value = 1.25
    nt.links.new(sep.outputs["X"], mul_u.inputs[0])

    add_p = nt.nodes.new("ShaderNodeMath")
    add_p.operation = "ADD"
    nt.links.new(mul_u.outputs["Value"], add_p.inputs[0])
    nt.links.new(ph.outputs[0], add_p.inputs[1])

    comet = _add_comet_envelope(nt, add_p.outputs["Value"], tail_start=0.40, peak_pos=0.88, tail_pow=2.3)

    # Color ramps from saturated accent body on tail -> blazing ice/cherry white-core on meteor crest!
    crest = nt.nodes.new("ShaderNodeMath")
    crest.operation = "POWER"
    crest.inputs[1].default_value = 2.6
    nt.links.new(comet, crest.inputs[0])

    c_body = nt.nodes.new("ShaderNodeRGB"); c_body.name = "AccentRGB"
    c_body.outputs[0].default_value = (*rgb, 1.0)
    c_hot = nt.nodes.new("ShaderNodeRGB"); c_hot.name = "HotRGB"
    c_hot.outputs[0].default_value = (*hot_rgb, 1.0)
    mix_c = nt.nodes.new("ShaderNodeMix")
    mix_c.data_type = "RGBA"
    nt.links.new(crest.outputs["Value"], mix_c.inputs["Factor"])
    nt.links.new(c_body.outputs[0], mix_c.inputs[6])
    nt.links.new(c_hot.outputs[0], mix_c.inputs[7])
    nt.links.new(mix_c.outputs[2], bsdf.inputs["Emission Color"])

    # v6 AgX-safe moderated peak (6.2 instead of 12.5) so crimson stays deep blood-red & bloom comes from compositor!
    str_mr = nt.nodes.new("ShaderNodeMapRange")
    str_mr.inputs["From Min"].default_value = 0.0
    str_mr.inputs["From Max"].default_value = 1.0
    str_mr.inputs["To Min"].default_value = 0.22
    str_mr.inputs["To Max"].default_value = 6.2
    nt.links.new(comet, str_mr.inputs["Value"])
    nt.links.new(str_mr.outputs["Result"], bsdf.inputs["Emission Strength"])

    # Fine silicone micro-texture bump
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 180.0
    ns.inputs["Detail"].default_value = 5.0
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.07
    bp.inputs["Distance"].default_value = 0.0008
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m

def make_traveling_rail_mat(name, rgb, hot_rgb, travel_dir=(0.25, -0.45, -0.85), freq=1.65,
                            base_str=0.38, peak_str=10.5, tail_start=0.36, peak_pos=0.86,
                            tail_pow=2.2, phase=0.28):
    # World-space synchronized traveling light-wave shader for UNI FAN rails, O11D case perimeter strips,
    # GPU L-accents & room architectural coves! Driven by one unified WavePhase across the entire rig!
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.04, 0.045, 0.055, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.16
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.45
        bsdf.inputs["Coat Roughness"].default_value = 0.06

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    vdir = nt.nodes.new("ShaderNodeCombineXYZ")
    vdir.inputs["X"].default_value = travel_dir[0] * freq
    vdir.inputs["Y"].default_value = travel_dir[1] * freq
    vdir.inputs["Z"].default_value = travel_dir[2] * freq

    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    nt.links.new(geom.outputs["Position"], dot.inputs[0])
    nt.links.new(vdir.outputs["Vector"], dot.inputs[1])

    ph = nt.nodes.new("ShaderNodeValue"); ph.name = "WavePhase"
    ph.outputs[0].default_value = phase

    add_p = nt.nodes.new("ShaderNodeMath"); add_p.operation = "ADD"
    nt.links.new(dot.outputs["Value"], add_p.inputs[0])
    nt.links.new(ph.outputs[0], add_p.inputs[1])

    comet = _add_comet_envelope(nt, add_p.outputs["Value"], tail_start=tail_start, peak_pos=peak_pos, tail_pow=tail_pow)

    crest = nt.nodes.new("ShaderNodeMath"); crest.operation = "POWER"
    crest.inputs[1].default_value = 2.4
    nt.links.new(comet, crest.inputs[0])

    c_body = nt.nodes.new("ShaderNodeRGB"); c_body.name = "AccentRGB"
    c_body.outputs[0].default_value = (*rgb, 1.0)
    c_hot = nt.nodes.new("ShaderNodeRGB"); c_hot.name = "HotRGB"
    c_hot.outputs[0].default_value = (*hot_rgb, 1.0)
    mix_c = nt.nodes.new("ShaderNodeMix"); mix_c.data_type = "RGBA"
    nt.links.new(crest.outputs["Value"], mix_c.inputs["Factor"])
    nt.links.new(c_body.outputs[0], mix_c.inputs[6])
    nt.links.new(c_hot.outputs[0], mix_c.inputs[7])
    nt.links.new(mix_c.outputs[2], bsdf.inputs["Emission Color"])

    str_mr = nt.nodes.new("ShaderNodeMapRange")
    str_mr.inputs["From Min"].default_value = 0.0; str_mr.inputs["From Max"].default_value = 1.0
    str_mr.inputs["To Min"].default_value = base_str; str_mr.inputs["To Max"].default_value = peak_str
    nt.links.new(comet, str_mr.inputs["Value"])
    nt.links.new(str_mr.outputs["Result"], bsdf.inputs["Emission Strength"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m

def make_gpu_radial_blade_mat(name, rgb, hot_rgb, phase=0.28):
    # Inner-hub radial glow across curved translucent GPU impeller blades + subtle traveling phase pulse across the 3 fans!
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.08, 0.09, 0.11, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.24
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.28
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.35

    tc = nt.nodes.new("ShaderNodeTexCoord")
    vlen = nt.nodes.new("ShaderNodeVectorMath")
    vlen.operation = "LENGTH"
    nt.links.new(tc.outputs["Object"], vlen.inputs[0])

    fall = nt.nodes.new("ShaderNodeMapRange")
    fall.interpolation_type = "SMOOTHSTEP"
    fall.inputs["From Min"].default_value = 0.014
    fall.inputs["From Max"].default_value = 0.043
    fall.inputs["To Min"].default_value = 1.0
    fall.inputs["To Max"].default_value = 0.0
    nt.links.new(vlen.outputs["Value"], fall.inputs["Value"])

    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 1.55
    nt.links.new(fall.outputs["Result"], pw.inputs[0])

    # Subtle traveling pulse across Fan 0 -> Fan 1 -> Fan 2 in world Y synced with WavePhase!
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep_g = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep_g.inputs["Vector"])
    ph = nt.nodes.new("ShaderNodeValue"); ph.name = "WavePhase"
    ph.outputs[0].default_value = phase
    mul_y = nt.nodes.new("ShaderNodeMath"); mul_y.operation = "MULTIPLY"
    mul_y.inputs[1].default_value = 2.4
    nt.links.new(sep_g.outputs["Y"], mul_y.inputs[0])
    add_p = nt.nodes.new("ShaderNodeMath"); add_p.operation = "ADD"
    nt.links.new(mul_y.outputs["Value"], add_p.inputs[0])
    nt.links.new(ph.outputs[0], add_p.inputs[1])
    mul_tau = nt.nodes.new("ShaderNodeMath"); mul_tau.operation = "MULTIPLY"
    mul_tau.inputs[1].default_value = 2.0 * math.pi
    nt.links.new(add_p.outputs["Value"], mul_tau.inputs[0])
    sn = nt.nodes.new("ShaderNodeMath"); sn.operation = "SINE"
    nt.links.new(mul_tau.outputs["Value"], sn.inputs[0])
    mod = nt.nodes.new("ShaderNodeMapRange")
    mod.inputs["From Min"].default_value = -1.0; mod.inputs["From Max"].default_value = 1.0
    mod.inputs["To Min"].default_value = 0.72; mod.inputs["To Max"].default_value = 1.32
    nt.links.new(sn.outputs["Value"], mod.inputs["Value"])

    c_body = nt.nodes.new("ShaderNodeRGB"); c_body.name = "AccentRGB"
    c_body.outputs[0].default_value = (*rgb, 1.0)
    c_hot = nt.nodes.new("ShaderNodeRGB"); c_hot.name = "HotRGB"
    c_hot.outputs[0].default_value = (*hot_rgb, 1.0)
    mix_c = nt.nodes.new("ShaderNodeMix")
    mix_c.data_type = "RGBA"
    nt.links.new(pw.outputs["Value"], mix_c.inputs["Factor"])
    nt.links.new(c_body.outputs[0], mix_c.inputs[6])
    nt.links.new(c_hot.outputs[0], mix_c.inputs[7])
    nt.links.new(mix_c.outputs[2], bsdf.inputs["Emission Color"])

    str_mr = nt.nodes.new("ShaderNodeMapRange")
    str_mr.inputs["From Min"].default_value = 0.0
    str_mr.inputs["From Max"].default_value = 1.0
    str_mr.inputs["To Min"].default_value = 0.12
    str_mr.inputs["To Max"].default_value = 3.8
    nt.links.new(pw.outputs["Value"], str_mr.inputs["Value"])

    mul_s = nt.nodes.new("ShaderNodeMath"); mul_s.operation = "MULTIPLY"
    nt.links.new(str_mr.outputs["Result"], mul_s.inputs[0])
    nt.links.new(mod.outputs["Result"], mul_s.inputs[1])
    nt.links.new(mul_s.outputs["Value"], bsdf.inputs["Emission Strength"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m

def make_ram_gradient_mat(name, rgb, hot_rgb, phase=0.28):
    # Frosted XPG Lancer prism top diffuser with smooth vertical animated light wave!
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.78, 0.82, 0.88, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.26
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.45

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    ph = nt.nodes.new("ShaderNodeValue"); ph.name = "WavePhase"
    ph.outputs[0].default_value = phase
    add_p = nt.nodes.new("ShaderNodeMath"); add_p.operation = "ADD"
    nt.links.new(sep.outputs["Z"], add_p.inputs[0])
    nt.links.new(ph.outputs[0], add_p.inputs[1])
    mul_tau = nt.nodes.new("ShaderNodeMath"); mul_tau.operation = "MULTIPLY"
    mul_tau.inputs[1].default_value = 2.0 * math.pi
    nt.links.new(add_p.outputs["Value"], mul_tau.inputs[0])
    sn = nt.nodes.new("ShaderNodeMath"); sn.operation = "SINE"
    nt.links.new(mul_tau.outputs["Value"], sn.inputs[0])
    grad = nt.nodes.new("ShaderNodeMapRange")
    grad.inputs["From Min"].default_value = -1.0; grad.inputs["From Max"].default_value = 1.0
    grad.inputs["To Min"].default_value = 0.25; grad.inputs["To Max"].default_value = 1.0
    nt.links.new(sn.outputs["Value"], grad.inputs["Value"])

    c_body = nt.nodes.new("ShaderNodeRGB"); c_body.name = "AccentRGB"
    c_body.outputs[0].default_value = (*rgb, 1.0)
    c_hot = nt.nodes.new("ShaderNodeRGB"); c_hot.name = "HotRGB"
    c_hot.outputs[0].default_value = (*hot_rgb, 1.0)
    mix_c = nt.nodes.new("ShaderNodeMix")
    mix_c.data_type = "RGBA"
    nt.links.new(grad.outputs["Result"], mix_c.inputs["Factor"])
    nt.links.new(c_body.outputs[0], mix_c.inputs[6])
    nt.links.new(c_hot.outputs[0], mix_c.inputs[7])
    nt.links.new(mix_c.outputs[2], bsdf.inputs["Emission Color"])

    str_mr = nt.nodes.new("ShaderNodeMapRange")
    str_mr.inputs["From Min"].default_value = 0.25; str_mr.inputs["From Max"].default_value = 1.0
    str_mr.inputs["To Min"].default_value = 1.1; str_mr.inputs["To Max"].default_value = 5.4
    nt.links.new(grad.outputs["Result"], str_mr.inputs["Value"])
    nt.links.new(str_mr.outputs["Result"], bsdf.inputs["Emission Strength"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m

def make_tempered_glass_mat(name):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (0.93, 0.95, 0.97, 1.0)
    glass = nt.nodes.new("ShaderNodeBsdfPrincipled")
    glass.inputs["Base Color"].default_value = (0.76, 0.80, 0.85, 1.0)
    glass.inputs["Transmission Weight"].default_value = 0.96
    glass.inputs["IOR"].default_value = 1.52
    if "Coat Weight" in glass.inputs:
        glass.inputs["Coat Weight"].default_value = 0.55
        glass.inputs["Coat Roughness"].default_value = 0.02
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 34.0
    ns.inputs["Detail"].default_value = 6.0
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.36
    mr.inputs["From Max"].default_value = 0.74
    mr.inputs["To Min"].default_value = 0.008
    mr.inputs["To Max"].default_value = 0.042
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], glass.inputs["Roughness"])
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"])
    nt.links.new(glass.outputs["BSDF"], mix.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return m

def make_infinity_lens_mat(name):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (0.85, 0.88, 0.92, 1.0)
    gl = nt.nodes.new("ShaderNodeBsdfPrincipled")
    gl.inputs["Base Color"].default_value = (0.12, 0.14, 0.18, 1.0)
    gl.inputs["Transmission Weight"].default_value = 0.78
    gl.inputs["Metallic"].default_value = 0.18
    gl.inputs["Roughness"].default_value = 0.02
    gl.inputs["IOR"].default_value = 1.54
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"])
    nt.links.new(gl.outputs["BSDF"], mix.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return m

def make_calibrated_oled_mat(name, img_filename, cam_strength=1.24, gi_strength=2.4,
                             gamma_comp=0.94, sat_comp=1.08, coat=0.30, rough=0.022,
                             kinetic_shimmer=False, shimmer_min_u=0.40, phase=0.28):
    # Flagship Glossy QD-OLED Shader (True infinite black #000000 substrate + crisp glossy anti-reflective coat +
    # Is Camera Ray split for 1:1 ground-truth natural color under AgX Base Contrast + optional live kinetic energy
    # shimmer for the curved anime CPU OLED & anime Mini-Bar OLED!)
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.name = "ScreenTex"
    img_path = os.path.join(TEX_DIR, img_filename)
    img = bpy.data.images.load(img_path, check_existing=True)
    img.colorspace_settings.name = "sRGB"
    tex.image = img
    tex.extension = "CLIP"

    gam = nt.nodes.new("ShaderNodeGamma")
    gam.inputs["Gamma"].default_value = gamma_comp
    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Saturation"].default_value = sat_comp
    hsv.inputs["Value"].default_value = 1.0
    nt.links.new(tex.outputs["Color"], gam.inputs["Color"])
    nt.links.new(gam.outputs["Color"], hsv.inputs["Color"])

    # Camera Ray Shader: True Infinite-Black Anti-Reflective Glossy QD-OLED Glass
    cam_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    cam_bsdf.inputs["Base Color"].default_value = (0.0004, 0.0004, 0.0007, 1.0)
    cam_bsdf.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in cam_bsdf.inputs:
        cam_bsdf.inputs["Specular IOR Level"].default_value = 0.14
    if "Coat Weight" in cam_bsdf.inputs:
        cam_bsdf.inputs["Coat Weight"].default_value = coat
        cam_bsdf.inputs["Coat Roughness"].default_value = 0.020
        cam_bsdf.inputs["Coat IOR"].default_value = 1.50
    nt.links.new(hsv.outputs["Color"], cam_bsdf.inputs["Emission Color"])

    if kinetic_shimmer:
        # Animated traveling OLED energy glint sweeping across the anime katana / sakura trails synced to WavePhase!
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
        ph = nt.nodes.new("ShaderNodeValue"); ph.name = "WavePhase"
        ph.outputs[0].default_value = phase
        # Mask so shimmer enhances the glowing right blade/trails (UV.x > shimmer_min_u) without washing faces!
        mask = nt.nodes.new("ShaderNodeMapRange"); mask.clamp = True
        mask.inputs["From Min"].default_value = shimmer_min_u
        mask.inputs["From Max"].default_value = shimmer_min_u + 0.14
        mask.inputs["To Min"].default_value = 0.15
        mask.inputs["To Max"].default_value = 1.0
        nt.links.new(sep.outputs["X"], mask.inputs["Value"])

        sub_p = nt.nodes.new("ShaderNodeMath"); sub_p.operation = "SUBTRACT"
        nt.links.new(sep.outputs["X"], sub_p.inputs[0])
        nt.links.new(ph.outputs[0], sub_p.inputs[1])
        comet = _add_comet_envelope(nt, sub_p.outputs["Value"], tail_start=0.52, peak_pos=0.90, tail_pow=2.6)

        mul_m = nt.nodes.new("ShaderNodeMath"); mul_m.operation = "MULTIPLY"
        nt.links.new(comet, mul_m.inputs[0])
        nt.links.new(mask.outputs["Result"], mul_m.inputs[1])

        # Modulates emission cleanly from cam_strength (1.0x) up to 1.55x along the moving katana/petal glint!
        boost = nt.nodes.new("ShaderNodeMapRange")
        boost.inputs["From Min"].default_value = 0.0; boost.inputs["From Max"].default_value = 1.0
        boost.inputs["To Min"].default_value = cam_strength; boost.inputs["To Max"].default_value = cam_strength * 1.52
        nt.links.new(mul_m.outputs["Value"], boost.inputs["Value"])
        nt.links.new(boost.outputs["Result"], cam_bsdf.inputs["Emission Strength"])
    else:
        cam_bsdf.inputs["Emission Strength"].default_value = cam_strength

    # GI / Glossy bounce shader
    gi_em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(tex.outputs["Color"], gi_em.inputs["Color"])
    gi_em.inputs["Strength"].default_value = gi_strength

    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
    nt.links.new(gi_em.outputs["Emission"], mix.inputs[1])
    nt.links.new(cam_bsdf.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return m

def load_polyhaven_pbr_from_disk(asset_id, mat_name, dark_mult=0.30, sat_mult=0.88, rough_mult=0.65,
                                 uv_scale=(2.4, 2.4, 1.0), coat=0.0, coat_rough=0.14, normal_str=0.85,
                                 use_box_proj=False):
    # Automatically loads 4K Poly Haven PBR maps when cached, falling back cleanly to 2K!
    chosen_res, folder = None, None
    for res in ("4k", "2k"):
        cand = os.path.join(POLY_CACHE_ROOT, asset_id, res)
        if os.path.isdir(cand) and any(os.path.exists(os.path.join(cand, f"{asset_id}_diff_{res}{e}")) for e in (".jpg", ".png")):
            chosen_res, folder = res, cand
            break

    if not folder:
        print(f"WARN: Missing cached Poly Haven map for {asset_id}", flush=True)
        return make_pbr_mat(mat_name, (0.04, 0.035, 0.035), 0.0, 0.35, 0.55)

    def find_map(suf):
        for ext in (".jpg", ".png"):
            p = os.path.join(folder, f"{asset_id}_{suf}_{chosen_res}{ext}")
            if os.path.exists(p):
                return p
        return None

    diff_p, rough_p, nor_p = find_map("diff"), find_map("rough"), find_map("nor_gl")
    print(f"PBR [{mat_name}] loaded {asset_id} @ {chosen_res.upper()}", flush=True)

    m = bpy.data.materials.new(mat_name)
    m.use_fake_user = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    if coat > 0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = coat_rough

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = uv_scale
    nt.links.new(tc.outputs["Object" if use_box_proj else "UV"], mp.inputs["Vector"])

    td = nt.nodes.new("ShaderNodeTexImage")
    idiff = bpy.data.images.load(diff_p, check_existing=True)
    idiff.colorspace_settings.name = "sRGB"
    td.image = idiff
    if use_box_proj:
        td.projection = "BOX"
        td.projection_blend = 0.25
    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Value"].default_value = dark_mult
    hsv.inputs["Saturation"].default_value = sat_mult
    nt.links.new(mp.outputs["Vector"], td.inputs["Vector"])
    nt.links.new(td.outputs["Color"], hsv.inputs["Color"])
    nt.links.new(hsv.outputs["Color"], bsdf.inputs["Base Color"])

    if rough_p:
        tr = nt.nodes.new("ShaderNodeTexImage")
        ir = bpy.data.images.load(rough_p, check_existing=True)
        ir.colorspace_settings.name = "Non-Color"
        tr.image = ir
        if use_box_proj:
            tr.projection = "BOX"
            tr.projection_blend = 0.25
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = rough_mult
        mul.use_clamp = True
        nt.links.new(mp.outputs["Vector"], tr.inputs["Vector"])
        nt.links.new(tr.outputs["Color"], mul.inputs[0])
        nt.links.new(mul.outputs["Value"], bsdf.inputs["Roughness"])

    if nor_p:
        tn = nt.nodes.new("ShaderNodeTexImage")
        inor = bpy.data.images.load(nor_p, check_existing=True)
        inor.colorspace_settings.name = "Non-Color"
        tn.image = inor
        if use_box_proj:
            tn.projection = "BOX"
            tn.projection_blend = 0.25
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = normal_str
        nt.links.new(mp.outputs["Vector"], tn.inputs["Vector"])
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m

# ---------- BUILD FLAGSHIP 1000R CURVED 32" 4K QD-OLED MONITOR & ANIME MINI-BAR OLED ----------
def build_curved_monitor(center_x, center_y, center_z, mats):
    col = "Col_Monitor"
    piv = bpy.data.objects.new("Monitor_Root", None)
    piv.location = Vector((center_x, center_y, center_z))
    link_obj(piv, col)

    # Flagship 1000R Curved 32" 16:9 4K QD-OLED (exact 0.720m arc length x 0.405m H -> exact 16:9 fit!)
    W, H, R, segs_x = 0.720, 0.405, 1.05, 64

    # 1. Curved Glossy 4K QD-OLED Glass Panel facing -Y
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    v_bot, v_top = [], []
    for i in range(segs_x + 1):
        u = i / segs_x
        x_flat = (u - 0.5) * W
        theta = x_flat / R
        x = R * math.sin(theta)
        y = -R * (1.0 - math.cos(theta))
        v_bot.append(bm.verts.new((x, y, -H * 0.5)))
        v_top.append(bm.verts.new((x, y, +H * 0.5)))
    for i in range(segs_x):
        f = bm.faces.new((v_bot[i], v_bot[i + 1], v_top[i + 1], v_top[i]))
        u0, u1 = i / segs_x, (i + 1) / segs_x
        f.loops[0][uv_layer].uv = (u0, 0.0)
        f.loops[1][uv_layer].uv = (u1, 0.0)
        f.loops[2][uv_layer].uv = (u1, 1.0)
        f.loops[3][uv_layer].uv = (u0, 1.0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bm.faces[0].normal.y > 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    scr_mesh = bpy.data.meshes.new("Monitor_Screen")
    bm.to_mesh(scr_mesh)
    bm.free()
    scr = bpy.data.objects.new("Monitor_Screen", scr_mesh)
    scr.parent = piv
    scr.data.materials.append(mats["oled"])
    link_obj(scr, col)
    set_smooth(scr)

    # 2. Razor-Thin 4mm Frameless QD-OLED Bezel + Sculpted Anodized Rear Chassis
    bm2 = bmesh.new()
    bw_l, bw_r, bw_t, bw_b = 0.0045, 0.0045, 0.0045, 0.011
    W2, H2 = W + bw_l + bw_r, H + bw_t + bw_b
    z_off = (bw_t - bw_b) * 0.5
    front_b, front_t, back_b, back_t = [], [], [], []
    for i in range(segs_x + 1):
        u = i / segs_x
        x_flat = (u - 0.5) * W2
        theta = x_flat / R
        x = R * math.sin(theta)
        y_f = -R * (1.0 - math.cos(theta)) + 0.0018
        y_b = y_f + 0.016 + 0.018 * math.cos(math.pi * (u - 0.5))
        front_b.append(bm2.verts.new((x, y_f, -H2 * 0.5 + z_off)))
        front_t.append(bm2.verts.new((x, y_f, +H2 * 0.5 + z_off)))
        back_b.append(bm2.verts.new((x, y_b, -H2 * 0.5 + z_off)))
        back_t.append(bm2.verts.new((x, y_b, +H2 * 0.5 + z_off)))
    for i in range(segs_x):
        bm2.faces.new((front_b[i], front_b[i + 1], front_t[i + 1], front_t[i]))
        bm2.faces.new((back_b[i + 1], back_b[i], back_t[i], back_t[i + 1]))
        bm2.faces.new((front_t[i], front_t[i + 1], back_t[i + 1], back_t[i]))
        bm2.faces.new((back_b[i], back_b[i + 1], front_b[i + 1], front_b[i]))
    bm2.faces.new((back_b[0], front_b[0], front_t[0], back_t[0]))
    bm2.faces.new((front_b[-1], back_b[-1], back_t[-1], front_t[-1]))
    bmesh.ops.recalc_face_normals(bm2, faces=bm2.faces)
    body_mesh = bpy.data.meshes.new("Monitor_Body")
    bm2.to_mesh(body_mesh)
    bm2.free()
    body = bpy.data.objects.new("Monitor_Body", body_mesh)
    body.parent = piv
    body.data.materials.append(mats["dark_alu"])
    link_obj(body, col)
    add_bevel(body, width=0.0018, segments=2)

    make_box("Monitor_PowerLED", (0.012, 0.0022, 0.0018), (0.0, 0.001, -H * 0.5 - 0.0055), col, mats["led_accent"], bevel=0.0004, parent=piv)
    make_ring_mesh("Monitor_RearHalo", 0.145, 0.135, 0.006, (0.0, 0.036, 0.0), col, mats["case_rail_wave"], rot=(math.radians(90), 0, 0), segs=40, parent=piv)

    # Articulated Desk-Clamp Monitor Arm + routed braided cables (flush to new Y=0.540 desk rear!)
    desk_z_rel = 0.750 - center_z
    arm_y_rel = 0.515 - center_y
    make_box("Monitor_VESA", (0.115, 0.018, 0.115), (0.0, 0.042, 0.0), col, mats["gunmetal"], bevel=0.003, parent=piv)
    make_cyl("Monitor_Arm_Post", 0.022, abs(desk_z_rel) + 0.05, (0.0, arm_y_rel, desk_z_rel * 0.5 + 0.02), col, mats["dark_alu"], parent=piv)
    make_box("Monitor_Arm_Clamp", (0.095, 0.070, 0.030), (0.0, arm_y_rel, desk_z_rel + 0.015), col, mats["gunmetal"], bevel=0.004, parent=piv)
    make_curve_tube("Monitor_Arm_Link", [(0.0, arm_y_rel, 0.02), (0.0, (arm_y_rel + 0.05) * 0.5, 0.04), (0.0, 0.048, 0.0)], 0.016, col, mats["dark_alu"], parent=piv)
    make_curve_tube("Monitor_Cable_DP", [(-0.04, 0.032, -0.09), (-0.02, 0.14, -0.14), (0.02, arm_y_rel - 0.02, desk_z_rel + 0.04), (0.04, arm_y_rel + 0.02, desk_z_rel - 0.04)], 0.0042, col, mats["braided_black"], parent=piv)

    # Top BenQ-style Asymmetric Monitor Light Bar (positioned cleanly forward of 1000R top curve!)
    lb_z = H * 0.5 + 0.022
    make_cyl("Monitor_LightBar_Tube", 0.010, 0.44, (0.0, -0.038, lb_z), col, mats["dark_alu"], rot=(0, math.radians(90), 0), verts=28, bevel=0.002, parent=piv)
    make_box("Monitor_LightBar_Clamp", (0.052, 0.062, 0.020), (0.0, -0.004, lb_z - 0.004), col, mats["gunmetal"], bevel=0.003, parent=piv)
    make_box("Monitor_LightBar_Diffuser", (0.40, 0.006, 0.0020), (0.0, -0.041, lb_z - 0.0092), col, mats["led_task"], bevel=0.0004, parent=piv)

    # 3. SLEEK EDGE-TO-EDGE 4K LIVE PORTFOLIO ULTRA-WIDE OLED MINI-BAR (0.420m x 0.096m)
    mb_piv = bpy.data.objects.new("MiniBar_Root", None)
    mb_piv.location = Vector((center_x, 0.185, 0.794))
    mb_piv.rotation_euler = Euler((math.radians(-22), 0, 0), "XYZ")
    link_obj(mb_piv, col)
    make_box("MiniBar_Body", (0.428, 0.011, 0.102), (0, 0.0055, 0), col, mats["dark_alu"], bevel=0.0025, parent=mb_piv)
    bm3 = bmesh.new()
    uv3 = bm3.loops.layers.uv.new("UVMap")
    mw, mh = 0.420, 0.096
    f3 = bm3.faces.new((
        bm3.verts.new((-mw/2, -0.0006, -mh/2)),
        bm3.verts.new((+mw/2, -0.0006, -mh/2)),
        bm3.verts.new((+mw/2, -0.0006, +mh/2)),
        bm3.verts.new((-mw/2, -0.0006, +mh/2)),
    ))
    for lp, uv_co in zip(f3.loops, ((0,0),(1,0),(1,1),(0,1))):
        lp[uv3].uv = uv_co
    bmesh.ops.recalc_face_normals(bm3, faces=bm3.faces)
    if bm3.faces[0].normal.y > 0:
        bmesh.ops.reverse_faces(bm3, faces=bm3.faces)
    mb_mesh = bpy.data.meshes.new("MiniBar_Screen")
    bm3.to_mesh(mb_mesh)
    bm3.free()
    mb_scr = bpy.data.objects.new("MiniBar_Screen", mb_mesh)
    mb_scr.parent = mb_piv
    mb_scr.data.materials.append(mats["minibar"])
    link_obj(mb_scr, col)
    make_box("MiniBar_Stand", (0.18, 0.044, 0.007), (center_x, 0.174, 0.7575), col, mats["gunmetal"], bevel=0.002)
    return piv

# ---------- LIAN LI UNI FAN SL-INF / TL WITH 3-LAYER INFINITY SIDE MIRROR & TRAVELING WAVE! ----------
def build_unifan_inf(name, loc, rot, radius, col, mats, parent, show_side_strips=True):
    fp = bpy.data.objects.new(name, None)
    fp.location = Vector(loc)
    fp.rotation_euler = Euler(rot, "XYZ")
    fp.parent = parent
    link_obj(fp, col)

    sz = radius * 2.04
    thick = 0.026
    hs = sz * 0.5
    cham = 0.017

    bm = bmesh.new()
    r_bore = radius * 0.92
    oct_pts = [
        ( hs,  hs - cham), ( hs - cham,  hs),
        (-hs + cham,  hs), (-hs,  hs - cham),
        (-hs, -hs + cham), (-hs + cham, -hs),
        ( hs - cham, -hs), ( hs, -hs + cham),
    ]
    perim = []
    for k in range(8):
        p0 = Vector(oct_pts[k])
        p1 = Vector(oct_pts[(k + 1) % 8])
        for s in range(4):
            p = p0.lerp(p1, s / 4.0)
            perim.append((p.x, p.y))
    hz = thick * 0.5
    ot, ob, it, ib = [], [], [], []
    for px, py in perim:
        ang = math.atan2(py, px)
        ot.append(bm.verts.new((px, py, +hz)))
        ob.append(bm.verts.new((px, py, -hz)))
        it.append(bm.verts.new((math.cos(ang) * r_bore, math.sin(ang) * r_bore, +hz)))
        ib.append(bm.verts.new((math.cos(ang) * r_bore, math.sin(ang) * r_bore, -hz)))
    n_p = len(perim)
    for i in range(n_p):
        j = (i + 1) % n_p
        bm.faces.new((ot[i], ot[j], it[j], it[i]))
        bm.faces.new((ib[i], ib[j], ob[j], ob[i]))
        bm.faces.new((ob[i], ob[j], ot[j], ot[i]))
        bm.faces.new((it[i], it[j], ib[j], ib[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    fm = bpy.data.meshes.new(f"{name}_Frame")
    bm.to_mesh(fm)
    bm.free()
    fo = bpy.data.objects.new(f"{name}_Frame", fm)
    fo.parent = fp
    fo.data.materials.append(mats["dark_pbt"])
    link_obj(fo, col)
    add_bevel(fo, width=0.0014, segments=2)

    # ACCURATE TRAVELING-WAVE CHAMFER LINES + 3-LAYER INFINITY-MIRROR SIDE CHANNELS (matches reference photo!)
    if show_side_strips:
        for sx in (-1, 1):
            make_box(f"{name}_SideLine_{sx}", (0.0018, sz - cham * 2.1, 0.0018), (sx * (hs - 0.002), 0, hz + 0.0005), col, mats["fan_rail_wave"], bevel=0.0002, parent=fp)
            # Recessed dark mirror side channel with 3 parallel receding infinity lines!
            make_box(f"{name}_SideBezel_{sx}", (0.0026, sz * 0.74, 0.015), (sx * (hs + 0.0004), 0, 0), col, mats["dark_alu"], bevel=0.0005, parent=fp)
            for z_off_i, z_off in enumerate((-0.0044, 0.0, 0.0044)):
                line_len = sz * (0.64 - abs(z_off_i - 1) * 0.05)
                make_box(f"{name}_SideInfRail_{sx}_{z_off_i}", (0.0014, line_len, 0.0015), (sx * (hs + 0.0016), 0, z_off), col, mats["fan_rail_wave"], bevel=0.0002, parent=fp)
            for sy in (-1, 1):
                cx = sx * (hs - cham * 0.52)
                cy = sy * (hs - cham * 0.52)
                ang = math.radians(-45 if (sx * sy > 0) else 45)
                make_box(f"{name}_ChamLine_{sx}_{sy}", (cham * 1.18, 0.0018, 0.0018), (cx, cy, hz + 0.0005), col, mats["fan_rail_wave"], rot=(0, 0, ang), bevel=0.0002, parent=fp)

    bm_b = bmesh.new()
    n_blades = 7
    r_hub = radius * 0.34
    for k in range(n_blades):
        a0 = 2.0 * math.pi * k / n_blades
        r_steps = [r_hub * 0.95, radius * 0.58, radius * 0.88]
        rings = []
        for idx_r, rr in enumerate(r_steps):
            twist = 0.08 * idx_r
            span = 0.54 - 0.06 * idx_r
            v_lead = bm_b.verts.new((math.cos(a0 + twist) * rr, math.sin(a0 + twist) * rr, -0.006 + 0.001 * idx_r))
            v_mid  = bm_b.verts.new((math.cos(a0 + twist + span*0.5) * rr, math.sin(a0 + twist + span*0.5) * rr, 0.001))
            v_trail= bm_b.verts.new((math.cos(a0 + twist + span) * rr, math.sin(a0 + twist + span) * rr, +0.006 - 0.001 * idx_r))
            rings.append((v_lead, v_mid, v_trail))
        for i in range(2):
            bm_b.faces.new((rings[i][0], rings[i+1][0], rings[i+1][1], rings[i][1]))
            bm_b.faces.new((rings[i][1], rings[i+1][1], rings[i+1][2], rings[i][2]))
    bmesh.ops.recalc_face_normals(bm_b, faces=bm_b.faces)
    bm_mesh = bpy.data.meshes.new(f"{name}_Blades")
    bm_b.to_mesh(bm_mesh)
    bm_b.free()
    bo = bpy.data.objects.new(f"{name}_Blades", bm_mesh)
    bo.parent = fp
    bo.data.materials.append(mats["blade_matte_black"])
    bo.modifiers.new("Solidify", "SOLIDIFY").thickness = 0.0018
    link_obj(bo, col)
    set_smooth(bo)

    make_cyl(f"{name}_HubBody", r_hub, 0.012, (0, 0, -0.006), col, mats["dark_alu"], verts=32, bevel=0.001, parent=fp)
    make_ring_mesh(f"{name}_HubRim", r_hub, r_hub * 0.87, 0.011, (0, 0, 0.0055), col, mats["dark_alu"], segs=32, parent=fp)
    make_cyl(f"{name}_HubMirrorBack", r_hub * 0.86, 0.001, (0, 0, 0.0006), col, mats["chrome_dark"], verts=28, bevel=0, parent=fp)
    px_dir, py_dir = math.sin(math.radians(38)), math.cos(math.radians(38))
    for layer in range(4):
        depth_z = 0.0094 - layer * 0.0022
        scale_f = 1.0 - layer * 0.14
        bar_len = r_hub * 1.28 * scale_f
        for off in (-0.0072, -0.0036, 0.0, 0.0036, 0.0072):
            if layer >= 2 and abs(off) > 0.004:
                continue
            make_box(
                f"{name}_InfLine_{layer}_{off:.4f}",
                (bar_len, 0.0010 * scale_f, 0.0005),
                (off * scale_f * px_dir, off * scale_f * py_dir, depth_z),
                col, mats["led_inf_core"] if layer < 2 else mats["led_inf_dim"],
                rot=(0, 0, math.radians(-38)), bevel=0, parent=fp
            )
    make_cyl(f"{name}_HubGlass", r_hub * 0.87, 0.0012, (0, 0, 0.0108), col, mats["inf_glass"], verts=32, bevel=0.0003, parent=fp)
    return fp

# ---------- BUILD FLAGSHIP TILTED VERTICAL TRIPLE-FAN RTX GPU ----------
def build_flagship_gpu(loc, tilt_deg, col, mats, parent):
    gp = bpy.data.objects.new("PC_GPU_Root", None)
    gp.location = Vector(loc)
    gp.rotation_euler = Euler((math.radians(-tilt_deg), 0, 0), "XYZ")
    gp.parent = parent
    link_obj(gp, col)

    L, H, T = 0.326, 0.136, 0.056
    make_box("PC_GPU_Backplate", (0.006, L - 0.004, H - 0.004), (T * 0.5 - 0.003, 0, 0), col, mats["dark_alu"], bevel=0.0015, parent=gp)
    make_box("PC_GPU_FinBlock", (T - 0.022, L - 0.016, H - 0.014), (0.006, 0, 0), col, mats["heatsink_metal"], bevel=0.001, parent=gp)
    for hp_i in range(4):
        make_cyl(f"PC_GPU_Heatpipe_{hp_i}", 0.0035, L - 0.04, (0.002 + (hp_i - 1.5) * 0.008, 0, H * 0.5 - 0.010), col, mats["chrome_dark"], rot=(math.radians(90), 0, 0), verts=16, bevel=0, parent=gp)

    bay_w = 0.102
    r_hole = 0.0455
    plate_thick = 0.014
    x_front = -T * 0.5
    bm_sh = bmesh.new()
    for b_idx, cy in enumerate((-bay_w, 0.0, bay_w)):
        y_lo = cy - bay_w * 0.5 - (0.010 if b_idx == 0 else 0.0)
        y_hi = cy + bay_w * 0.5 + (0.010 if b_idx == 2 else 0.0)
        z_lo, z_hi = -H * 0.5, +H * 0.5
        segs = 32
        f_out, f_in, b_out, b_in = [], [], [], []
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            dy, dz = math.cos(ang), math.sin(ang)
            t_y = ((y_hi - cy) / dy if dy > 1e-6 else ((y_lo - cy) / dy if dy < -1e-6 else 1e9))
            t_z = ((z_hi) / dz if dz > 1e-6 else ((z_lo) / dz if dz < -1e-6 else 1e9))
            t_hit = min(t_y, t_z)
            oy, oz = cy + dy * t_hit, dz * t_hit
            iy, iz = cy + dy * r_hole, dz * r_hole
            f_out.append(bm_sh.verts.new((x_front, oy, oz)))
            f_in.append(bm_sh.verts.new((x_front, iy, iz)))
            b_out.append(bm_sh.verts.new((x_front + plate_thick, oy, oz)))
            b_in.append(bm_sh.verts.new((x_front + plate_thick, iy, iz)))
        for s in range(segs):
            sn = (s + 1) % segs
            bm_sh.faces.new((f_out[s], f_out[sn], f_in[sn], f_in[s]))
            bm_sh.faces.new((b_in[s], b_in[sn], b_out[sn], b_out[s]))
            bm_sh.faces.new((f_in[s], f_in[sn], b_in[sn], b_in[s]))
            bm_sh.faces.new((b_out[s], b_out[sn], f_out[sn], f_out[s]))
    bmesh.ops.remove_doubles(bm_sh, verts=bm_sh.verts, dist=0.0005)
    bmesh.ops.recalc_face_normals(bm_sh, faces=bm_sh.faces)
    sh_mesh = bpy.data.meshes.new("PC_GPU_ShroudFront")
    bm_sh.to_mesh(sh_mesh)
    bm_sh.free()
    sh_obj = bpy.data.objects.new("PC_GPU_ShroudFront", sh_mesh)
    sh_obj.parent = gp
    sh_obj.data.materials.append(mats["dark_pbt"])
    link_obj(sh_obj, col)
    add_bevel(sh_obj, width=0.0022, segments=2)

    make_box("PC_GPU_TopWrap", (T - 0.006, L, 0.008), (0.002, 0, H * 0.5 - 0.003), col, mats["dark_alu"], bevel=0.002, parent=gp)
    make_box("PC_GPU_BotWrap", (T - 0.006, L, 0.008), (0.002, 0, -H * 0.5 + 0.003), col, mats["dark_alu"], bevel=0.002, parent=gp)

    # Moving-wave corner L-lines + bottom GPU lightbar!
    for l_i in range(3):
        y_line = -L * 0.5 + 0.008 + l_i * 0.0055
        z_len = 0.044 - l_i * 0.008
        make_box(f"PC_GPU_CornerL_{l_i}", (0.0022, 0.0018, z_len), (x_front - 0.0006, y_line, H * 0.5 - 0.012 - z_len * 0.5), col, mats["case_rail_wave"], bevel=0.0003, parent=gp)
    make_box("PC_GPU_BotLightbar", (0.004, L * 0.58, 0.0032), (x_front - 0.001, 0.038, -H * 0.5 - 0.008), col, mats["case_rail_wave"], bevel=0.0004, parent=gp)

    for g_idx, cy in enumerate((-bay_w, 0.0, bay_w)):
        f_root = bpy.data.objects.new(f"PC_GPU_Fan_{g_idx}", None)
        f_root.location = Vector((x_front + 0.009, cy, 0.0))
        f_root.parent = gp
        link_obj(f_root, col)

        make_cyl(f"PC_GPU_Hub_{g_idx}", 0.0155, 0.012, (0, 0, 0), col, mats["chrome_dark"], rot=(0, math.radians(-90), 0), verts=28, bevel=0.0015, parent=f_root)
        make_ring_mesh(f"PC_GPU_HubLED_{g_idx}", 0.019, 0.015, 0.008, (0.001, 0, 0), col, mats["led_gpu_core"], rot=(0, math.radians(-90), 0), segs=28, parent=f_root)

        bm_gb = bmesh.new()
        n_b = 11
        for k in range(n_b):
            a0 = 2.0 * math.pi * k / n_b + g_idx * 0.35
            r_steps = [0.015, 0.029, 0.043]
            rings = []
            for ir, rr in enumerate(r_steps):
                tw = 0.16 * ir
                sp = 0.54 - 0.04 * ir
                v0 = bm_gb.verts.new((-0.0045 + 0.0005*ir, math.cos(a0 + tw)*rr, math.sin(a0 + tw)*rr))
                v1 = bm_gb.verts.new(( 0.0005,              math.cos(a0 + tw + sp*0.5)*rr, math.sin(a0 + tw + sp*0.5)*rr))
                v2 = bm_gb.verts.new((+0.0048 - 0.0005*ir, math.cos(a0 + tw + sp)*rr, math.sin(a0 + tw + sp)*rr))
                rings.append((v0, v1, v2))
            for i in range(2):
                bm_gb.faces.new((rings[i][0], rings[i+1][0], rings[i+1][1], rings[i][1]))
                bm_gb.faces.new((rings[i][1], rings[i+1][1], rings[i+1][2], rings[i][2]))
        bmesh.ops.recalc_face_normals(bm_gb, faces=bm_gb.faces)
        gbm = bpy.data.meshes.new(f"PC_GPU_Blades_{g_idx}")
        bm_gb.to_mesh(gbm)
        bm_gb.free()
        gbo = bpy.data.objects.new(f"PC_GPU_Blades_{g_idx}", gbm)
        gbo.parent = f_root
        gbo.data.materials.append(mats["gpu_blade_radial"])
        gbo.modifiers.new("Solidify", "SOLIDIFY").thickness = 0.0018
        link_obj(gbo, col)
        set_smooth(gbo)

    make_box("PC_GPU_Bracket", (0.030, 0.16, 0.048), (0.012, 0.02, -H * 0.5 - 0.025), col, mats["dark_alu"], bevel=0.002, parent=gp)
    return gp

# ---------- BUILD TRYX PANORAMA 360 90-DEGREE L-CURVED 4K ANIME OLED BLOCK ----------
def build_tryx_panorama_aio(loc, col, mats, parent):
    ap = bpy.data.objects.new("PC_AIO_Root", None)
    ap.location = Vector(loc)
    ap.parent = parent
    link_obj(ap, col)

    # Bold flagship TRYX Panorama 6.5" curved AMOLED proportions matching media_1798784811234_29298247.jpg!
    w_left, w_front, r_bend, H = 0.104, 0.056, 0.017, 0.074
    make_box("PC_AIO_PumpCore", (w_front + r_bend - 0.004, w_left + r_bend - 0.004, H - 0.002),
             ((w_front + r_bend) * 0.5 + 0.002, (w_left + r_bend) * 0.5 + 0.002, 0),
             col, mats["dark_alu"], bevel=0.004, parent=ap)

    pts = []
    for i in range(12):
        t = i / 12.0
        pts.append((0.0, r_bend + w_left * (1.0 - t)))
    for i in range(19):
        a = math.pi + (math.pi * 0.5) * (i / 18.0)
        pts.append((r_bend + r_bend * math.cos(a), r_bend + r_bend * math.sin(a)))
    for i in range(1, 10):
        t = i / 9.0
        pts.append((r_bend + w_front * t, 0.0))

    arc = [0.0]
    for i in range(1, len(pts)):
        arc.append(arc[-1] + math.hypot(pts[i][0] - pts[i-1][0], pts[i][1] - pts[i-1][1]))
    total_len = arc[-1]

    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.new("UVMap")
    vb, vt = [], []
    for x, y in pts:
        vb.append(bm.verts.new((x, y, -H * 0.5)))
        vt.append(bm.verts.new((x, y, +H * 0.5)))
    for i in range(len(pts) - 1):
        f = bm.faces.new((vb[i], vb[i+1], vt[i+1], vt[i]))
        u0, u1 = arc[i] / total_len, arc[i+1] / total_len
        f.loops[0][uv_l].uv = (u0, 0.0)
        f.loops[1][uv_l].uv = (u1, 0.0)
        f.loops[2][uv_l].uv = (u1, 1.0)
        f.loops[3][uv_l].uv = (u0, 1.0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bm.faces[0].normal.x > 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    am = bpy.data.meshes.new("PC_AIO_CurvedAMOLED")
    bm.to_mesh(am)
    bm.free()
    ao = bpy.data.objects.new("PC_AIO_CurvedAMOLED", am)
    ao.parent = ap
    ao.data.materials.append(mats["aio_lcd"])
    link_obj(ao, col)
    set_smooth(ao)

    # Top glowing L-curved collar trim (synced to traveling rail wave!)
    top_pts_3d = [(x - 0.0005, y - 0.0005, H * 0.5 + 0.0014) for (x, y) in pts[::2]]
    make_curve_tube("PC_AIO_TopTrimLED", top_pts_3d, 0.0013, col, mats["case_rail_wave"], parent=ap, bevel_res=3)
    return ap

# ---------- BUILD 3D HEXAGONAL HONEYCOMB VENT PANEL ----------
def build_hex_vent_panel(name, loc, width_x, height_z, col, mats, parent):
    bm = bmesh.new()
    hex_r = 0.0068
    dx = hex_r * 1.78
    dz = hex_r * 1.54
    cols = int(width_x / dx)
    rows = int(height_z / dz)
    thick = 0.0022
    strut = 0.0016
    for r in range(rows):
        for c in range(cols):
            cx = -width_x * 0.5 + (c + 0.5 * (r % 2)) * dx
            cz = -height_z * 0.5 + r * dz
            if abs(cx) > width_x * 0.48 or abs(cz) > height_z * 0.48:
                continue
            ro = hex_r * 0.96
            ri = hex_r * 0.96 - strut
            fo, fi, bo, bi = [], [], [], []
            for k in range(6):
                a = math.radians(60 * k + 30)
                ca, sa = math.cos(a), math.sin(a)
                fo.append(bm.verts.new((cx + ca * ro, -thick * 0.5, cz + sa * ro)))
                fi.append(bm.verts.new((cx + ca * ri, -thick * 0.5, cz + sa * ri)))
                bo.append(bm.verts.new((cx + ca * ro, +thick * 0.5, cz + sa * ro)))
                bi.append(bm.verts.new((cx + ca * ri, +thick * 0.5, cz + sa * ri)))
            for k in range(6):
                kn = (k + 1) % 6
                bm.faces.new((fo[k], fo[kn], fi[kn], fi[k]))
                bm.faces.new((bi[k], bi[kn], bo[kn], bo[k]))
                bm.faces.new((fi[k], fi[kn], bi[kn], bi[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    hm = bpy.data.meshes.new(name)
    bm.to_mesh(hm)
    bm.free()
    ho = bpy.data.objects.new(name, hm)
    ho.location = Vector(loc)
    ho.parent = parent
    ho.data.materials.append(mats["dark_alu"])
    link_obj(ho, col)
    return ho

# ---------- BUILD LIAN LI STRIMER PLUS V2 MULTI-LANE STAGGERED METEOR RIBBON ----------
def build_strimer_ribbon(name, centerline_pts, n_ribs, rib_pitch, rib_radius, normal_axis, col, mats, parent, base_lane_shift=0.0):
    # Groups ribs into 4 distinct staggered meteor-packet channels (exact L-Connect 3 Meteor/Runway accuracy!)
    # Each lane's UV.x is shifted so separate bright comet packets race independently across the frosted silicone strips!
    lane_pattern = (0.00, 0.24, 0.54, 0.78)
    comb_indices = [0.26, 0.74]
    for r_i in range(n_ribs):
        off_s = (r_i - (n_ribs - 1) * 0.5) * rib_pitch
        off_vec = Vector(normal_axis) * off_s
        # Group every 3 ribs into a channel + micro-stagger inside group
        lane_idx = min(3, int(r_i * 4 / max(1, n_ribs)))
        u_shift = base_lane_shift + lane_pattern[lane_idx] + (r_i % 3) * 0.018

        p0, p1, p2, p3 = [Vector(p) + off_vec for p in centerline_pts]
        segs = 30
        ring_segs = 8
        bm = bmesh.new()
        uv = bm.loops.layers.uv.new("UVMap")
        rings = []
        for s in range(segs + 1):
            t = s / segs
            u = 1.0 - t
            pos = (u**3)*p0 + 3*(u**2)*t*p1 + 3*u*(t**2)*p2 + (t**3)*p3
            tan = (3*(u**2)*(p1-p0) + 6*u*t*(p2-p1) + 3*(t**2)*(p3-p2)).normalized()
            ref = Vector((0, 0, 1)) if abs(tan.z) < 0.9 else Vector((1, 0, 0))
            n1 = tan.cross(ref).normalized()
            n2 = tan.cross(n1).normalized()
            ring = []
            for k in range(ring_segs):
                a = 2.0 * math.pi * k / ring_segs
                pt = pos + (n1 * math.cos(a) + n2 * math.sin(a)) * rib_radius
                ring.append(bm.verts.new(pt))
            rings.append((t + u_shift, ring))
        for s in range(segs):
            t0, r0 = rings[s]
            t1, r1 = rings[s + 1]
            for k in range(ring_segs):
                kn = (k + 1) % ring_segs
                f = bm.faces.new((r0[k], r1[k], r1[kn], r0[kn]))
                v0, v1 = k / ring_segs, (k + 1) / ring_segs
                f.loops[0][uv].uv = (t0, v0)
                f.loops[1][uv].uv = (t1, v0)
                f.loops[2][uv].uv = (t1, v1)
                f.loops[3][uv].uv = (t0, v1)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        rm = bpy.data.meshes.new(f"{name}_Rib_{r_i}")
        bm.to_mesh(rm)
        bm.free()
        ro = bpy.data.objects.new(f"{name}_Rib_{r_i}", rm)
        ro.parent = parent
        ro.data.materials.append(mats["strimer_wave"])
        link_obj(ro, col)
        set_smooth(ro)

    p0, p1, p2, p3 = [Vector(p) for p in centerline_pts]
    rib_total_w = n_ribs * rib_pitch + 0.004
    for ci, t in enumerate(comb_indices):
        u = 1.0 - t
        pos = (u**3)*p0 + 3*(u**2)*t*p1 + 3*u*(t**2)*p2 + (t**3)*p3
        sz_vec = (0.007, 0.007, rib_total_w) if abs(normal_axis[2]) > 0.5 else (0.007, rib_total_w, 0.007)
        make_box(f"{name}_Comb_{ci}", sz_vec, pos, col, mats["dark_pbt"], bevel=0.001, parent=parent)

# ---------- BUILD FLAGSHIP LIAN LI O11D EVO RGB PC TOWER ----------
def build_pc_tower(world_loc, rot_z_deg, mats):
    col = "Col_PC_Tower"
    root = bpy.data.objects.new("PC_Tower_Root", None)
    root.location = Vector(world_loc)
    root.rotation_euler = Euler((0, 0, math.radians(rot_z_deg)), "XYZ")
    link_obj(root, col)

    W, D, H = 0.290, 0.478, 0.452
    z0 = 0.019

    for fx in (-W*0.38, W*0.38):
        for fy in (-D*0.40, D*0.40):
            make_box(f"PC_Foot_{fx:.2f}_{fy:.2f}", (0.048, 0.058, z0), (fx, fy, z0 * 0.5), col, mats["dark_alu"], bevel=0.003, parent=root)

    make_box("PC_BottomPlinth", (W, D, 0.028), (0, 0, z0 + 0.014), col, mats["dark_alu"], bevel=0.0035, parent=root)
    make_box("PC_TopLid", (W, D, 0.028), (0, 0, z0 + H - 0.014), col, mats["dark_alu"], bevel=0.0035, parent=root)
    make_box("PC_RightWall", (0.016, D, H), (W*0.5 - 0.008, 0, z0 + H*0.5), col, mats["dark_alu"], bevel=0.003, parent=root)
    make_box("PC_RearWall_Right", (W*0.38, 0.014, H), (W*0.31, D*0.5 - 0.007, z0 + H*0.5), col, mats["dark_alu"], bevel=0.002, parent=root)
    make_box("PC_RearWall_FrameTop", (W*0.64, 0.014, 0.045), (-W*0.18, D*0.5 - 0.007, z0 + H - 0.022), col, mats["dark_alu"], bevel=0.002, parent=root)
    make_box("PC_RearWall_FrameBot", (W*0.64, 0.014, 0.045), (-W*0.18, D*0.5 - 0.007, z0 + 0.022), col, mats["dark_alu"], bevel=0.002, parent=root)
    build_hex_vent_panel("PC_Rear_HexMesh", (-W*0.18, D*0.5 - 0.008, z0 + H*0.5), W*0.58, H - 0.085, col, mats, root)

    tray_x = 0.056
    make_box("PC_MB_Tray", (0.008, D - 0.044, H - 0.056), (tray_x, 0.006, z0 + H*0.5), col, mats["dark_pbt"], bevel=0.0015, parent=root)
    for gz in (z0 + 0.16, z0 + 0.28):
        make_box(f"PC_Grommet_{gz:.2f}", (0.014, 0.032, 0.072), (tray_x - 0.003, -0.078, gz), col, mats["rubber_matte"], bevel=0.003, parent=root)

    # Moving-wave O11D EVO RGB Perimeter L-Strips!
    make_box("PC_LED_TopL", (0.0022, D - 0.008, 0.0022), (-W*0.5 + 0.0005, 0, z0 + H - 0.014), col, mats["case_rail_wave"], bevel=0.0004, parent=root)
    make_box("PC_LED_TopF", (W - 0.008, 0.0022, 0.0022), (0, -D*0.5 + 0.0005, z0 + H - 0.014), col, mats["case_rail_wave"], bevel=0.0004, parent=root)
    make_box("PC_LED_BotL", (0.0022, D - 0.008, 0.0022), (-W*0.5 + 0.0005, 0, z0 + 0.014), col, mats["case_rail_wave"], bevel=0.0004, parent=root)
    make_box("PC_LED_BotF", (W - 0.008, 0.0022, 0.0022), (0, -D*0.5 + 0.0005, z0 + 0.014), col, mats["case_rail_wave"], bevel=0.0004, parent=root)

    io_z = z0 + 0.014
    io_y = -D*0.5 + 0.001
    make_box("PC_IO_Plate", (0.115, 0.006, 0.018), (-0.045, io_y, io_z), col, mats["gunmetal"], bevel=0.001, parent=root)
    for ux in (-0.082, -0.062):
        make_box(f"PC_IO_USBA_{ux:.3f}", (0.013, 0.004, 0.006), (ux, io_y - 0.002, io_z), col, mats["dark_pbt"], bevel=0.0004, parent=root)
    make_box("PC_IO_USBC", (0.009, 0.004, 0.0038), (-0.042, io_y - 0.002, io_z), col, mats["chrome_dark"], bevel=0.001, parent=root)
    make_cyl("PC_IO_AudioJack", 0.0026, 0.004, (-0.025, io_y - 0.002, io_z), col, mats["chrome_dark"], rot=(math.radians(90), 0, 0), verts=16, bevel=0, parent=root)
    make_box("PC_IO_PowerBtn", (0.014, 0.004, 0.005), (-0.004, io_y - 0.002, io_z), col, mats["brushed_metal"], bevel=0.0006, parent=root)

    mb_x = tray_x - 0.009
    mb_y = 0.062
    mb_z = z0 + 0.232
    make_box("PC_Motherboard_PCB", (0.005, 0.244, 0.305), (mb_x, mb_y, mb_z), col, mats["pcb_dark"], bevel=0.0008, parent=root)
    make_box("PC_MB_VRM_Rear", (0.026, 0.046, 0.132), (mb_x - 0.015, mb_y + 0.092, mb_z + 0.062), col, mats["dark_alu"], bevel=0.0025, parent=root)
    for fi in range(6):
        make_box(f"PC_MB_VRMFin_{fi}", (0.028, 0.003, 0.120), (mb_x - 0.016, mb_y + 0.075 + fi*0.0068, mb_z + 0.062), col, mats["gunmetal"], bevel=0.0005, parent=root)
    make_box("PC_MB_VRM_Top", (0.024, 0.118, 0.032), (mb_x - 0.014, mb_y + 0.010, mb_z + 0.128), col, mats["dark_alu"], bevel=0.0025, parent=root)
    make_box("PC_MB_Chipset", (0.014, 0.078, 0.078), (mb_x - 0.009, mb_y - 0.062, mb_z - 0.088), col, mats["dark_alu"], bevel=0.002, parent=root)
    make_box("PC_MB_M2_Shield", (0.010, 0.115, 0.028), (mb_x - 0.007, mb_y + 0.020, mb_z - 0.038), col, mats["gunmetal"], bevel=0.0018, parent=root)
    make_box("PC_MB_VRMSlash", (0.002, 0.003, 0.056), (mb_x - 0.029, mb_y + 0.086, mb_z + 0.082), col, mats["fan_rail_wave"], rot=(math.radians(14), 0, 0), bevel=0.0003, parent=root)
    for ci in range(7):
        make_cyl(f"PC_MB_Cap_{ci}", 0.0032, 0.009, (mb_x - 0.007, mb_y + 0.064, mb_z + 0.010 + ci*0.011), col, mats["chrome_dark"], rot=(0, math.radians(90), 0), verts=14, bevel=0.0005, parent=root)

    for r_idx in range(2):
        ry = mb_y - 0.054 - r_idx * 0.017
        make_box(f"PC_RAM_Body_{r_idx}", (0.038, 0.0075, 0.134), (mb_x - 0.022, ry, mb_z + 0.036), col, mats["dark_alu"], bevel=0.0015, parent=root)
        make_box(f"PC_RAM_Prism_{r_idx}", (0.011, 0.0072, 0.130), (mb_x - 0.045, ry, mb_z + 0.036), col, mats["ram_grad"], bevel=0.0018, parent=root)

    aio_origin = (mb_x - 0.074, mb_y - 0.030, mb_z + 0.042)
    build_tryx_panorama_aio(aio_origin, col, mats, root)
    make_curve_tube("PC_AIO_Tube_1",
        [(mb_x - 0.030, mb_y + 0.062, mb_z + 0.076), (mb_x - 0.052, mb_y + 0.095, mb_z + 0.136),
         (mb_x - 0.028, mb_y + 0.060, z0 + H - 0.072), (mb_x - 0.010, -0.100, z0 + H - 0.055)],
        0.0072, col, mats["braided_black"], parent=root)
    make_curve_tube("PC_AIO_Tube_2",
        [(mb_x - 0.030, mb_y + 0.048, mb_z + 0.078), (mb_x - 0.046, mb_y + 0.076, mb_z + 0.140),
         (mb_x - 0.022, mb_y + 0.042, z0 + H - 0.076), (mb_x - 0.010, -0.120, z0 + H - 0.055)],
        0.0072, col, mats["braided_black"], parent=root)
    build_strimer_ribbon("PC_AIO_Collar",
        [(mb_x - 0.036, mb_y + 0.076, mb_z + 0.102), (mb_x - 0.052, mb_y + 0.094, mb_z + 0.132),
         (mb_x - 0.036, mb_y + 0.078, mb_z + 0.154), (mb_x - 0.024, mb_y + 0.052, mb_z + 0.166)],
        5, 0.0038, 0.0017, (0, 1, 0), col, mats, root, base_lane_shift=0.35)

    build_flagship_gpu((-0.052, 0.032, z0 + 0.146), 11.5, col, mats, root)

    # BOLD PHOTO-MATCHED DUAL STRIMER RIBBONS WITH MULTI-LANE STAGGERED METEOR PACKETS!
    build_strimer_ribbon("PC_Strimer_ATX24",
        [(mb_x - 0.006, mb_y - 0.095, mb_z + 0.060), (mb_x - 0.096, mb_y - 0.104, mb_z + 0.064),
         (mb_x - 0.088, mb_y - 0.166, mb_z + 0.048), (tray_x + 0.004, mb_y - 0.174, mb_z + 0.040)],
        12, 0.0048, 0.0020, (0, 0, 1), col, mats, root, base_lane_shift=0.05)
    build_strimer_ribbon("PC_Strimer_GPU",
        [(-0.044, 0.032, z0 + 0.218), (-0.086, -0.042, z0 + 0.268),
         (-0.072, -0.122, z0 + 0.246), (tray_x + 0.004, -0.142, z0 + 0.188)],
        12, 0.0044, 0.0019, (1, 0, 0), col, mats, root, base_lane_shift=0.42)

    make_box("PC_Radiator_360", (0.124, 0.400, 0.030), (-0.024, 0.005, z0 + H - 0.044), col, mats["dark_alu"], bevel=0.002, parent=root)
    for idx, fy in enumerate((-0.124, 0.0, 0.124)):
        build_unifan_inf(f"PC_Fan_Top_{idx}", (-0.024, fy, z0 + H - 0.072), (math.radians(180), 0, 0), 0.057, col, mats, root, show_side_strips=True)
    for idx, fz in enumerate((z0 + 0.095, z0 + 0.219, z0 + 0.343)):
        build_unifan_inf(f"PC_Fan_Side_{idx}", (tray_x - 0.017, -0.162, fz), (0, math.radians(-90), 0), 0.057, col, mats, root, show_side_strips=True)
    for idx, fy in enumerate((-0.115, 0.015)):
        build_unifan_inf(f"PC_Fan_Bot_{idx}", (-0.024, fy, z0 + 0.041), (0, 0, 0), 0.057, col, mats, root, show_side_strips=True)
    build_unifan_inf("PC_Fan_Rear", (-0.024, D*0.5 - 0.028, z0 + 0.296), (math.radians(90), 0, 0), 0.055, col, mats, root, show_side_strips=False)

    make_box("PC_Glass_Left", (0.004, D - 0.016, H - 0.056), (-W*0.5 + 0.003, 0, z0 + H*0.5), col, mats["glass"], bevel=0.0008, parent=root)
    make_box("PC_Glass_Front", (W - 0.016, 0.004, H - 0.056), (0, -D*0.5 + 0.003, z0 + H*0.5), col, mats["glass"], bevel=0.0008, parent=root)

    # Sleek 4-Pane Portfolio Glass Telemetry Dock resting on top of the O11D EVO RGB (angled cleanly toward viewer/CAM_00/CAM_06!)
    dock_z = z0 + H
    dock_root = bpy.data.objects.new("PC_TopDock_Root", None)
    dock_root.location = Vector((-0.01, -0.05, dock_z))
    dock_root.rotation_euler = Euler((0, 0, math.radians(-52)), "XYZ")
    dock_root.parent = root
    link_obj(dock_root, col)
    dw, dd, dh = 0.214, 0.050, 0.014
    make_box("PC_TopDock_Base", (dw, dd, dh), (0, 0, dh * 0.5), col, mats["dark_alu"], bevel=0.003, parent=dock_root)
    make_box("PC_TopDock_AccentBar", (dw - 0.014, 0.003, 0.0022), (0, -dd * 0.5 + 0.001, dh * 0.5), col, mats["case_rail_wave"], bevel=0.0004, parent=dock_root)
    # 4 individual glossy glass display cubes housing crisp pure-portfolio OLED cards (01 MOHIETH | 02 YULYA | 03 10+ | 04 8 AI)
    pane_w, pane_h = 0.044, 0.044
    for pi in range(4):
        px = (pi - 1.5) * 0.049
        make_box(f"PC_TopDock_CubeHousing_{pi}", (pane_w + 0.004, 0.022, pane_h + 0.004), (px, 0.004, dh + pane_h * 0.5 + 0.002), col, mats["dark_pbt"], bevel=0.002, parent=dock_root)
        make_box(f"PC_TopDock_GlassShell_{pi}", (pane_w + 0.006, 0.026, pane_h + 0.006), (px, 0.002, dh + pane_h * 0.5 + 0.002), col, mats["glass"], bevel=0.002, parent=dock_root)
        # Single UV-mapped front OLED quad slicing its exact 1/4 quadrant from topdock_{mode}.png
        bm_d = bmesh.new()
        uv_d = bm_d.loops.layers.uv.new("UVMap")
        y_scr = -0.0085
        z_bot = dh + 0.002
        z_top = z_bot + pane_h
        v0 = bm_d.verts.new((px - pane_w * 0.5, y_scr, z_bot))
        v1 = bm_d.verts.new((px + pane_w * 0.5, y_scr, z_bot))
        v2 = bm_d.verts.new((px + pane_w * 0.5, y_scr, z_top))
        v3 = bm_d.verts.new((px - pane_w * 0.5, y_scr, z_top))
        fd = bm_d.faces.new((v0, v1, v2, v3))
        u0, u1 = pi * 0.25, (pi + 1) * 0.25
        for lp, uvc in zip(fd.loops, ((u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0))):
            lp[uv_d].uv = uvc
        bmesh.ops.recalc_face_normals(bm_d, faces=bm_d.faces)
        if bm_d.faces[0].normal.y > 0:
            bmesh.ops.reverse_faces(bm_d, faces=bm_d.faces)
        dm = bpy.data.meshes.new(f"PC_TopDock_OLED_{pi}")
        bm_d.to_mesh(dm); bm_d.free()
        do = bpy.data.objects.new(f"PC_TopDock_OLED_{pi}", dm)
        do.parent = dock_root
        do.data.materials.append(mats["topdock_oled"])
        link_obj(do, col)

    return root

# ---------- SLEEK 15-KEY DEVELOPER STREAM DECK + 4 ROTARY DIALS ----------
def build_stream_deck(loc, rot_z_deg, col, mats):
    sd_root = bpy.data.objects.new("StreamDeck_Root", None)
    sd_root.location = Vector(loc)
    sd_root.rotation_euler = Euler((0, 0, math.radians(rot_z_deg)), "XYZ")
    link_obj(sd_root, col)

    # Angled anodized aluminum wedge housing + 4 tactile aluminum rotary knobs along bottom lip
    W, H_face, D = 0.134, 0.098, 0.056
    make_box("StreamDeck_Base", (W, D, 0.012), (0, 0, 0.006), col, mats["dark_alu"], bevel=0.003, parent=sd_root)
    face_piv = bpy.data.objects.new("StreamDeck_FacePiv", None)
    face_piv.location = Vector((0, 0.002, 0.044))
    face_piv.rotation_euler = Euler((math.radians(-42), 0, 0), "XYZ")
    face_piv.parent = sd_root
    link_obj(face_piv, col)

    make_box("StreamDeck_Body", (W, 0.022, H_face), (0, 0.011, 0), col, mats["dark_alu"], bevel=0.004, parent=face_piv)
    make_box("StreamDeck_TrimLED", (W - 0.008, 0.002, 0.0022), (0, -0.0006, -H_face * 0.5 + 0.004), col, mats["case_rail_wave"], bevel=0.0004, parent=face_piv)

    # 5x3 grid of crisp glossy bevelled LCD macro keys mapped cleanly to streamdeck_{mode}.png!
    kw, kh = 0.0195, 0.0195
    gap_x, gap_z = 0.0035, 0.0035
    for ki in range(15):
        r, c = divmod(ki, 5)  # r=0 top, r=2 bottom
        kx = (c - 2.0) * (kw + gap_x)
        kz = (1.0 - r) * (kh + gap_z) + 0.011
        make_box(f"SD_KeyBezel_{ki}", (kw + 0.0018, 0.0045, kh + 0.0018), (kx, -0.0015, kz), col, mats["dark_pbt"], bevel=0.0012, parent=face_piv)
        bm_k = bmesh.new()
        uv_k = bm_k.loops.layers.uv.new("UVMap")
        yk = -0.0040
        v0 = bm_k.verts.new((kx - kw * 0.46, yk, kz - kh * 0.46))
        v1 = bm_k.verts.new((kx + kw * 0.46, yk, kz - kh * 0.46))
        v2 = bm_k.verts.new((kx + kw * 0.46, yk, kz + kh * 0.46))
        v3 = bm_k.verts.new((kx - kw * 0.46, yk, kz + kh * 0.46))
        fk = bm_k.faces.new((v0, v1, v2, v3))
        u0, u1 = c / 5.0 + 0.012, (c + 1) / 5.0 - 0.012
        v_top = 1.0 - r / 3.0 - 0.018
        v_bot = 1.0 - (r + 1) / 3.0 + 0.018
        for lp, uvc in zip(fk.loops, ((u0, v_bot), (u1, v_bot), (u1, v_top), (u0, v_top))):
            lp[uv_k].uv = uvc
        bmesh.ops.recalc_face_normals(bm_k, faces=bm_k.faces)
        if bm_k.faces[0].normal.y > 0:
            bmesh.ops.reverse_faces(bm_k, faces=bm_k.faces)
        km = bpy.data.meshes.new(f"SD_KeyOLED_{ki}")
        bm_k.to_mesh(km); bm_k.free()
        ko = bpy.data.objects.new(f"SD_KeyOLED_{ki}", km)
        ko.parent = face_piv
        ko.data.materials.append(mats["streamdeck_oled"])
        link_obj(ko, col)

    # 4 knurled aluminum rotary dials along lower deck strip
    for di in range(4):
        dx = (di - 1.5) * 0.028
        make_cyl(f"SD_Knob_{di}", 0.0072, 0.012, (dx, -0.006, -H_face * 0.5 + 0.016), col, mats["gunmetal"], rot=(math.radians(90), 0, 0), verts=24, bevel=0.0012, parent=face_piv)
        make_ring_mesh(f"SD_KnobRing_{di}", 0.0078, 0.0068, 0.0016, (dx, -0.001, -H_face * 0.5 + 0.016), col, mats["led_accent"], rot=(math.radians(90), 0, 0), segs=24, parent=face_piv)
    return sd_root

# ---------- OPEN-SOURCE STUDIO PERIPHERALS ----------
def build_open_source_peripherals(mats):
    col = "Col_Peripherals"
    z_desk = 0.750
    z_mat = 0.754
    c_red = ACCENTS["crimson"]["rgb"]
    c_kacc = ACCENTS["crimson"]["key_acc"]

    # 1. 137K-Poly CNC 75% Mechanical Keyboard (shifted cleanly for flush-wall desk!)
    kb_root, kb_objs = import_blend_asset(
        os.path.join(BK_DIR, "keyboard_75.blend"), "KB75", col,
        loc=(-0.20, -0.095, z_mat), rot_deg=(0, 0, 0), scale=1.0, ground_z=z_mat, center_xy=True
    )
    if kb_objs:
        mat_accent_keys = make_pbr_mat("KB75_AccentKeycap", c_kacc, metallic=0.08, rough_lo=0.28, rough_hi=0.40, noise_scale=280.0, bump_str=0.04, coat=0.12)
        DYNAMIC_HOOKS["kb_accent_keys"].append(mat_accent_keys)
        seen_m = set()
        for o in kb_objs:
            if o.type != "MESH": continue
            if any(k in o.name for k in ("Keycap_Esc", "Keycap_Enter")):
                o.data.materials.clear()
                o.data.materials.append(mat_accent_keys)
                continue
            for m in o.data.materials:
                if not m or m.name in seen_m or not m.node_tree: continue
                seen_m.add(m.name)
                bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
                if not bsdf: continue
                nm = m.name
                if "Anodized Aluminum" in nm:
                    bsdf.inputs["Base Color"].default_value = (0.018, 0.020, 0.025, 1.0)
                    bsdf.inputs["Metallic"].default_value = 0.88
                    bsdf.inputs["Roughness"].default_value = 0.24
                elif "PBT Keycap Off White" in nm:
                    bsdf.inputs["Base Color"].default_value = (0.024, 0.026, 0.032, 1.0)
                    bsdf.inputs["Roughness"].default_value = 0.42
                elif "PBT Keycap Charcoal" in nm:
                    bsdf.inputs["Base Color"].default_value = (0.014, 0.015, 0.019, 1.0)
                    bsdf.inputs["Roughness"].default_value = 0.44
                elif "PBT Keycap Orange" in nm:
                    bsdf.inputs["Base Color"].default_value = (*c_kacc, 1.0)
                    bsdf.inputs["Roughness"].default_value = 0.34
                    DYNAMIC_HOOKS["kb_accent_keys"].append(m)
                elif "Legend Dye Sub" in nm:
                    bsdf.inputs["Base Color"].default_value = (0.85, 0.86, 0.90, 1.0)
                    bsdf.inputs["Emission Color"].default_value = (min(1.0, c_red[0]*0.35 + 0.65), min(1.0, c_red[1]*0.35 + 0.65), min(1.0, c_red[2]*0.35 + 0.65), 1.0)
                    bsdf.inputs["Emission Strength"].default_value = 1.45
                    DYNAMIC_HOOKS["kb_legend_glow"].append(m)
                elif "Switch Housing Clear" in nm or "Plate Aluminum" in nm:
                    bsdf.inputs["Base Color"].default_value = (0.06, 0.06, 0.08, 1.0)
                    bsdf.inputs["Emission Color"].default_value = (*c_red, 1.0)
                    bsdf.inputs["Emission Strength"].default_value = 2.2 if "Switch" in nm else 0.6
                    DYNAMIC_HOOKS["kb_switch_glow"].append(m)

    make_box("KB_WristRest", (0.324, 0.072, 0.016), (-0.20, -0.205, z_mat + 0.008), col, mats["leather_dark"], bevel=0.0055, uv_box=True)
    # Upgraded thicker coiled braided GX16 aviator keyboard cable (inspired by ref reel close-up!)
    coil_pts = []
    for i in range(76):
        t = i / 75.0
        ang = t * 2.0 * math.pi * 13.0
        coil_pts.append((-0.345 + t * 0.145, 0.022 + math.cos(ang) * 0.0095, z_mat + 0.011 + math.sin(ang) * 0.0095))
    make_curve_tube("KB_CoiledCable", coil_pts, 0.0028, col, mats["braided_silver"])
    make_curve_tube("KB_CoiledLeadIn", [(-0.345, -0.025, z_mat + 0.010), (-0.345, 0.022, z_mat + 0.011)], 0.0026, col, mats["braided_silver"])
    make_curve_tube("KB_CoiledRearTail", [(-0.145, 0.022, z_mat + 0.008), (-0.06, 0.055, z_mat + 0.005), (-0.02, 0.30, z_desk + 0.004)], 0.0026, col, mats["braided_black"])
    make_cyl("KB_GX16_Connector", 0.0072, 0.042, (-0.180, 0.022, z_mat + 0.009), col, mats["chrome_dark"], rot=(0, math.radians(90), 0), verts=24, bevel=0.0014)
    make_cyl("KB_CablePuck", 0.018, 0.009, (-0.145, 0.022, z_mat + 0.0045), col, mats["dark_alu"], verts=32, bevel=0.0018)
    make_ring_mesh("KB_CablePuckLED", 0.0125, 0.0102, 0.0018, (-0.145, 0.022, z_mat + 0.0092), col, mats["case_rail_wave"], segs=28)

    # 1B. 15-Key Developer Stream Deck + 4 Rotary Dials (left of Mini-Bar, inspired by ref reel!)
    build_stream_deck((-0.485, 0.055, z_mat), -14.0, col, mats)

    # 1C. Midnight-Black DualSense PS5 Controller (38K polys, BlenderKit Free, front-left of desk mat!)
    ds_root, ds_objs = import_blend_asset(
        os.path.join(BK_DIR, "dualsense_ps5.blend"), "DualSense_Desk", col,
        loc=(-0.555, -0.170, z_mat), rot_deg=(0, 0, 28), scale=0.96, ground_z=z_mat, center_xy=True
    )
    if ds_objs:
        tint_asset_principled_mats(ds_objs, val_mult=0.06, sat_mult=0.25, rough_add=-0.04, coat=0.18)
        # Subtle beat-synced DualSense touchpad rim light strip!
        make_box("DualSense_LED_L", (0.0022, 0.024, 0.0018), (-0.578, -0.150, z_mat + 0.047), col, mats["case_rail_wave"], rot=(0, 0, math.radians(28)), bevel=0.0004)
        make_box("DualSense_LED_R", (0.0022, 0.024, 0.0018), (-0.528, -0.176, z_mat + 0.047), col, mats["case_rail_wave"], rot=(0, 0, math.radians(28)), bevel=0.0004)

    # 2. Logitech G102 LIGHTSYNC Mouse (rainbow cleared -> theme-synced!)
    ms_root, ms_objs = import_blend_asset(
        os.path.join(BK_DIR, "mouse_g102.blend"), "MouseG102", col,
        loc=(0.155, -0.095, z_mat), rot_deg=(0, 0, 82), scale=1.05, ground_z=z_mat, center_xy=True
    )
    if ms_objs:
        for o in ms_objs:
            if o.type != "MESH": continue
            for m in o.data.materials:
                if not m or not m.node_tree: continue
                if m.name.startswith("Color"):
                    nt = m.node_tree; nt.nodes.clear()
                    out = nt.nodes.new("ShaderNodeOutputMaterial")
                    em = nt.nodes.new("ShaderNodeEmission")
                    em.inputs["Color"].default_value = (*c_red, 1.0)
                    em.inputs["Strength"].default_value = 3.8
                    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
                    DYNAMIC_HOOKS["mouse_rgb"].append(m)

    # 3. Studio Headphones on Brushed Aluminum Stand + Realistic Braided Headphone Cord!
    hs_root, hs_objs = import_blend_asset(
        os.path.join(BK_DIR, "headset_stand.blend"), "StudioHeadset", col,
        loc=(-0.92, -0.06, z_desk), rot_deg=(0, 0, -28), scale=0.86, ground_z=z_desk, center_xy=True
    )
    if hs_objs:
        tint_asset_principled_mats(hs_objs, val_mult=0.88, sat_mult=0.95, coat=0.14)
    make_curve_tube("Headset_BraidedCord",
        [(-0.89, -0.06, z_desk + 0.08), (-0.85, -0.10, z_desk + 0.008),
         (-0.78, -0.06, z_desk + 0.004), (-0.73, 0.00, z_desk + 0.016)],
        0.0022, col, mats["braided_black"])

    # 4. Q Acoustics 3020i Audiophile Speakers x2 + Rear Speaker Cables
    for side, sx, sy, rz in (("L", -0.76, 0.30, -18), ("R", 0.305, 0.30, 16)):
        make_box(f"Speaker_{side}_IsoPad", (0.145, 0.220, 0.014), (sx, sy, z_desk + 0.007), col, mats["felt_black"], rot=(0, 0, math.radians(rz)), bevel=0.002)
        sp_root, sp_objs = import_blend_asset(
            os.path.join(BK_DIR, "speaker_q3020i.blend"), f"Q3020i_{side}", col,
            loc=(sx, sy, z_desk + 0.014), rot_deg=(6.0, 0, rz), scale=0.78,
            ground_z=z_desk + 0.014, drop_names=("FrontCover",), center_xy=True
        )
        if sp_objs:
            tint_asset_principled_mats(
                sp_objs, val_mult=0.42, sat_mult=0.85, coat=0.18,
                mat_filter=lambda n: "Walnut" in n or "wood" in n.lower()
            )
        make_curve_tube(f"Speaker_{side}_Cable",
            [(sx, sy + 0.12, z_desk + 0.05), (sx, 0.49, z_desk + 0.012), (sx * 0.85, 0.535, z_desk - 0.04)],
            0.0028, col, mats["braided_black"])

    # 5. Focusrite-Style USB Audio Interface + Rear Braided USB-C Cable
    dac_root, dac_objs = import_blend_asset(
        os.path.join(BK_DIR, "audio_interface.blend"), "AudioDAC", col,
        loc=(-0.71, 0.04, z_desk), rot_deg=(0, 0, 14), scale=1.02, ground_z=z_desk, center_xy=True
    )
    if dac_objs:
        for o in dac_objs:
            if o.type != "MESH": continue
            for m in o.data.materials:
                if not m or not m.node_tree: continue
                bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
                if not bsdf: continue
                if "interface_translucent" in m.name:
                    bsdf.inputs["Emission Color"].default_value = (*c_red, 1.0)
                    bsdf.inputs["Emission Strength"].default_value = 3.2
                    DYNAMIC_HOOKS["dac_led"].append(m)
                elif "interface_frame" in m.name:
                    bsdf.inputs["Metallic"].default_value = 0.85
                    bsdf.inputs["Roughness"].default_value = 0.28
    make_curve_tube("AudioDAC_USBCable",
        [(-0.70, 0.09, z_desk + 0.018), (-0.66, 0.28, z_desk + 0.004), (-0.54, 0.51, z_desk + 0.004), (-0.48, 0.535, z_desk - 0.04)],
        0.0025, col, mats["braided_black"])

    # 6. Herman Miller Embody Gaming Chair
    ch_root, ch_objs = import_blend_asset(
        os.path.join(BK_DIR, "hm_embody_chair.blend"), "HMEmbodyChair", "Col_Chair",
        loc=(0.64, -1.28, 0.0), rot_deg=(0, 0, -34), scale=1.0, ground_z=0.0, center_xy=True
    )
    if ch_objs:
        tint_asset_principled_mats(ch_objs, val_mult=0.72, sat_mult=0.80)

# ---------- 3D DARK MATTE-CARBON BACKLIT HEXAGONAL WALL TILES (ADAPTED FROM REF REEL) ----------
def build_hex_wall_cluster(col, mats):
    """Beveled 3D matte obsidian-carbon acoustic hexagons floating 12mm off the walnut slats
    framing the top/sides of the curved monitor with subtle beat-synced indirect rear halo."""
    R = 0.086
    dx = R * 1.56
    dz = R * math.sqrt(3.0) * 1.04
    # Asymmetric sculptural honeycomb cluster arching gracefully above & flanking the 32" OLED monitor!
    # Wall_Back inner face = 0.562, Akupanel face ~ 0.534 -> mount tiles at Y = 0.520
    centers = [
        (-0.84, 1.38), (-0.84, 1.38 + dz),
        (-0.84 + dx, 1.38 + dz * 0.5),
        (-0.84 + dx * 2, 1.38 + dz),
        (-0.84 + dx * 3, 1.38 + dz * 0.5),
        (-0.84 + dx * 4, 1.38 + dz),
        (-0.84 + dx * 5, 1.38 + dz * 0.5),
        (-0.84 + dx * 6, 1.38 + dz),
        (-0.84 + dx * 7, 1.38 + dz * 0.5),
        (-0.84 + dx * 7, 1.38 - dz * 0.5),
    ]
    for idx, (hx, hz) in enumerate(centers):
        # Matte dark-carbon beveled 3D hexagon tile
        make_cyl(f"HexTile_Body_{idx}", R, 0.015, (hx, 0.518, hz), col, mats["dark_pbt"], rot=(math.radians(90), 0, 0), verts=6, bevel=0.003)
        # Subtle recessed brushed chamfer inlay on alternating tiles
        if idx % 2 == 0:
            make_cyl(f"HexTile_Inlay_{idx}", R * 0.72, 0.002, (hx, 0.5095, hz), col, mats["dark_alu"], rot=(math.radians(90), 0, 0), verts=6, bevel=0.0008)
        # Recessed rear indirect backlit halo ring (faces +Y into the walnut slats so only clean indirect halo peeks out!)
        make_ring_mesh(f"HexTile_Halo_{idx}", R * 0.90, R * 0.78, 0.004, (hx, 0.527, hz), col, mats["led_cove_wave"], rot=(math.radians(90), 0, 0), segs=6)

# ---------- GEOMETRIC MODULAR BACKLIT WALL LIGHT LINES (NANOLEAF LINES STYLE — ABOVE PC!) ----------
def build_geometric_wall_lines(col, mats):
    """Sleek matte-black anodized aluminum modular backlit wall light lines (Nanoleaf Lines / Govee Glide)
    mounted flush on the dark Venetian plaster back-right wall directly above the PC tower!"""
    y_wall = 0.558
    y_bar  = 0.542  # 16mm stand-off so rear diffuser casts razor-clean indirect crimson/blue light blades onto plaster!
    # Angular 60/120-deg asymmetric geometric constellation right above PC (X = 0.44 .. 1.02, Z = 1.30 .. 2.16)
    nodes = [
        (0.47, 1.34),  # 0: lower-left anchor above speaker/PC seam
        (0.70, 1.48),  # 1: center-lower apex
        (0.98, 1.40),  # 2: lower-right wing above PC front-right
        (0.84, 1.66),  # 3: upper-right triangle apex
        (0.56, 1.78),  # 4: mid-left zig apex
        (0.82, 1.98),  # 5: high-right crest
        (0.66, 2.18),  # 6: top architectural finial
    ]
    edges = [(0, 1), (1, 2), (1, 3), (2, 3), (1, 4), (4, 5), (3, 5), (5, 6)]

    # Hexagonal anodized matte-black connector hubs with wall standoffs
    for ni, (nx, nz) in enumerate(nodes):
        make_cyl(f"WallLine_Hub_{ni}", 0.017, 0.018, (nx, y_bar + 0.006, nz), col, mats["dark_alu"], rot=(math.radians(90), 0, 0), verts=6, bevel=0.002)
        make_cyl(f"WallLine_Cap_{ni}", 0.013, 0.004, (nx, y_bar - 0.004, nz), col, mats["gunmetal"], rot=(math.radians(90), 0, 0), verts=6, bevel=0.001)

    # Slim beveled matte-black aluminum bars with unified frosted backlit diffuser (authentic Nanoleaf Lines single-beam halo!)
    for ei, (a, b) in enumerate(edges):
        x0, z0 = nodes[a]
        x1, z1 = nodes[b]
        dx, dz = x1 - x0, z1 - z0
        length = math.hypot(dx, dz) - 0.022
        ang = math.atan2(dz, dx)
        mx, mz = (x0 + x1) * 0.5, (z0 + z1) * 0.5
        # Sleek matte-black anodized aluminum front bar
        make_box(f"WallLine_Bar_{ei}", (length, 0.008, 0.013), (mx, y_bar, mz), col, mats["dark_alu"], rot=(0, -ang, 0), bevel=0.0022)
        # Rear frosted diffuser slightly recessed & slightly wider so a creamy single halo glows cleanly on the plaster!
        make_box(f"WallLine_LED_{ei}", (length - 0.004, 0.007, 0.0155), (mx, y_bar + 0.0075, mz), col, mats["case_rail_wave"], rot=(0, -ang, 0), bevel=0.0018)

# ---------- ARCHITECTURAL 4K DARK CREATOR STUDIO ROOM & WALNUT DESK ----------
def build_architectural_room_and_desk(mats):
    col_r = "Col_Room"
    col_d = "Col_Desk"
    c_sconce = ACCENTS["crimson"]["sconce"]

    # 1. 4K Oiled Dark Herringbone Hardwood Floor + 4K Boucle Woven Studio Rug
    bm_f = bmesh.new()
    uvf = bm_f.loops.layers.uv.new("UVMap")
    ff = bm_f.faces.new((
        bm_f.verts.new((-2.8, -3.0, 0.0)),
        bm_f.verts.new((+1.8, -3.0, 0.0)),
        bm_f.verts.new((+1.8, +0.75, 0.0)),
        bm_f.verts.new((-2.8, +0.75, 0.0)),
    ))
    for lp, uv_co in zip(ff.loops, ((0,0),(3.8,0),(3.8,3.1),(0,3.1))):
        lp[uvf].uv = uv_co
    bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces)
    fm = bpy.data.meshes.new("Floor_Herringbone")
    bm_f.to_mesh(fm)
    bm_f.free()
    fo = bpy.data.objects.new("Floor_Herringbone", fm)
    fo.data.materials.append(mats["wood_floor"])
    link_obj(fo, col_r)

    make_box("Floor_StudioRug", (2.55, 1.95, 0.008), (-0.05, -0.68, 0.004), col_r, mats["studio_rug"], bevel=0.0035, segments=2, uv_box=True, uv_scale=1.6)

    # 2. 4K Charcoal Hand-Troweled Venetian Plaster & Board-Formed Concrete Walls (FLUSH ARCHITECTURAL CORNER!)
    # Wall_Back inner face = Y=0.562m (desk rear = Y=0.540m -> crisp 2.2cm LED gap!)
    # Wall_Right inner face = X=1.125m (desk right = X=1.090m -> snug 3.5cm corner tuck!)
    make_box("Wall_Back", (4.2, 0.08, 2.85), (-0.45, 0.602, 1.425), col_r, mats["wall_plaster"], bevel=0, uv_box=True, uv_scale=0.55)
    make_box("Wall_Right", (0.08, 3.8, 2.85), (1.165, -1.1, 1.425), col_r, mats["wall_concrete"], bevel=0, uv_box=True, uv_scale=0.52)
    make_box("Wall_Left", (0.08, 3.8, 2.85), (-2.00, -1.1, 1.425), col_r, mats["wall_plaster"], bevel=0, uv_box=True, uv_scale=0.55)
    make_box("Ceiling", (4.2, 3.8, 0.08), (-0.45, -1.1, 2.74), col_r, mats["wall_plaster"], bevel=0, uv_box=True, uv_scale=0.5)
    make_box("Baseboard_Back", (3.6, 0.018, 0.092), (-0.45, 0.553, 0.046), col_r, mats["dark_alu"], bevel=0.0025)
    make_box("Baseboard_Right", (0.018, 3.6, 0.092), (1.116, -1.10, 0.046), col_r, mats["dark_alu"], bevel=0.0025)
    make_box("Ceiling_CoveTrim_Back", (3.6, 0.085, 0.055), (-0.45, 0.522, 2.67), col_r, mats["dark_alu"], bevel=0.003)

    # 3. Asymmetric Architectural Acoustic Walnut Slat Feature Wall (BlenderKit Akupanel x3 flush to Y=0.548!)
    for p_idx, px in enumerate((-1.24, -0.62, 0.00)):
        ap_root, ap_objs = import_blend_asset(
            os.path.join(BK_DIR, "acoustic_panel.blend"), f"Akupanel_{p_idx}", col_r,
            loc=(px, 0.548, 0.092), rot_deg=(90, 0, 0), scale=(1.0, 1.08, 1.0),
            ground_z=0.092, center_xy=False
        )
        if ap_objs:
            tint_asset_principled_mats(
                ap_objs, val_mult=0.22, sat_mult=0.82, rough_add=-0.05, coat=0.14,
                mat_filter=lambda n: "wood" in n.lower()
            )
            for o in ap_objs:
                if o.type == "MESH":
                    for m in o.data.materials:
                        if m and "foam" in m.name.lower() and m.node_tree:
                            bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
                            if bsdf:
                                bsdf.inputs["Base Color"].default_value = (0.010, 0.011, 0.014, 1.0)
                                bsdf.inputs["Roughness"].default_value = 0.94

    make_box("Akupanel_EdgeTrim", (0.014, 0.026, 2.58), (0.320, 0.544, 1.38), col_r, mats["dark_alu"], bevel=0.002)
    make_box("Akupanel_RecessedCoveLED", (0.005, 0.008, 1.86), (0.329, 0.552, 1.69), col_r, mats["led_cove_wave"], bevel=0.0005)

    # 3B. Sculpted 3D Dark Matte-Carbon Backlit Hexagonal Wall Tiles arching above & around the curved monitor!
    build_hex_wall_cluster(col_r, mats)

    # 3C. Rich Curated Floating Smoked-Walnut Hero Shelf above Monitor (REPLACES plain 4-book ledge!)
    ledge_z = 1.72
    make_box("BackWall_UpperLedge", (1.26, 0.18, 0.032), (-0.24, 0.466, ledge_z), col_r, mats["walnut_desk"], bevel=0.004, uv_box=True)
    make_box("BackWall_UpperLedge_LED", (1.18, 0.006, 0.004), (-0.24, 0.532, ledge_z - 0.017), col_r, mats["led_cove_indirect"], bevel=0.0005)
    ledge_top = ledge_z + 0.016

    # Left Anchor: Lush dark Small Monstera plant in matte charcoal pot
    sm_root, sm_objs = import_blend_asset(
        os.path.join(BK_DIR, "plant_monstera.blend"), "UpperShelfMonstera", col_r,
        loc=(-0.74, 0.455, ledge_top), rot_deg=(0, 0, 28), scale=0.40, ground_z=ledge_top, center_xy=True
    )
    if sm_objs:
        tint_asset_principled_mats(sm_objs, val_mult=0.42, sat_mult=0.75, mat_filter=lambda n: "ceramic" in n.lower() or "pot" in n.lower())

    # Center-Left Hero: Collector Custom 75% CNC Aluminum Keyboard on Angled Smoked-Acrylic Display Stand!
    make_box("ShelfKB_StandBase", (0.24, 0.075, 0.006), (-0.38, 0.465, ledge_top + 0.003), col_r, mats["dark_alu"], bevel=0.0015)
    make_box("ShelfKB_StandLip", (0.24, 0.008, 0.014), (-0.38, 0.431, ledge_top + 0.009), col_r, mats["dark_alu"], bevel=0.0015)
    make_box("ShelfKB_StandBack", (0.22, 0.006, 0.088), (-0.38, 0.492, ledge_top + 0.044), col_r, mats["dark_alu"], rot=(math.radians(-24), 0, 0), bevel=0.0015)
    skb_root, skb_objs = import_blend_asset(
        os.path.join(BK_DIR, "keyboard_75.blend"), "ShelfCollectorKB", col_r,
        loc=(-0.38, 0.462, ledge_top + 0.008), rot_deg=(58, 0, 0), scale=0.90, ground_z=ledge_top + 0.006, center_xy=True
    )
    if skb_objs:
        # Contrasting satin dark-titanium frame + sleek GMK Stealth graphite/accent collector keycap aesthetic (applies across ALL meshes!)
        mat_remap = {}
        for o in skb_objs:
            if o.type != "MESH": continue
            for si, m in enumerate(o.data.materials):
                if not m or not m.node_tree: continue
                if m not in mat_remap:
                    m_cp = m.copy()
                    bsdf = next((n for n in m_cp.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
                    if bsdf:
                        if "Anodized Aluminum" in m.name:
                            bsdf.inputs["Base Color"].default_value = (0.10, 0.11, 0.14, 1.0)
                            bsdf.inputs["Metallic"].default_value = 0.92
                            bsdf.inputs["Roughness"].default_value = 0.22
                        elif "PBT Keycap Off White" in m.name:
                            bsdf.inputs["Base Color"].default_value = (0.042, 0.045, 0.055, 1.0)
                            bsdf.inputs["Roughness"].default_value = 0.38
                        elif "PBT Keycap Charcoal" in m.name:
                            bsdf.inputs["Base Color"].default_value = (0.018, 0.020, 0.025, 1.0)
                            bsdf.inputs["Roughness"].default_value = 0.42
                        elif "PBT Keycap Orange" in m.name:
                            bsdf.inputs["Base Color"].default_value = (*ACCENTS["crimson"]["key_acc"], 1.0)
                            DYNAMIC_HOOKS["kb_accent_keys"].append(m_cp)
                        elif "Legend Dye Sub" in m.name:
                            bsdf.inputs["Base Color"].default_value = (0.72, 0.75, 0.82, 1.0)
                            bsdf.inputs["Emission Strength"].default_value = 0.0
                        elif "Switch Housing Clear" in m.name or "Plate Aluminum" in m.name:
                            bsdf.inputs["Emission Strength"].default_value = 0.0
                    mat_remap[m] = m_cp
                o.data.materials[si] = mat_remap[m]

    # Center-Right Hero: Canon EOS 5D Mark IV Cinema DSLR (84K polys, BlenderKit Free!)
    c5d_root, c5d_objs = import_blend_asset(
        os.path.join(BK_DIR, "canon_5d_camera.blend"), "ShelfCanon5D", col_r,
        loc=(0.01, 0.455, ledge_top), rot_deg=(0, 0, -24), scale=0.82, ground_z=ledge_top, center_xy=True
    )
    if c5d_objs:
        tint_asset_principled_mats(c5d_objs, val_mult=0.86, sat_mult=0.90)

    # Far-Right Anchor: Horizontal stack of 3 dark architectural monographs + matte dark ceramic vessel
    ledge_books = ["book_hardcover_01_cover23", "book_hardcover_01_cover29", "book_hardcover_01_cover34"]
    lb_root, lb_objs = import_blend_asset(
        os.path.join(PH_MOD_DIR, "decorative_book_set_01", "decorative_book_set_01_2k.blend"),
        "UpperLedgeBooks", col_r,
        loc=(0.24, 0.460, ledge_top), rot_deg=(0, 0, -8), scale=0.62,
        ground_z=ledge_top, keep_only_names=ledge_books, center_xy=True
    )
    if lb_objs:
        tint_asset_principled_mats(lb_objs, val_mult=0.28, sat_mult=0.45)
    lv_root, lv_objs = import_blend_asset(
        os.path.join(PH_MOD_DIR, "ceramic_vase_01", "ceramic_vase_01_2k.blend"),
        "UpperLedgeVase", col_r,
        loc=(0.33, 0.458, ledge_top), rot_deg=(0, 0, -35), scale=0.42,
        ground_z=ledge_top, center_xy=True
    )
    if lv_objs:
        tint_asset_principled_mats(lv_objs, val_mult=0.16, sat_mult=0.30, coat=0.28)

    # 4. Back-Right Wall Above PC: Geometric Backlit Modular Wall Light Lines (REPLACES round sconce & grey moon frame!)
    build_geometric_wall_lines(col_r, mats)

    # 5. Right Wall Next to PC (X=1.125m): Matte-Obsidian IKEA SKADIS Pegboard + Hanging Studio Headphones & Side Shelf!
    sk_root, sk_objs = import_blend_asset(
        os.path.join(BK_DIR, "skadis_pegboard.blend"), "RightWall_SkadisPegboard", col_r,
        loc=(1.106, 0.02, 1.44), rot_deg=(90, 0, -90), scale=0.92, ground_z=None, center_xy=True
    )
    if sk_objs:
        tint_asset_principled_mats(sk_objs, val_mult=0.055, sat_mult=0.25, rough_add=0.08)
    # Matte-black metal pegboard hook + Sony MDR-7506 Studio Headphones hanging cleanly on the SKADIS pegboard!
    make_box("Skadis_Hook_1", (0.042, 0.012, 0.008), (1.078, 0.14, 1.56), col_r, mats["dark_alu"], bevel=0.002)
    make_box("Skadis_Tray", (0.068, 0.24, 0.010), (1.064, -0.06, 1.28), col_r, mats["dark_alu"], bevel=0.002)
    make_box("Skadis_TrayLip", (0.008, 0.24, 0.028), (1.032, -0.06, 1.294), col_r, mats["dark_alu"], bevel=0.002)
    mdr_root, mdr_objs = import_blend_asset(
        os.path.join(BK_DIR, "sony_mdr7506.blend"), "Pegboard_SonyMDR", col_r,
        loc=(1.064, 0.14, 1.45), rot_deg=(0, 0, -90), scale=0.88, ground_z=None, center_xy=True
    )
    if mdr_objs:
        tint_asset_principled_mats(mdr_objs, val_mult=0.65, sat_mult=0.75)

    # Compact Upper Floating Smoked-Walnut Side Shelf above SKADIS Pegboard (Camera_01 + Potted Plant)
    shelf2_z = 1.84
    make_box("Wall_Shelf_Upper", (0.19, 0.62, 0.032), (1.028, 0.08, shelf2_z), col_r, mats["walnut_desk"], bevel=0.004, uv_box=True)
    make_box("Wall_Shelf_Upper_LED", (0.008, 0.56, 0.004), (1.106, 0.08, shelf2_z - 0.017), col_r, mats["led_cove_indirect"], bevel=0.0005)
    shelf2_top = shelf2_z + 0.016

    cam_objs = [o for o in bpy.data.objects if o.name.startswith("Camera_01")]
    if cam_objs:
        cp = bpy.data.objects.new("Prop_VintageCamera", None)
        cp.location = Vector((1.02, 0.22, shelf2_top))
        cp.rotation_euler = Euler((0, 0, math.radians(-128)), "XYZ")
        cp.scale = Vector((0.88, 0.88, 0.88))
        link_obj(cp, col_r)
        for co in cam_objs:
            co.parent = cp
            link_obj(co, col_r)

    plant_objs = [o for o in bpy.data.objects if o.name.startswith("potted_plant_04_") and "ground" not in o.name]
    if plant_objs:
        pp = bpy.data.objects.new("Prop_PottedPlant", None)
        pp.location = Vector((1.02, -0.06, shelf2_top))
        pp.scale = Vector((0.68, 0.68, 0.68))
        link_obj(pp, col_r)
        for po in plant_objs:
            po.parent = pp
            link_obj(po, col_r)

    tp_root, tp_objs = import_blend_asset(
        os.path.join(BK_DIR, "plant_tall.blend"), "CornerPlantTall", col_r,
        loc=(-1.42, 0.16, 0.0), rot_deg=(0, 0, 35), scale=0.66, ground_z=0.0, center_xy=True
    )
    if tp_objs:
        tint_asset_principled_mats(tp_objs, val_mult=0.45, sat_mult=0.82, mat_filter=lambda n: "stone" in n.lower() or "wood" in n.lower())

    # 7. Monolithic 4K Smoked-Walnut Studio Desk (FLUSH TO BACK WALL Y=0.562 & TUCKED INTO RIGHT CORNER X=1.125!)
    make_box("Desk_Top", (2.18, 0.86, 0.040), (0.00, 0.11, 0.730), col_d, mats["walnut_desk"], bevel=0.0045, segments=3, uv_box=True, uv_scale=0.65)
    for lx in (-0.98, 0.98):
        make_box(f"Desk_LegFront_{lx:.1f}", (0.055, 0.055, 0.710), (lx, -0.22, 0.355), col_d, mats["dark_alu"], bevel=0.004)
        make_box(f"Desk_LegRear_{lx:.1f}", (0.055, 0.055, 0.710), (lx, 0.44, 0.355), col_d, mats["dark_alu"], bevel=0.004)
        make_box(f"Desk_FootBar_{lx:.1f}", (0.055, 0.72, 0.024), (lx, 0.11, 0.012), col_d, mats["dark_alu"], bevel=0.004)
        make_box(f"Desk_TopBar_{lx:.1f}", (0.055, 0.72, 0.036), (lx, 0.11, 0.692), col_d, mats["dark_alu"], bevel=0.004)
    make_box("Desk_Crossbeam", (1.92, 0.045, 0.045), (0.00, 0.37, 0.678), col_d, mats["dark_alu"], bevel=0.003)
    make_box("Desk_CableTray", (1.20, 0.12, 0.075), (-0.05, 0.43, 0.650), col_d, mats["dark_pbt"], bevel=0.003)
    make_box("Wall_PowerOutlet", (0.115, 0.010, 0.072), (0.66, 0.556, 0.32), col_r, mats["dark_pbt"], bevel=0.0018)
    make_curve_tube("Desk_PowerCord", [(0.52, 0.45, 0.64), (0.74, 0.47, 0.50), (0.70, 0.52, 0.34), (0.66, 0.55, 0.32)], 0.005, col_d, mats["braided_black"])

    make_box("Desk_RearLED_Chan", (2.14, 0.014, 0.016), (0.00, 0.544, 0.730), col_d, mats["dark_alu"], bevel=0.002)
    make_box("Desk_RearLED_Glow", (2.12, 0.007, 0.010), (0.00, 0.552, 0.730), col_d, mats["led_deskstrip_wave"], bevel=0.001)
    make_box("Desk_Mat", (0.98, 0.44, 0.004), (-0.14, -0.06, 0.752), col_d, mats["desk_mat"], bevel=0.0015)

    vol = make_box("Room_AtmoVolume", (4.0, 3.6, 2.6), (-0.45, -1.0, 1.32), col_r, mats["atmo_volume"], bevel=0)
    vol.display_type = "WIRE"

# ---------- REALISTIC ARCHITECTURAL INDIRECT LIGHTING ----------
def build_lights():
    col = "Col_Lights"
    lights = {}

    def add_area(name, loc, rot_deg, energy, color, size, size_y=None, spread_deg=120):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.color = color
        ld.shape = "RECTANGLE" if size_y else "SQUARE"
        ld.size = size
        if size_y:
            ld.size_y = size_y
        ld.spread = math.radians(spread_deg)
        lo = bpy.data.objects.new(name, ld)
        lo.location = Vector(loc)
        lo.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
        link_obj(lo, col)
        lights[name] = lo
        return lo

    c_red = ACCENTS["crimson"]["light"]
    c_sc = ACCENTS["crimson"]["sconce"]

    # v6 Calibrated Focal Hierarchy: wall washes dialed back ~32% so curved 4K OLED is brightest focal magnet,
    # paired with crisp neutral-cool 5600K studio rims separating black PC, chair, speakers & desk edge!
    add_area("Light_DeskWallWash", (-0.02, 0.525, 0.79), (156, 0, 0), 14.5, c_red, 2.00, 0.055, spread_deg=105)
    add_area("Light_FloorBounce", (0.04, 0.36, 0.67), (0, 0, 0), 5.8, c_red, 1.65, 0.24, spread_deg=115)
    add_area("Light_GeoWallLines", (0.74, 0.50, 1.72), (-90, 0, 0), 7.8, c_sc, 0.56, 0.78, spread_deg=130)
    add_area("Light_AkupanelCove", (0.35, 0.525, 1.56), (-90, 0, -28), 5.4, c_red, 0.06, 1.55, spread_deg=110)
    add_area("Light_ShelfGlow_Upper", (1.03, 0.08, 1.81), (0, 0, 0), 3.8, c_sc, 0.12, 0.56, spread_deg=115)
    add_area("Light_UpperLedgeGraze", (-0.24, 0.50, 1.69), (0, 0, 0), 3.6, c_sc, 1.16, 0.07, spread_deg=110)
    add_area("Light_HeroShelfRim", (-0.24, 0.34, 2.22), (14, 0, 0), 2.4, (0.94, 0.96, 1.0), 1.05, 0.055, spread_deg=44)
    add_area("Light_CeilingCove", (0.55, 0.40, 2.62), (16, 0, 0), 4.0, c_sc, 1.15, 0.12, spread_deg=95)
    add_area("Light_MonitorTask", (-0.20, 0.04, 1.24), (-26, 0, 0), 2.0, (0.96, 0.94, 0.90), 0.38, 0.030, spread_deg=42)
    # Neutral-cool architectural studio rims (5600K) positioned OUTSIDE the glass reflection cone so tempered glass stays deep obsidian!
    add_area("Light_StudioRim", (-1.35, -1.25, 2.35), (40, 0, -42), 11.5, (0.76, 0.85, 1.0), 1.8, 1.2, spread_deg=115)
    add_area("Light_PCRimCool", (1.02, 0.40, 2.30), (18, 0, 145), 4.2, (0.78, 0.88, 1.0), 0.70, 0.45, spread_deg=68)
    return lights

# ---------- v6 CAMERAS (TELEPHOTO 50-62mm DETAILS + UNCLIPPED TIGHT FRAME-1 HOOK + WIDE REVEALS!) ----------
CAMERA_SPECS = [
    ("S01_TightHook",         (-0.20, -1.04, 1.050), (-0.20, 0.300, 1.040), 35.5, 5.6,  0.0, "crimson", "mon_hero_active.png"),
    ("S02_WireframeReveal",   (-0.10, -1.46, 1.095), (-0.02, 0.260, 1.035), 23.0, 4.5,  0.0, "crimson", "mon_hero_final.png"),
    ("S03_Drop1A_Sweep",      (-0.62, -1.50, 1.125), ( 0.08, 0.250, 1.005), 22.0, 4.0,  0.0, "crimson", "mon_work.png"),
    ("S04_TelephotoGear",     (-0.78, -0.96, 0.905), (-0.10, 0.080, 0.880), 58.0, 2.4, -1.5, "crimson", "mon_work.png"),
    ("S05_RightOrbitProof",   ( 0.48, -1.04, 1.075), ( 0.08, 0.240, 1.010), 28.0, 3.5,  0.0, "crimson", "mon_proof.png"),
    ("S06_TelephotoPCMacro",  (-0.24, -0.58, 1.035), ( 0.70, 0.185, 0.985), 60.0, 2.2,  0.8, "crimson", "mon_proof.png"),
    ("S07_Drop1B_BlueFlip",   (-0.78, -1.54, 1.300), ( 0.06, 0.240, 0.980), 22.0, 4.2,  0.0, "blue",    "mon_compare_blue.png"),
    ("S08_CrimsonSlamSketch", (-0.34, -0.90, 1.055), (-0.18, 0.300, 1.045), 42.0, 3.5,  1.8, "crimson", "mon_compare_crimson.png"),
    ("S09_WideFinale",        (-0.04, -1.62, 1.105), ( 0.00, 0.260, 1.040), 22.0, 5.0,  0.0, "crimson", "mon_hero_final.png"),
]

# ---------- v6 WIREFRAME ARCHITECTURAL BLUEPRINT MATERIAL (DARK OBSIDIAN VOID + RAZOR CAD LINES!) ----------
def make_wireframe_blueprint_mat(name="Mat_WireframeBlueprint"):
    """Pitch-black matte obsidian occlusion + razor-thin glowing crimson & Figma-blue architectural CAD wireframe lines
    — zero washed pink walls, matching your website's exact From-Sketch-to-Shipped wireframe aesthetic!"""
    m = bpy.data.materials.new(name)
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    # Pure deep dark obsidian holdout so backfaces never turn into messy spaghetti
    base = nt.nodes.new("ShaderNodeBsdfPrincipled")
    base.inputs["Base Color"].default_value = (0.002, 0.0025, 0.004, 1.0)
    base.inputs["Roughness"].default_value = 0.95
    if "Specular IOR Level" in base.inputs:
        base.inputs["Specular IOR Level"].default_value = 0.05

    # Razor-thin pixel-width wireframe edges (0.75px!) — zero flat-face fill!
    wf = nt.nodes.new("ShaderNodeWireframe")
    wf.use_pixel_size = True
    wf.inputs["Size"].default_value = 0.78

    # Subtle edge color blend: deep ruby-crimson core lines + crisp Figma-cyan (#2f8cff) rim tint on grazing angles!
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.30
    mix_col = nt.nodes.new("ShaderNodeMix"); mix_col.data_type = "RGBA"
    mix_col.inputs[6].default_value = (0.95, 0.025, 0.025, 1.0)   # razor crimson CAD lines
    mix_col.inputs[7].default_value = (0.14, 0.56, 1.0, 1.0)      # Figma blueprint cyan accents on edges!
    nt.links.new(lw.outputs["Fresnel"], mix_col.inputs["Factor"])

    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 1.55
    nt.links.new(mix_col.outputs[2], em.inputs["Color"])

    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(wf.outputs["Fac"], mix_sh.inputs["Fac"])
    nt.links.new(base.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(em.outputs["Emission"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return m

def apply_wireframe_mode(enable: bool, wf_mat, lights, saved_mats):
    """Toggles the ENTIRE 3D room, desk, PC & peripherals into architectural wireframe blueprint mode
    while keeping ONLY Monitor_Screen (and MiniBar_Screen) glowing 100% LIVE in full 4K OLED color!"""
    keep_live = {"Monitor_Screen"}
    if enable:
        saved_mats.clear()
        for o in bpy.data.objects:
            if o.type != "MESH":
                continue
            if o.name in keep_live or o.name == "Room_AtmoVolume":
                continue
            if o.name in ("PC_Glass_Left", "PC_Glass_Front"):
                o.hide_render = True
                continue
            saved_mats[o.name] = [slot.material for slot in o.material_slots]
            if len(o.data.materials) == 0:
                o.data.materials.append(wf_mat)
            else:
                for i in range(len(o.data.materials)):
                    o.data.materials[i] = wf_mat
        for l in lights.values():
            l.hide_render = True
    else:
        for o in bpy.data.objects:
            if o.type != "MESH":
                continue
            if o.name in ("PC_Glass_Left", "PC_Glass_Front"):
                o.hide_render = False
            if o.name in saved_mats:
                orig = saved_mats[o.name]
                for i, m in enumerate(orig):
                    if i < len(o.data.materials):
                        o.data.materials[i] = m
        for l in lights.values():
            l.hide_render = False

def build_cameras():
    col = "Col_Cameras"
    cams = {}
    for name, loc, tgt, lens, fstop, roll_deg, _acc, _tex in CAMERA_SPECS:
        t_emp = bpy.data.objects.new(f"{name}_Target", None)
        t_emp.location = Vector(tgt)
        link_obj(t_emp, col)

        cd = bpy.data.cameras.new(name)
        cd.lens = lens
        cd.sensor_width = 36.0
        cd.clip_start = 0.02
        cd.clip_end = 50.0
        cd.dof.use_dof = True
        cd.dof.focus_object = t_emp
        cd.dof.aperture_fstop = fstop
        cd.dof.aperture_blades = 9
        co = bpy.data.objects.new(name, cd)
        co.location = Vector(loc)
        link_obj(co, col)

        direction = Vector(tgt) - Vector(loc)
        co.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        if abs(roll_deg) > 0.01:
            co.rotation_mode = "XYZ"
            mat_r = co.rotation_euler.to_matrix() @ Matrix.Rotation(math.radians(roll_deg), 3, "Z")
            co.rotation_euler = mat_r.to_euler()
        cams[name] = co
    return cams

def set_theme_and_screen(mats, lights, accent_mode, mon_tex_name, wave_phase=0.28, live_frame=None):
    cfg = ACCENTS[accent_mode]
    rgb, hot, soft, lcol, scol, kacc = cfg["rgb"], cfg["hot"], cfg["soft"], cfg["light"], cfg["sconce"], cfg["key_acc"]

    for m_key, col_val in (
        ("led_accent", rgb), ("led_soft", soft), ("led_cove_indirect", scol),
        ("led_gpu_core", rgb), ("led_inf_core", hot), ("led_inf_dim", rgb),
    ):
        bsdf = mats[m_key].node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Emission Color"].default_value = (*col_val, 1.0)
            bsdf.inputs["Base Color"].default_value = (*col_val, 1.0)

    # Synchronized moving-light wave phase across Strimers, UNI FAN rails, O11D case strips, GPU fans, RAM, room coves & kinetic OLEDs!
    for m_key in ("strimer_wave", "fan_rail_wave", "case_rail_wave", "gpu_blade_radial",
                  "ram_grad", "led_deskstrip_wave", "led_cove_wave", "aio_lcd", "minibar"):
        nt = mats[m_key].node_tree
        n_acc = nt.nodes.get("AccentRGB")
        n_hot = nt.nodes.get("HotRGB")
        n_ph = nt.nodes.get("WavePhase")
        if n_acc: n_acc.outputs[0].default_value = (*rgb, 1.0)
        if n_hot: n_hot.outputs[0].default_value = (*hot, 1.0)
        if n_ph:  n_ph.outputs[0].default_value = wave_phase

    for m in DYNAMIC_HOOKS["mouse_rgb"]:
        em = next((n for n in m.node_tree.nodes if n.type == "EMISSION"), None)
        if em: em.inputs["Color"].default_value = (*rgb, 1.0)
    for m in DYNAMIC_HOOKS["sconce_em"]:
        em = next((n for n in m.node_tree.nodes if n.type == "EMISSION"), None)
        if em: em.inputs["Color"].default_value = (*scol, 1.0)
    for m in DYNAMIC_HOOKS["kb_accent_keys"]:
        bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf: bsdf.inputs["Base Color"].default_value = (*kacc, 1.0)
    for m in DYNAMIC_HOOKS["kb_switch_glow"]:
        bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf: bsdf.inputs["Emission Color"].default_value = (*rgb, 1.0)
    for m in DYNAMIC_HOOKS["kb_legend_glow"]:
        bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf: bsdf.inputs["Emission Color"].default_value = (min(1.0, rgb[0]*0.32 + 0.68), min(1.0, rgb[1]*0.32 + 0.68), min(1.0, rgb[2]*0.32 + 0.68), 1.0)
    for m in DYNAMIC_HOOKS["dac_led"]:
        bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf: bsdf.inputs["Emission Color"].default_value = (*rgb, 1.0)

    for lname in ("Light_DeskWallWash", "Light_FloorBounce", "Light_AkupanelCove"):
        if lname in lights:
            lights[lname].data.color = lcol
    for lname in ("Light_GeoWallLines", "Light_ShelfGlow_Upper", "Light_UpperLedgeGraze", "Light_CeilingCove"):
        if lname in lights:
            lights[lname].data.color = scol
    if "Light_HeroShelfRim" in lights:
        lights["Light_HeroShelfRim"].data.color = (0.78, 0.88, 1.0) if accent_mode == "blue" else (1.0, 0.86, 0.80)

    aio_path = os.path.join(TEX_DIR, f"live_aio_{accent_mode}", f"frame_{live_frame % 16:02d}.png") if live_frame is not None else os.path.join(TEX_DIR, cfg["aio"])
    mb_path  = os.path.join(TEX_DIR, f"live_minibar_{accent_mode}", f"frame_{live_frame % 16:02d}.png") if live_frame is not None else os.path.join(TEX_DIR, cfg["minibar"])
    for m_key, fp in (
        ("oled", os.path.join(TEX_DIR, mon_tex_name)),
        ("aio_lcd", aio_path),
        ("minibar", mb_path),
        ("topdock_oled", os.path.join(TEX_DIR, cfg["topdock"])),
        ("streamdeck_oled", os.path.join(TEX_DIR, cfg["streamdeck"])),
    ):
        tex_node = mats[m_key].node_tree.nodes.get("ScreenTex")
        if tex_node and os.path.exists(fp):
            img = bpy.data.images.load(fp, check_existing=True)
            img.colorspace_settings.name = "sRGB"
            tex_node.image = img

# ---------- SONY FX3 OPTICAL COMPOSITOR ----------
def setup_fx3_compositor(scene):
    try:
        ng = bpy.data.node_groups.new("V2_FX3_Optics", "CompositorNodeTree")
        ng.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        rl = ng.nodes.new("CompositorNodeRLayers")

        # v6 Calibrated Fog Glow: Threshold=1.85 catches moderated blood-crimson LEDs (4-6) cleanly
        # while staying safely ABOVE Mat_OLED_Monitor (1.24) so ZERO bloom blurs 4K portfolio text!
        gl = ng.nodes.new("CompositorNodeGlare")
        for k, val in (("Type", "Fog Glow"), ("Quality", "High"), ("Threshold", 1.85), ("Strength", 0.22), ("Size", 0.62)):
            if k in gl.inputs:
                gl.inputs[k].default_value = val

        ld = ng.nodes.new("CompositorNodeLensdist")
        ld.inputs["Distortion"].default_value = -0.002
        ld.inputs["Dispersion"].default_value = 0.0010
        ld.inputs["Fit"].default_value = True

        ns = ng.nodes.new("ShaderNodeTexNoise")
        ns.inputs["Scale"].default_value = 1500.0
        ns.inputs["Detail"].default_value = 2.0
        mix_g = ng.nodes.new("ShaderNodeMix")
        mix_g.data_type = "RGBA"
        mix_g.blend_type = "OVERLAY"
        mix_g.inputs["Factor"].default_value = 0.016

        out = ng.nodes.new("NodeGroupOutput")
        ng.links.new(rl.outputs["Image"], gl.inputs["Image"])
        ng.links.new(gl.outputs["Image"], ld.inputs["Image"])
        ng.links.new(ld.outputs["Image"], mix_g.inputs[6])
        ng.links.new(ns.outputs["Fac"], mix_g.inputs[7])
        ng.links.new(mix_g.outputs[2], out.inputs["Image"])
        scene.compositing_node_group = ng
        print("Compositor FX3 Optics configured (Threshold=2.6, OLED-safe halation).", flush=True)
    except Exception as e:
        scene.compositing_node_group = None
        print(f"Compositor fallback ({e}); disabled cleanly.", flush=True)

# ---------- MAIN BUILD & RENDER ----------
def main():
    t0 = time.time()
    bpy.ops.wm.open_mainfile(filepath=POLY_BLEND)

    for nm in ("Camera", "Key", "potted_plant_04_ground"):
        o = bpy.data.objects.get(nm)
        if o:
            bpy.data.objects.remove(o, do_unlink=True)

    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.max_bounces = 12
    sc.cycles.diffuse_bounces = 4
    sc.cycles.glossy_bounces = 8
    sc.cycles.transmission_bounces = 8
    sc.cycles.transparent_max_bounces = 8
    sc.cycles.volume_bounces = 1
    sc.cycles.sample_clamp_indirect = 10.0

    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
            gpus = [d for d in prefs.devices if d.type == backend]
            if gpus:
                for d in prefs.devices:
                    d.use = (d.type == backend)
                sc.cycles.device = "GPU"
                print(f"CYCLES_GPU={backend} ({[d.name for d in gpus]})", flush=True)
                break
        except Exception:
            pass

    if sc.world and sc.world.node_tree:
        bg = next((n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND"), None)
        if bg:
            bg.inputs["Strength"].default_value = 0.035

    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Base Contrast"
    except Exception:
        sc.view_settings.look = "None"
    sc.view_settings.exposure = 0.0

    setup_fx3_compositor(sc)

    m_vol = bpy.data.materials.new("Room_AtmoVolume")
    ntv = m_vol.node_tree; ntv.nodes.clear()
    ov = ntv.nodes.new("ShaderNodeOutputMaterial")
    pv = ntv.nodes.new("ShaderNodeVolumePrincipled")
    pv.inputs["Color"].default_value = (0.85, 0.88, 0.94, 1.0)
    pv.inputs["Density"].default_value = 0.0011
    pv.inputs["Anisotropy"].default_value = 0.40
    ntv.links.new(pv.outputs["Volume"], ov.inputs["Volume"])

    c_red = ACCENTS["crimson"]["rgb"]
    c_hot = ACCENTS["crimson"]["hot"]
    c_soft = ACCENTS["crimson"]["soft"]
    c_sconce = ACCENTS["crimson"]["sconce"]

    mats = {
        # 4K Poly Haven CC0 Architectural PBR Surfaces
        "wood_floor": load_polyhaven_pbr_from_disk("herringbone_parquet", "FloorHerringbone_4K", dark_mult=0.22, sat_mult=0.82, rough_mult=0.58, uv_scale=(2.4, 2.4, 1.0), coat=0.32, coat_rough=0.18, normal_str=0.95),
        "walnut_desk": load_polyhaven_pbr_from_disk("smoked_walnut_veneer", "SmokedWalnut_4K", dark_mult=0.24, sat_mult=0.85, rough_mult=0.62, uv_scale=(1.4, 1.4, 1.0), coat=0.18, coat_rough=0.18, normal_str=0.85),
        "wall_plaster": load_polyhaven_pbr_from_disk("plaster_grey_04", "VenetianPlaster_4K", dark_mult=0.075, sat_mult=0.40, rough_mult=0.90, uv_scale=(1.8, 1.8, 1.0), coat=0.02, normal_str=0.75),
        "wall_concrete": load_polyhaven_pbr_from_disk("concrete_panels", "ArchConcrete_4K", dark_mult=0.10, sat_mult=0.35, rough_mult=0.88, uv_scale=(1.5, 1.5, 1.0), coat=0.03, normal_str=0.90),
        "studio_rug": load_polyhaven_pbr_from_disk("wool_boucle", "StudioRugBoucle_4K", dark_mult=0.065, sat_mult=0.30, rough_mult=1.0, uv_scale=(4.0, 4.0, 1.0), coat=0.0, normal_str=1.10),
        "leather_dark": load_polyhaven_pbr_from_disk("fabric_leather_02", "LeatherDark_2K", dark_mult=0.028, sat_mult=0.65, rough_mult=0.92, uv_scale=(3.5, 3.5, 1.0), coat=0.03, coat_rough=0.35, normal_str=0.9),
        # Hardware & Studio Materials
        "felt_black": make_pbr_mat("Acoustic_Felt", (0.010, 0.010, 0.013), metallic=0.0, rough_lo=0.90, rough_hi=0.97, noise_scale=110.0, bump_str=0.12),
        "dark_alu": make_pbr_mat("Dark_Anodized_Alu", (0.018, 0.020, 0.025), metallic=0.84, rough_lo=0.18, rough_hi=0.30, noise_scale=75.0, bump_str=0.025, coat=0.16),
        "dark_pbt": make_pbr_mat("Matte_Black_PBT", (0.014, 0.015, 0.019), metallic=0.06, rough_lo=0.34, rough_hi=0.46, noise_scale=140.0, bump_str=0.045),
        "blade_matte_black": make_pbr_mat("FanBlade_MatteBlack", (0.012, 0.013, 0.017), metallic=0.08, rough_lo=0.26, rough_hi=0.38, noise_scale=110.0, bump_str=0.03, coat=0.12),
        "gunmetal": make_pbr_mat("Gunmetal_Steel", (0.040, 0.043, 0.052), metallic=0.88, rough_lo=0.18, rough_hi=0.30, noise_scale=85.0, bump_str=0.03),
        "heatsink_metal": make_pbr_mat("Heatsink_Aluminum", (0.085, 0.090, 0.105), metallic=0.94, rough_lo=0.24, rough_hi=0.38, noise_scale=220.0, bump_str=0.14),
        "brushed_metal": make_pbr_mat("Brushed_Alloy", (0.24, 0.26, 0.30), metallic=0.96, rough_lo=0.15, rough_hi=0.26, noise_scale=140.0, bump_str=0.035),
        "chrome_dark": make_pbr_mat("Dark_Chrome", (0.48, 0.50, 0.55), metallic=0.98, rough_lo=0.05, rough_hi=0.12, noise_scale=100.0, bump_str=0.01),
        "pcb_dark": make_pbr_mat("PCB_MatteBlack", (0.012, 0.013, 0.017), metallic=0.18, rough_lo=0.30, rough_hi=0.46, noise_scale=180.0, bump_str=0.06),
        "rubber_matte": make_pbr_mat("Rubber_Grommet", (0.014, 0.014, 0.016), metallic=0.0, rough_lo=0.72, rough_hi=0.86, noise_scale=130.0, bump_str=0.06),
        "desk_mat": make_pbr_mat("DeskMat_Obsidian", (0.008, 0.009, 0.011), metallic=0.0, rough_lo=0.88, rough_hi=0.96, noise_scale=320.0, bump_str=0.12),
        "braided_black": make_pbr_mat("Braided_Black", (0.016, 0.017, 0.021), metallic=0.0, rough_lo=0.68, rough_hi=0.84, noise_scale=240.0, bump_str=0.16),
        "braided_silver": make_pbr_mat("Braided_Silver", (0.36, 0.39, 0.44), metallic=0.55, rough_lo=0.34, rough_hi=0.48, noise_scale=280.0, bump_str=0.18),
        "glass": make_tempered_glass_mat("Tempered_Glass"),
        "frame_glass": make_tempered_glass_mat("Museum_Frame_Glass"),
        "inf_glass": make_infinity_lens_mat("Infinity_Mirror_Glass"),
        # ALL TRUE 4K GLOSSY QD-OLED DISPLAYS (Calibrated Is Camera Ray + Anti-Reflective Jet Black!)
        "oled": make_calibrated_oled_mat("Mat_OLED_Monitor", "mon_hero_active.png", cam_strength=1.24, gi_strength=2.4, gamma_comp=0.94, sat_comp=1.08, coat=0.22, rough=0.024, kinetic_shimmer=False),
        "minibar": make_calibrated_oled_mat("Mat_MiniBar_Screen", "minibar_crimson.png", cam_strength=1.30, gi_strength=1.9, gamma_comp=0.94, sat_comp=1.10, coat=0.14, rough=0.024, kinetic_shimmer=False),
        "aio_lcd": make_calibrated_oled_mat("Mat_AIO_LCD", "aio_panorama_crimson.png", cam_strength=1.42, gi_strength=2.4, gamma_comp=0.94, sat_comp=1.10, coat=0.82, rough=0.015, kinetic_shimmer=False),
        "topdock_oled": make_calibrated_oled_mat("Mat_TopDock_OLED", "topdock_crimson.png", cam_strength=1.25, gi_strength=1.4, gamma_comp=0.95, sat_comp=1.05, coat=0.55, rough=0.020, kinetic_shimmer=False),
        "streamdeck_oled": make_calibrated_oled_mat("Mat_StreamDeck_OLED", "streamdeck_crimson.png", cam_strength=1.22, gi_strength=1.1, gamma_comp=0.95, sat_comp=1.05, coat=0.60, rough=0.022, kinetic_shimmer=False),
        # ACCURATE SYNCHRONIZED MOVING-LIGHT SHADERS (v6 AgX Deep Blood-Crimson Strengths!)
        "strimer_wave": make_strimer_meteor_mat("Mat_StrimerWave", c_red, c_hot, phase=0.28),
        "fan_rail_wave": make_traveling_rail_mat("Mat_FanRailWave", c_red, c_hot, travel_dir=(0.25, -0.45, -0.85), freq=1.65, base_str=0.32, peak_str=5.8, tail_start=0.34, peak_pos=0.86, phase=0.28),
        "case_rail_wave": make_traveling_rail_mat("Mat_CaseRailWave", c_red, c_hot, travel_dir=(0.55, 0.80, 0.15), freq=1.15, base_str=1.2, peak_str=5.2, tail_start=0.24, peak_pos=0.84, phase=0.28),
        "gpu_blade_radial": make_gpu_radial_blade_mat("Mat_GPU_RadialBlades", c_red, c_hot, phase=0.28),
        "ram_grad": make_ram_gradient_mat("Mat_RAM_Gradient", c_red, c_hot, phase=0.28),
        "led_deskstrip_wave": make_traveling_rail_mat("LED_DeskStripWave", c_red, c_hot, travel_dir=(0.85, 0.0, 0.15), freq=0.52, base_str=1.3, peak_str=4.2, tail_start=0.20, peak_pos=0.78, tail_pow=1.8, phase=0.28),
        "led_cove_wave": make_traveling_rail_mat("LED_CoveWave", c_sconce, c_hot, travel_dir=(0.0, 0.0, -0.90), freq=0.58, base_str=1.2, peak_str=3.8, tail_start=0.20, peak_pos=0.80, tail_pow=1.8, phase=0.28),
        "led_accent": make_emissive_mat("LED_Accent", c_red, strength=3.6),
        "led_soft": make_emissive_mat("LED_Soft", c_soft, strength=2.6),
        "led_cove_indirect": make_emissive_mat("LED_CoveIndirect", c_sconce, strength=2.6),
        "led_task": make_emissive_mat("LED_TaskWarm", (1.0, 0.92, 0.84), strength=1.25),
        "led_gpu_core": make_emissive_mat("LED_GPU_HubCore", c_red, strength=3.0),
        "led_inf_core": make_emissive_mat("LED_Inf_Core", c_hot, strength=4.2),
        "led_inf_dim": make_emissive_mat("LED_Inf_Dim", c_red, strength=1.8),
        "atmo_volume": m_vol,
    }

    build_architectural_room_and_desk(mats)
    build_curved_monitor(-0.20, 0.30, 1.063, mats)
    build_pc_tower((0.71, 0.185, 0.750), 20.0, mats)
    build_open_source_peripherals(mats)
    lights = build_lights()
    cams = build_cameras()
    wf_mat = make_wireframe_blueprint_mat()
    saved_mats = {}

    sc.camera = cams["S03_Drop1A_Sweep"]
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    print(f"v6.0 Isolated Scene saved to {OUT_BLEND} in {time.time()-t0:.1f}s", flush=True)

    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    sc.render.image_settings.file_format = "PNG"

    if "--v6-proof" in argv:
        proof_specs = [
            ("S01_TightHook",         False),
            ("S02_WireframeReveal",   True),
            ("S06_TelephotoPCMacro",  False),
            ("S09_WideFinale",        False),
        ]
        spec_map = {s[0]: s for s in CAMERA_SPECS}
        sc.render.resolution_x, sc.render.resolution_y = 648, 1152
        sc.cycles.samples = 44
        for cname, is_wf in proof_specs:
            name, _loc, _tgt, _lens, _fstop, _roll, accent, mon_tex = spec_map[cname]
            apply_wireframe_mode(is_wf, wf_mat, lights, saved_mats)
            set_theme_and_screen(mats, lights, accent, mon_tex, wave_phase=0.28, live_frame=4)
            sc.camera = cams[name]
            out_png = os.path.join(PREV_DIR, f"{name}.png")
            sc.render.filepath = out_png
            tr = time.time()
            bpy.ops.render.render(write_still=True)
            print(f"V6_PROOF {name} (wf={is_wf}) in {time.time()-tr:.1f}s", flush=True)
        apply_wireframe_mode(False, wf_mat, lights, saved_mats)

    if "--motion-strip" in argv:
        # Render 8 smooth animated live frames across the 16-frame seamless loop for Crimson Macro
        # (showing LIVE moving anime girl on the curved CPU OLED + multi-lane Strimers + UNI FAN chase + spinning GPU fans!)
        # + 4 phases for Blue Match!
        m_dir = os.path.join(PREV_DIR, "motion_frames")
        os.makedirs(m_dir, exist_ok=True)
        jobs = [
            ("CAM_06_TowerMacro",   "crimson", "mon_proof.png",        540, 960, 32, 8),
            ("CAM_00_PhotoMatchPC", "blue",    "mon_compare_blue.png", 640, 640, 36, 4),
        ]
        for cam_name, acc, tex, rx, ry, smp, n_st in jobs:
            sc.camera = cams[cam_name]
            sc.render.resolution_x, sc.render.resolution_y = rx, ry
            sc.cycles.samples = smp
            for idx in range(n_st):
                ph = idx / float(n_st)
                l_fi = int(round(ph * 16)) % 16
                set_theme_and_screen(mats, lights, acc, tex, wave_phase=ph, live_frame=l_fi)
                for g_i in range(3):
                    fo = bpy.data.objects.get(f"PC_GPU_Fan_{g_i}")
                    if fo:
                        fo.rotation_euler = Euler((math.radians(idx * (360.0 / n_st) * 0.5 + g_i * 15), 0, 0), "XYZ")
                out_p = os.path.join(m_dir, f"{cam_name}_p{idx}.png")
                sc.render.filepath = out_p
                tr = time.time()
                bpy.ops.render.render(write_still=True)
                print(f"MOTION_FRAME {cam_name}_p{idx} (phase={ph:.2f}, live_fi={l_fi:02d}) in {time.time()-tr:.1f}s", flush=True)

    if "--photo-check" in argv or "--render-previews" in argv:
        if "--photo-check" in argv:
            subset = {"CAM_00_PhotoMatchPC", "CAM_01_FrontHook", "CAM_03_Hero34Sweep", "CAM_06_TowerMacro", "CAM_07A_BlueFlipWide", "CAM_08_WideFinale"}
            specs = [s for s in CAMERA_SPECS if s[0] in subset]
            for name, _loc, _tgt, _lens, _fstop, _roll, accent, mon_tex in specs:
                set_theme_and_screen(mats, lights, accent, mon_tex, wave_phase=0.28)
                sc.camera = cams[name]
                if name == "CAM_00_PhotoMatchPC":
                    sc.render.resolution_x, sc.render.resolution_y = 900, 900
                    sc.cycles.samples = 48
                else:
                    sc.render.resolution_x, sc.render.resolution_y = 648, 1152
                    sc.cycles.samples = 36
                out_png = os.path.join(PREV_DIR, f"{name}.png")
                sc.render.filepath = out_png
                tr = time.time()
                bpy.ops.render.render(write_still=True)
                print(f"RENDERED {name} ({sc.render.resolution_x}x{sc.render.resolution_y} @ {sc.cycles.samples}s) in {time.time()-tr:.1f}s", flush=True)
        else:
            hero_set = {"CAM_00_PhotoMatchPC", "CAM_01_FrontHook", "CAM_03_Hero34Sweep", "CAM_06_TowerMacro", "CAM_07A_BlueFlipWide", "CAM_08_WideFinale"}
            for name, _loc, _tgt, _lens, _fstop, _roll, accent, mon_tex in CAMERA_SPECS:
                set_theme_and_screen(mats, lights, accent, mon_tex, wave_phase=0.28)
                sc.camera = cams[name]
                if name == "CAM_00_PhotoMatchPC":
                    sc.render.resolution_x, sc.render.resolution_y = 1080, 1080
                    sc.cycles.samples = 64
                elif name in hero_set:
                    sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
                    sc.cycles.samples = 64
                else:
                    sc.render.resolution_x, sc.render.resolution_y = 720, 1280
                    sc.cycles.samples = 48
                out_png = os.path.join(PREV_DIR, f"{name}.png")
                sc.render.filepath = out_png
                tr = time.time()
                bpy.ops.render.render(write_still=True)
                print(f"RENDERED {name} ({sc.render.resolution_x}x{sc.render.resolution_y} @ {sc.cycles.samples}s) in {time.time()-tr:.1f}s", flush=True)

if __name__ == "__main__":
    main()
