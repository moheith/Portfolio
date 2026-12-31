# video/V2/blender/build_pc_scene.py — v3.0 ARCHITECTURAL STUDIO + OPEN-SOURCE ASSETS + CALIBRATED OLED
# Indistinguishable-from-real dark architectural creator studio for Blender 5.2.3 LTS (Cycles OPTIX + AgX).
#
# Open-Source / Royalty-Free High-Poly 3D Assets (100% Customizable Materials):
#   - Headphones + Stand:   BlenderKit "Generic Headset with Stand Black" (13.5K polys, Demycs)
#   - Studio Speakers:      BlenderKit "Speaker Q Acoustics 3020i" x2 (8.8K polys each, Cesar Castro)
#   - Ergonomic Chair:      BlenderKit "HM Embody Gaming Chair Graphite/Black" (34.8K polys, Demycs)
#   - Mechanical Keyboard:  BlenderKit "Aluminum 75% Mechanical Keyboard" (137K polys, 352 parts, Zaki Ullah)
#   - Gaming Mouse:         BlenderKit "Logitech G102 LIGHTSYNC Gaming Mouse" (2.9K polys, Vlad Racovita)
#   - Audio Interface:      BlenderKit "Audio Interface" Focusrite-style (3.7K polys, Per F)
#   - Architectural Sconce: BlenderKit "Asset Brynie Iron Metal LED" (2.3K polys, Yuriy Madar)
#   - Acoustic Slat Wall:   BlenderKit "Acoustic Wood Panel 1" (4.8K polys, Michal CG)
#   - Botanical Plants:     BlenderKit "Indoor Plant Kit.012" (7.2K) + "Small Monstera" (33K) + Poly Haven CC0
#   - Studio Decor (CC0):   Poly Haven Camera_01 (21K), hanging_picture_frame_01, decorative_book_set_01,
#                           ceramic_vase_01, potted_plant_04
#   - Architectural PBR:    Poly Haven 2K CC0 plaster_grey_04, concrete_panels, smoked_walnut_veneer,
#                           black_walnut_veneer_02, herringbone_parquet, wool_boucle, fabric_leather_02
#   - Hero PC Tower:        Custom precision Lian Li O11D EVO RGB (tilted 11.5-deg triple-fan RTX GPU,
#                           90-deg curved TRYX Panorama AMOLED, 9x UNI FAN infinity hubs, 12-rib traveling-wave Strimers).
import bpy
import bmesh
import math
import os
import sys
import time
from mathutils import Vector, Euler, Matrix

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
V2_DIR = os.path.dirname(SCRIPT_DIR)
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
CACHE_DIR = os.path.join(SCRIPT_DIR, "assets_cache")
BK_DIR = os.path.join(CACHE_DIR, "blenderkit")
PH_MOD_DIR = os.path.join(CACHE_DIR, "polyhaven_models")
PREV_DIR = os.path.join(V2_DIR, "previews")
POLY_BLEND = os.path.join(CACHE_DIR, "polyhaven_pack.blend")
OUT_BLEND = os.path.join(SCRIPT_DIR, "pc_setup_v2.blend")
os.makedirs(PREV_DIR, exist_ok=True)

# 100% Customizable Theme & Room Presets (swappable per shot or per beat!)
ACCENTS = {
    "crimson": {
        "rgb": (1.0, 0.010, 0.006),
        "hot": (1.0, 0.085, 0.038),
        "soft": (0.95, 0.016, 0.010),
        "light": (1.0, 0.014, 0.012),      # deep ruby-crimson room wash (matches LUZ ROJA, never orange!)
        "sconce": (1.0, 0.068, 0.038),     # refined deep architectural ruby-rose sconce wash
        "key_acc": (0.36, 0.014, 0.012),   # deep satin anodized crimson Esc/Enter keycaps
        "aio": "aio_panorama_crimson.png",
        "minibar": "minibar_crimson.png",
    },
    "blue": {
        "rgb": (0.0, 0.56, 1.0),
        "hot": (0.04, 0.76, 1.0),
        "soft": (0.0, 0.42, 0.95),
        "light": (0.02, 0.54, 1.0),
        "sconce": (0.10, 0.60, 1.0),      # crisp architectural ice-blue sconce wash
        "key_acc": (0.015, 0.14, 0.36),   # deep anodized sapphire Esc/Enter keycaps
        "aio": "aio_panorama_blue.png",
        "minibar": "minibar_blue.png",
    },
}

POLY_CACHE_ROOT = os.path.join(os.path.expanduser("~"), ".cache", "blender-cli", "polyhaven")

# Registry of dynamic customizable material handles updated by set_theme_and_screen()
DYNAMIC_HOOKS = {
    "mouse_rgb": [],
    "sconce_em": [],
    "kb_accent_keys": [],
    "kb_switch_glow": [],
    "kb_legend_glow": [],
    "dac_led": [],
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

# ---------- OPEN-SOURCE .BLEND ASSET LOADER (AUTO-GROUNDING + ISOLATED MATERIALS!) ----------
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
    # Remove any cameras/lights bundled inside downloaded assets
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

    # Prefix object names to keep scene tidy and avoid collisions; attach top-level objects to root
    loaded_set = set(clean)
    for o in clean:
        o.name = f"{prefix}_{o.name}"
        link_obj(o, col_name)
        if o.parent is None or o.parent not in loaded_set:
            o.parent = root

    # Apply requested rotation & scale on root first, then measure exact world bounds for grounding!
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
            # Darken Base Color (handles both linked textures and flat color sockets cleanly!)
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

# ---------- PHOTOREALISTIC PROCEDURAL & CALIBRATED SHADERS ----------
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

def make_strimer_wave_mat(name, rgb, hot_rgb, phase=0.28):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.72, 0.78, 0.84, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.24
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.35
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.65
        bsdf.inputs["Coat Roughness"].default_value = 0.10

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])

    ph = nt.nodes.new("ShaderNodeValue")
    ph.name = "WavePhase"
    ph.outputs[0].default_value = phase

    add_p = nt.nodes.new("ShaderNodeMath")
    add_p.operation = "ADD"
    nt.links.new(sep.outputs["X"], add_p.inputs[0])
    nt.links.new(ph.outputs[0], add_p.inputs[1])

    mul_tau = nt.nodes.new("ShaderNodeMath")
    mul_tau.operation = "MULTIPLY"
    mul_tau.inputs[1].default_value = 2.0 * math.pi * 1.45
    nt.links.new(add_p.outputs["Value"], mul_tau.inputs[0])

    sn = nt.nodes.new("ShaderNodeMath")
    sn.operation = "SINE"
    nt.links.new(mul_tau.outputs["Value"], sn.inputs[0])

    mr_w = nt.nodes.new("ShaderNodeMapRange")
    mr_w.inputs["From Min"].default_value = -1.0
    mr_w.inputs["From Max"].default_value = 1.0
    mr_w.inputs["To Min"].default_value = 0.0
    mr_w.inputs["To Max"].default_value = 1.0
    nt.links.new(sn.outputs["Value"], mr_w.inputs["Value"])

    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 5.5
    nt.links.new(mr_w.outputs["Result"], pw.inputs[0])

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
    str_mr.inputs["To Min"].default_value = 1.2
    str_mr.inputs["To Max"].default_value = 8.8
    nt.links.new(pw.outputs["Value"], str_mr.inputs["Value"])
    nt.links.new(str_mr.outputs["Result"], bsdf.inputs["Emission Strength"])

    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 160.0
    ns.inputs["Detail"].default_value = 5.0
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.06
    bp.inputs["Distance"].default_value = 0.0008
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m

def make_gpu_radial_blade_mat(name, rgb, hot_rgb):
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
    pw.inputs[1].default_value = 1.6
    nt.links.new(fall.outputs["Result"], pw.inputs[0])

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
    str_mr.inputs["To Min"].default_value = 0.14
    str_mr.inputs["To Max"].default_value = 6.4
    nt.links.new(pw.outputs["Value"], str_mr.inputs["Value"])
    nt.links.new(str_mr.outputs["Result"], bsdf.inputs["Emission Strength"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m

def make_ram_gradient_mat(name, rgb, hot_rgb):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.82, 0.85, 0.90, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.28
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.45

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    grad = nt.nodes.new("ShaderNodeMapRange")
    grad.interpolation_type = "SMOOTHSTEP"
    grad.inputs["From Min"].default_value = 0.05
    grad.inputs["From Max"].default_value = 0.92
    grad.inputs["To Min"].default_value = 0.35
    grad.inputs["To Max"].default_value = 1.0
    nt.links.new(sep.outputs["Z"], grad.inputs["Value"])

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
    str_mr.inputs["From Min"].default_value = 0.35
    str_mr.inputs["From Max"].default_value = 1.0
    str_mr.inputs["To Min"].default_value = 1.4
    str_mr.inputs["To Max"].default_value = 4.4
    nt.links.new(grad.outputs["Result"], str_mr.inputs["Value"])
    nt.links.new(str_mr.outputs["Result"], bsdf.inputs["Emission Strength"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m

def make_wave_strip_mat(name, rgb, hot_rgb, base_str=2.6, peak_str=6.2, freq=0.65, phase=0.2):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.22
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    ph = nt.nodes.new("ShaderNodeValue"); ph.name = "WavePhase"
    ph.outputs[0].default_value = phase
    add = nt.nodes.new("ShaderNodeMath"); add.operation = "ADD"
    nt.links.new(sep.outputs["X"], add.inputs[0])
    nt.links.new(ph.outputs[0], add.inputs[1])
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = freq * 2.0 * math.pi
    nt.links.new(add.outputs["Value"], mul.inputs[0])
    sn = nt.nodes.new("ShaderNodeMath"); sn.operation = "SINE"
    nt.links.new(mul.outputs["Value"], sn.inputs[0])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -1.0; mr.inputs["From Max"].default_value = 1.0
    mr.inputs["To Min"].default_value = 0.0; mr.inputs["To Max"].default_value = 1.0
    nt.links.new(sn.outputs["Value"], mr.inputs["Value"])
    pw = nt.nodes.new("ShaderNodeMath"); pw.operation = "POWER"
    pw.inputs[1].default_value = 2.6
    nt.links.new(mr.outputs["Result"], pw.inputs[0])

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
    str_mr.inputs["From Min"].default_value = 0.0; str_mr.inputs["From Max"].default_value = 1.0
    str_mr.inputs["To Min"].default_value = base_str; str_mr.inputs["To Max"].default_value = peak_str
    nt.links.new(pw.outputs["Value"], str_mr.inputs["Value"])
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

def make_calibrated_screen_mat(name, img_filename, cam_strength=1.08, gi_strength=2.3,
                               gamma_comp=0.90, sat_comp=1.10, coat=0.14, rough=0.045):
    # Physically calibrated OLED/AMOLED display shader under Blender 5.2 AgX:
    # - Camera Rays (Is Camera Ray == 1): true-to-life 1:1 natural color, zero highlight blowout,
    #   zero crushed shadows on Mohieth's portrait/UI cards, zero AgX pastel shift, zero bloom smear!
    # - GI / Glossy / Diffuse Rays (Is Camera Ray == 0): richer emission strength so the monitor
    #   realistically illuminates the desk mat, mechanical keyboard, speakers & PC glass!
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

    # Subtle AgX camera-ray color compensation (lifts toe out of black crush & restores crimson richness)
    gam = nt.nodes.new("ShaderNodeGamma")
    gam.inputs["Gamma"].default_value = gamma_comp
    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Saturation"].default_value = sat_comp
    hsv.inputs["Value"].default_value = 1.0
    nt.links.new(tex.outputs["Color"], gam.inputs["Color"])
    nt.links.new(gam.outputs["Color"], hsv.inputs["Color"])

    # Camera Ray Shader: Anti-reflective OLED glass substrate + natural calibrated display emission
    cam_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    cam_bsdf.inputs["Base Color"].default_value = (0.001, 0.001, 0.0015, 1.0)
    cam_bsdf.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in cam_bsdf.inputs:
        cam_bsdf.inputs["Specular IOR Level"].default_value = 0.16
    if "Coat Weight" in cam_bsdf.inputs:
        cam_bsdf.inputs["Coat Weight"].default_value = coat
        cam_bsdf.inputs["Coat Roughness"].default_value = 0.035
    nt.links.new(hsv.outputs["Color"], cam_bsdf.inputs["Emission Color"])
    cam_bsdf.inputs["Emission Strength"].default_value = cam_strength

    # Non-Camera Ray Shader (GI bounce & glossy reflections on desk/PC glass)
    gi_em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(tex.outputs["Color"], gi_em.inputs["Color"])
    gi_em.inputs["Strength"].default_value = gi_strength

    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
    nt.links.new(gi_em.outputs["Emission"], mix.inputs[1])   # Fac=0 -> GI / Glossy rays
    nt.links.new(cam_bsdf.outputs["BSDF"], mix.inputs[2])    # Fac=1 -> Camera rays
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return m

def load_polyhaven_pbr_from_disk(asset_id, mat_name, dark_mult=0.30, sat_mult=0.88, rough_mult=0.65,
                                 uv_scale=(2.4, 2.4, 1.0), coat=0.0, coat_rough=0.14, normal_str=0.85,
                                 use_box_proj=False):
    folder = os.path.join(POLY_CACHE_ROOT, asset_id, "2k")
    def find_map(suf):
        for ext in (".jpg", ".png"):
            p = os.path.join(folder, f"{asset_id}_{suf}_2k{ext}")
            if os.path.exists(p):
                return p
        return None

    diff_p = find_map("diff")
    rough_p = find_map("rough")
    nor_p = find_map("nor_gl")
    if not diff_p:
        print(f"WARN: Missing cached Poly Haven map for {asset_id} in {folder}", flush=True)
        return make_pbr_mat(mat_name, (0.04, 0.035, 0.035), 0.0, 0.35, 0.55)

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

# ---------- BUILD CURVED 32" OLED MONITOR & SLIM BAR ----------
def build_curved_monitor(center_x, center_y, center_z, mats):
    col = "Col_Monitor"
    piv = bpy.data.objects.new("Monitor_Root", None)
    piv.location = Vector((center_x, center_y, center_z))
    link_obj(piv, col)

    W, H, R, segs_x = 0.720, 0.405, 1.65, 48

    # 1. Curved OLED glass panel facing -Y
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

    # 2. Curved ultra-thin bezel + contoured anodized rear housing
    bm2 = bmesh.new()
    bw_l, bw_r, bw_t, bw_b = 0.006, 0.006, 0.006, 0.014
    W2, H2 = W + bw_l + bw_r, H + bw_t + bw_b
    z_off = (bw_t - bw_b) * 0.5
    front_b, front_t, back_b, back_t = [], [], [], []
    for i in range(segs_x + 1):
        u = i / segs_x
        x_flat = (u - 0.5) * W2
        theta = x_flat / R
        x = R * math.sin(theta)
        y_f = -R * (1.0 - math.cos(theta)) + 0.0022
        y_b = y_f + 0.020 + 0.018 * math.cos(math.pi * (u - 0.5))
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
    add_bevel(body, width=0.002, segments=2)

    make_box("Monitor_PowerLED", (0.012, 0.0025, 0.002), (0.0, 0.001, -H * 0.5 - 0.007), col, mats["led_accent"], bevel=0.0004, parent=piv)
    make_ring_mesh("Monitor_RearHalo", 0.145, 0.135, 0.006, (0.0, 0.041, 0.0), col, mats["led_soft"], rot=(math.radians(90), 0, 0), segs=40, parent=piv)

    # Articulated Desk-Clamp Monitor Arm + routed braided display cables
    desk_z_rel = 0.750 - center_z
    arm_y_rel = 0.48 - center_y
    make_box("Monitor_VESA", (0.115, 0.018, 0.115), (0.0, 0.046, 0.0), col, mats["gunmetal"], bevel=0.003, parent=piv)
    make_cyl("Monitor_Arm_Post", 0.022, abs(desk_z_rel) + 0.05, (0.0, arm_y_rel, desk_z_rel * 0.5 + 0.02), col, mats["dark_alu"], parent=piv)
    make_box("Monitor_Arm_Clamp", (0.095, 0.095, 0.030), (0.0, arm_y_rel, desk_z_rel + 0.015), col, mats["gunmetal"], bevel=0.004, parent=piv)
    make_curve_tube("Monitor_Arm_Link", [(0.0, arm_y_rel, 0.02), (0.0, (arm_y_rel + 0.05) * 0.5, 0.04), (0.0, 0.052, 0.0)], 0.016, col, mats["dark_alu"], parent=piv)
    make_curve_tube("Monitor_Cable_DP", [(-0.04, 0.035, -0.09), (-0.02, 0.16, -0.14), (0.02, arm_y_rel - 0.02, desk_z_rel + 0.04), (0.04, arm_y_rel + 0.04, desk_z_rel - 0.04)], 0.0042, col, mats["braided_black"], parent=piv)

    # Top BenQ-style Asymmetric Monitor Light Bar (subtle matte aluminum housing)
    lb_z = H * 0.5 + 0.023
    make_cyl("Monitor_LightBar_Tube", 0.010, 0.44, (0.0, -0.022, lb_z), col, mats["dark_alu"], rot=(0, math.radians(90), 0), verts=28, bevel=0.002, parent=piv)
    make_box("Monitor_LightBar_Clamp", (0.052, 0.052, 0.022), (0.0, 0.010, lb_z - 0.004), col, mats["gunmetal"], bevel=0.003, parent=piv)
    make_box("Monitor_LightBar_Diffuser", (0.40, 0.006, 0.0022), (0.0, -0.026, lb_z - 0.0095), col, mats["led_task"], bevel=0.0004, parent=piv)

    # Slim Secondary Mini Bar Display right beneath monitor
    mb_piv = bpy.data.objects.new("MiniBar_Root", None)
    mb_piv.location = Vector((center_x, 0.145, 0.795))
    mb_piv.rotation_euler = Euler((math.radians(-24), 0, 0), "XYZ")
    link_obj(mb_piv, col)
    make_box("MiniBar_Body", (0.390, 0.012, 0.092), (0, 0.006, 0), col, mats["dark_alu"], bevel=0.0025, parent=mb_piv)
    bm3 = bmesh.new()
    uv3 = bm3.loops.layers.uv.new("UVMap")
    mw, mh = 0.376, 0.082
    f3 = bm3.faces.new((
        bm3.verts.new((-mw/2, -0.0008, -mh/2)),
        bm3.verts.new((+mw/2, -0.0008, -mh/2)),
        bm3.verts.new((+mw/2, -0.0008, +mh/2)),
        bm3.verts.new((-mw/2, -0.0008, +mh/2)),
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
    make_box("MiniBar_Stand", (0.16, 0.042, 0.007), (center_x, 0.175, 0.7575), col, mats["gunmetal"], bevel=0.002)
    return piv

# ---------- LIAN LI UNI FAN SL-INF / TL ----------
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

    if show_side_strips:
        for sx in (-1, 1):
            make_box(f"{name}_SideLine_{sx}", (0.0016, sz - cham * 2.1, 0.0016), (sx * (hs - 0.002), 0, hz + 0.0005), col, mats["led_thin"], bevel=0.0002, parent=fp)
            make_box(f"{name}_SideBezel_{sx}", (0.0024, sz * 0.72, 0.0095), (sx * (hs + 0.0004), 0, 0), col, mats["dark_alu"], bevel=0.0005, parent=fp)
            make_box(f"{name}_SideRail_{sx}", (0.0014, sz * 0.64, 0.0018), (sx * (hs + 0.0014), 0, 0), col, mats["led_thin"], bevel=0.0002, parent=fp)
            for sy in (-1, 1):
                cx = sx * (hs - cham * 0.52)
                cy = sy * (hs - cham * 0.52)
                ang = math.radians(-45 if (sx * sy > 0) else 45)
                make_box(f"{name}_ChamLine_{sx}_{sy}", (cham * 1.18, 0.0016, 0.0016), (cx, cy, hz + 0.0005), col, mats["led_thin"], rot=(0, 0, ang), bevel=0.0002, parent=fp)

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
            oy = cy + dy * t_hit
            oz = dz * t_hit
            iy = cy + dy * r_hole
            iz = dz * r_hole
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

    for l_i in range(3):
        y_line = -L * 0.5 + 0.008 + l_i * 0.0055
        z_len = 0.044 - l_i * 0.008
        make_box(f"PC_GPU_CornerL_{l_i}", (0.0022, 0.0018, z_len), (x_front - 0.0006, y_line, H * 0.5 - 0.012 - z_len * 0.5), col, mats["led_thin"], bevel=0.0003, parent=gp)
    make_box("PC_GPU_BotLightbar", (0.004, L * 0.58, 0.0032), (x_front - 0.001, 0.038, -H * 0.5 - 0.008), col, mats["led_thin"], bevel=0.0004, parent=gp)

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

# ---------- BUILD TRYX PANORAMA 360 90-DEG L-CURVED AMOLED AIO BLOCK ----------
def build_tryx_panorama_aio(loc, col, mats, parent):
    ap = bpy.data.objects.new("PC_AIO_Root", None)
    ap.location = Vector(loc)
    ap.parent = parent
    link_obj(ap, col)

    w_left, w_front, r_bend, H = 0.096, 0.052, 0.016, 0.068
    make_box("PC_AIO_PumpCore", (w_front + r_bend - 0.004, w_left + r_bend - 0.004, H - 0.002),
             ((w_front + r_bend) * 0.5 + 0.002, (w_left + r_bend) * 0.5 + 0.002, 0),
             col, mats["dark_alu"], bevel=0.004, parent=ap)

    pts = []
    for i in range(10):
        t = i / 10.0
        pts.append((0.0, r_bend + w_left * (1.0 - t)))
    for i in range(15):
        a = math.pi + (math.pi * 0.5) * (i / 14.0)
        pts.append((r_bend + r_bend * math.cos(a), r_bend + r_bend * math.sin(a)))
    for i in range(1, 9):
        t = i / 8.0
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

    top_pts_3d = [(x - 0.0005, y - 0.0005, H * 0.5 + 0.0012) for (x, y) in pts[::2]]
    make_curve_tube("PC_AIO_TopTrimLED", top_pts_3d, 0.0012, col, mats["led_thin"], parent=ap, bevel_res=3)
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

# ---------- BUILD LIAN LI STRIMER PLUS V2 MULTI-RIB WAVE RIBBON ----------
def build_strimer_ribbon(name, centerline_pts, n_ribs, rib_pitch, rib_radius, normal_axis, col, mats, parent):
    comb_indices = [0.28, 0.72]
    for r_i in range(n_ribs):
        off_s = (r_i - (n_ribs - 1) * 0.5) * rib_pitch
        off_vec = Vector(normal_axis) * off_s
        p0, p1, p2, p3 = [Vector(p) + off_vec for p in centerline_pts]
        segs = 28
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
            rings.append((t, ring))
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

    make_box("PC_LED_TopL", (0.0022, D - 0.008, 0.0022), (-W*0.5 + 0.0005, 0, z0 + H - 0.014), col, mats["led_thin"], bevel=0.0004, parent=root)
    make_box("PC_LED_TopF", (W - 0.008, 0.0022, 0.0022), (0, -D*0.5 + 0.0005, z0 + H - 0.014), col, mats["led_thin"], bevel=0.0004, parent=root)
    make_box("PC_LED_BotL", (0.0022, D - 0.008, 0.0022), (-W*0.5 + 0.0005, 0, z0 + 0.014), col, mats["led_thin"], bevel=0.0004, parent=root)
    make_box("PC_LED_BotF", (W - 0.008, 0.0022, 0.0022), (0, -D*0.5 + 0.0005, z0 + 0.014), col, mats["led_thin"], bevel=0.0004, parent=root)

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
    make_box("PC_MB_VRMSlash", (0.002, 0.003, 0.052), (mb_x - 0.029, mb_y + 0.086, mb_z + 0.078), col, mats["led_thin"], rot=(math.radians(14), 0, 0), bevel=0.0003, parent=root)
    for ci in range(7):
        make_cyl(f"PC_MB_Cap_{ci}", 0.0032, 0.009, (mb_x - 0.007, mb_y + 0.064, mb_z + 0.010 + ci*0.011), col, mats["chrome_dark"], rot=(0, math.radians(90), 0), verts=14, bevel=0.0005, parent=root)

    for r_idx in range(2):
        ry = mb_y - 0.054 - r_idx * 0.017
        make_box(f"PC_RAM_Body_{r_idx}", (0.038, 0.0075, 0.134), (mb_x - 0.022, ry, mb_z + 0.036), col, mats["dark_alu"], bevel=0.0015, parent=root)
        make_box(f"PC_RAM_Prism_{r_idx}", (0.011, 0.0072, 0.130), (mb_x - 0.045, ry, mb_z + 0.036), col, mats["ram_grad"], bevel=0.0018, parent=root)

    aio_origin = (mb_x - 0.072, mb_y - 0.028, mb_z + 0.038)
    build_tryx_panorama_aio(aio_origin, col, mats, root)
    make_curve_tube("PC_AIO_Tube_1",
        [(mb_x - 0.030, mb_y + 0.062, mb_z + 0.072), (mb_x - 0.052, mb_y + 0.095, mb_z + 0.132),
         (mb_x - 0.028, mb_y + 0.060, z0 + H - 0.072), (mb_x - 0.010, -0.100, z0 + H - 0.055)],
        0.0072, col, mats["braided_black"], parent=root)
    make_curve_tube("PC_AIO_Tube_2",
        [(mb_x - 0.030, mb_y + 0.048, mb_z + 0.074), (mb_x - 0.046, mb_y + 0.076, mb_z + 0.138),
         (mb_x - 0.022, mb_y + 0.042, z0 + H - 0.076), (mb_x - 0.010, -0.120, z0 + H - 0.055)],
        0.0072, col, mats["braided_black"], parent=root)
    build_strimer_ribbon("PC_AIO_Collar",
        [(mb_x - 0.036, mb_y + 0.074, mb_z + 0.098), (mb_x - 0.050, mb_y + 0.090, mb_z + 0.126),
         (mb_x - 0.036, mb_y + 0.075, mb_z + 0.150), (mb_x - 0.024, mb_y + 0.052, mb_z + 0.162)],
        4, 0.0038, 0.0017, (0, 1, 0), col, mats, root)

    build_flagship_gpu((-0.052, 0.032, z0 + 0.148), 11.5, col, mats, root)

    build_strimer_ribbon("PC_Strimer_ATX24",
        [(mb_x - 0.006, mb_y - 0.095, mb_z + 0.062), (mb_x - 0.088, mb_y - 0.104, mb_z + 0.064),
         (mb_x - 0.082, mb_y - 0.162, mb_z + 0.050), (tray_x + 0.004, mb_y - 0.172, mb_z + 0.044)],
        12, 0.0044, 0.0019, (0, 0, 1), col, mats, root)
    build_strimer_ribbon("PC_Strimer_GPU",
        [(-0.046, 0.025, z0 + 0.222), (-0.078, -0.045, z0 + 0.264),
         (-0.064, -0.118, z0 + 0.246), (tray_x + 0.004, -0.136, z0 + 0.192)],
        10, 0.0042, 0.0018, (1, 0, 0), col, mats, root)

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
    return root

# ---------- OPEN-SOURCE STUDIO PERIPHERALS (100% CUSTOMIZABLE!) ----------
def build_open_source_peripherals(mats):
    col = "Col_Peripherals"
    z_desk = 0.750
    z_mat = 0.754
    c_red = ACCENTS["crimson"]["rgb"]
    c_kacc = ACCENTS["crimson"]["key_acc"]

    # 1. REAL 137K-POLY CNC ALUMINUM 75% MECHANICAL KEYBOARD (BlenderKit, customized stealth dark + backlit legends!)
    kb_root, kb_objs = import_blend_asset(
        os.path.join(BK_DIR, "keyboard_75.blend"), "KB75", col,
        loc=(-0.20, -0.140, z_mat), rot_deg=(0, 0, 0), scale=1.0, ground_z=z_mat, center_xy=True
    )
    if kb_objs:
        # Customize every material slot cleanly for stealth dark anodized + glowing backlit legends + theme Esc/Enter!
        mat_accent_keys = make_pbr_mat("KB75_AccentKeycap", c_kacc, metallic=0.08, rough_lo=0.28, rough_hi=0.40, noise_scale=280.0, bump_str=0.04, coat=0.12)
        DYNAMIC_HOOKS["kb_accent_keys"].append(mat_accent_keys)

        seen_m = set()
        for o in kb_objs:
            if o.type != "MESH":
                continue
            # Assign dynamic accent color to Esc & Enter keycaps!
            if any(k in o.name for k in ("Keycap_Esc", "Keycap_Enter")):
                o.data.materials.clear()
                o.data.materials.append(mat_accent_keys)
                continue
            for m in o.data.materials:
                if not m or m.name in seen_m or not m.node_tree:
                    continue
                seen_m.add(m.name)
                bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
                if not bsdf:
                    continue
                nm = m.name
                if "Anodized Aluminum" in nm:
                    bsdf.inputs["Base Color"].default_value = (0.018, 0.020, 0.025, 1.0)
                    bsdf.inputs["Metallic"].default_value = 0.88
                    bsdf.inputs["Roughness"].default_value = 0.24
                elif "PBT Keycap Off White" in nm:
                    # Stealth dark matte PBT alphas (rich graphite, NOT distracting white plastic!)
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
                    # Subtle backlit illuminated keycap legends!
                    bsdf.inputs["Base Color"].default_value = (0.85, 0.86, 0.90, 1.0)
                    bsdf.inputs["Emission Color"].default_value = (min(1.0, c_red[0]*0.35 + 0.65), min(1.0, c_red[1]*0.35 + 0.65), min(1.0, c_red[2]*0.35 + 0.65), 1.0)
                    bsdf.inputs["Emission Strength"].default_value = 1.45
                    DYNAMIC_HOOKS["kb_legend_glow"].append(m)
                elif "Switch Housing Clear" in nm or "Plate Aluminum" in nm:
                    # Subtle warm-crimson/blue RGB switch plate underglow peeking cleanly between keycaps!
                    bsdf.inputs["Base Color"].default_value = (0.06, 0.06, 0.08, 1.0)
                    bsdf.inputs["Emission Color"].default_value = (*c_red, 1.0)
                    bsdf.inputs["Emission Strength"].default_value = 2.2 if "Switch" in nm else 0.6
                    DYNAMIC_HOOKS["kb_switch_glow"].append(m)

    # Padded dark leather wrist rest + custom coiled GX16 aviator cable & circular desk puck!
    make_box("KB_WristRest", (0.324, 0.072, 0.016), (-0.20, -0.252, z_mat + 0.008), col, mats["leather_dark"], bevel=0.0055, uv_box=True)
    coil_pts = []
    for i in range(52):
        t = i / 51.0
        ang = t * 2.0 * math.pi * 9.0
        coil_pts.append((-0.34 + t * 0.125, -0.022 + math.cos(ang) * 0.008, z_mat + 0.0095 + math.sin(ang) * 0.008))
    make_curve_tube("KB_CoiledCable", coil_pts, 0.0023, col, mats["braided_silver"])
    make_cyl("KB_GX16_Connector", 0.0066, 0.036, (-0.202, -0.022, z_mat + 0.008), col, mats["chrome_dark"], rot=(0, math.radians(90), 0), verts=24, bevel=0.0012)
    make_cyl("KB_CablePuck", 0.018, 0.009, (-0.168, -0.022, z_mat + 0.0045), col, mats["dark_alu"], verts=32, bevel=0.0018)
    make_ring_mesh("KB_CablePuckLED", 0.0125, 0.0102, 0.0018, (-0.168, -0.022, z_mat + 0.0092), col, mats["led_thin"], segs=28)

    # 2. REAL LOGITECH G102 LIGHTSYNC GAMING MOUSE (BlenderKit, rainbow link cleared & RGB ring wired cleanly to theme!)
    ms_root, ms_objs = import_blend_asset(
        os.path.join(BK_DIR, "mouse_g102.blend"), "MouseG102", col,
        loc=(0.155, -0.140, z_mat), rot_deg=(0, 0, 82), scale=1.05, ground_z=z_mat, center_xy=True
    )
    if ms_objs:
        for o in ms_objs:
            if o.type != "MESH": continue
            for m in o.data.materials:
                if not m or not m.node_tree: continue
                if m.name.startswith("Color"):
                    nt = m.node_tree
                    nt.nodes.clear()
                    out = nt.nodes.new("ShaderNodeOutputMaterial")
                    em = nt.nodes.new("ShaderNodeEmission")
                    em.inputs["Color"].default_value = (*c_red, 1.0)
                    em.inputs["Strength"].default_value = 3.8
                    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
                    DYNAMIC_HOOKS["mouse_rgb"].append(m)

    # 3. REAL STUDIO HEADPHONES ON BRUSHED ALUMINUM STAND (REPLACES THE FAKE CORNER HEADPHONES!)
    # Placed right beside Focusrite AudioDAC & left Q3020i speaker — prominently framed in CAM_03, CAM_07A & CAM_08!
    hs_root, hs_objs = import_blend_asset(
        os.path.join(BK_DIR, "headset_stand.blend"), "StudioHeadset", col,
        loc=(-0.80, -0.10, z_desk), rot_deg=(0, 0, -34), scale=0.86, ground_z=z_desk, center_xy=True
    )
    if hs_objs:
        # Refine specular sheen slightly for dark-room studio lighting
        tint_asset_principled_mats(hs_objs, val_mult=0.88, sat_mult=0.95, coat=0.14)

    # 4. REAL AUDIOPHILE Q ACOUSTICS 3020i STUDIO SPEAKERS x2 (REPLACES PRIMITIVE BOX SPEAKERS!)
    # Remove magnetic FrontCover so real sculpted woofer cones, chrome rings & soft-dome tweeters show cleanly!
    for side, sx, sy, rz in (("L", -0.71, 0.25, -18), ("R", 0.285, 0.26, 16)):
        # Sleek angled matte-black acoustic isolation wedge pad under each speaker
        pad = make_box(f"Speaker_{side}_IsoPad", (0.145, 0.220, 0.014), (sx, sy, z_desk + 0.007), col, mats["felt_black"], rot=(0, 0, math.radians(rz)), bevel=0.002)
        sp_root, sp_objs = import_blend_asset(
            os.path.join(BK_DIR, "speaker_q3020i.blend"), f"Q3020i_{side}", col,
            loc=(sx, sy, z_desk + 0.014), rot_deg=(6.0, 0, rz), scale=0.78,
            ground_z=z_desk + 0.014, drop_names=("FrontCover",), center_xy=True
        )
        if sp_objs:
            # Harmonize the walnut cabinet finish slightly darker to match our smoked walnut desk!
            tint_asset_principled_mats(
                sp_objs, val_mult=0.42, sat_mult=0.85, coat=0.18,
                mat_filter=lambda n: "Walnut" in n or "wood" in n.lower()
            )

    # 5. REAL FOCUSRITE-STYLE STUDIO USB AUDIO INTERFACE (BlenderKit, sits neatly left-center under monitor!)
    dac_root, dac_objs = import_blend_asset(
        os.path.join(BK_DIR, "audio_interface.blend"), "AudioDAC", col,
        loc=(-0.56, -0.02, z_desk), rot_deg=(0, 0, 14), scale=1.05, ground_z=z_desk, center_xy=True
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
                    # Deep dark satin gunmetal/burgundy anodized studio aluminum chassis
                    bsdf.inputs["Metallic"].default_value = 0.85
                    bsdf.inputs["Roughness"].default_value = 0.28

    # 6. REAL HERMAN MILLER EMBODY GAMING CHAIR (34.8K polys, BlenderKit — replaces blocky CG chair!)
    ch_root, ch_objs = import_blend_asset(
        os.path.join(BK_DIR, "hm_embody_chair.blend"), "HMEmbodyChair", "Col_Chair",
        loc=(0.78, -1.42, 0.0), rot_deg=(0, 0, -36), scale=1.0, ground_z=0.0, center_xy=True
    )
    if ch_objs:
        tint_asset_principled_mats(ch_objs, val_mult=0.72, sat_mult=0.80)

# ---------- ARCHITECTURAL DARK CREATOR STUDIO ROOM & WALNUT DESK ----------
def build_architectural_room_and_desk(mats):
    col_r = "Col_Room"
    col_d = "Col_Desk"
    c_sconce = ACCENTS["crimson"]["sconce"]

    # 1. Luxury Oiled Dark Herringbone Wood Floor (Poly Haven CC0 2K PBR)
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

    # Dark Architectural Woven Boucle Studio Rug resting cleanly under desk & chair (breaks up floor glare!)
    make_box("Floor_StudioRug", (2.55, 1.95, 0.008), (-0.05, -0.68, 0.004), col_r, mats["studio_rug"], bevel=0.0035, segments=2, uv_box=True, uv_scale=1.6)

    # 2. Real Architectural Plaster & Board-Formed Concrete Walls + Ceiling Cove + Baseboards
    # Back Wall: Dark Charcoal Hand-Troweled Venetian Plaster (Poly Haven CC0 plaster_grey_04 2K PBR!)
    make_box("Wall_Back", (4.6, 0.08, 2.85), (-0.5, 0.66, 1.425), col_r, mats["wall_plaster"], bevel=0, uv_box=True, uv_scale=0.55)
    # Right Feature Wall: Dark Architectural Board-Formed Concrete Panels (Poly Haven CC0 concrete_panels 2K PBR!)
    make_box("Wall_Right", (0.08, 3.8, 2.85), (1.36, -1.1, 1.425), col_r, mats["wall_concrete"], bevel=0, uv_box=True, uv_scale=0.52)
    make_box("Wall_Left", (0.08, 3.8, 2.85), (-2.34, -1.1, 1.425), col_r, mats["wall_plaster"], bevel=0, uv_box=True, uv_scale=0.55)
    make_box("Ceiling", (4.6, 3.8, 0.08), (-0.5, -1.1, 2.74), col_r, mats["wall_plaster"], bevel=0, uv_box=True, uv_scale=0.5)
    # Recessed dark anodized shadow-gap baseboards + ceiling cove trim
    make_box("Baseboard_Back", (3.8, 0.018, 0.092), (-0.45, 0.611, 0.046), col_r, mats["dark_alu"], bevel=0.0025)
    make_box("Baseboard_Right", (0.018, 3.6, 0.092), (1.311, -1.10, 0.046), col_r, mats["dark_alu"], bevel=0.0025)
    make_box("Ceiling_CoveTrim_Back", (3.8, 0.085, 0.055), (-0.45, 0.58, 2.67), col_r, mats["dark_alu"], bevel=0.003)

    # 3. ASYMMETRIC ARCHITECTURAL ACOUSTIC WALNUT SLAT FEATURE PANEL (BlenderKit real beveled Akupanel x3!)
    # Covers ONLY the monitor/left zone (X = -1.52m .. +0.26m) so the right plaster wall breathes cleanly!
    for p_idx, px in enumerate((-1.22, -0.60, 0.02)):
        ap_root, ap_objs = import_blend_asset(
            os.path.join(BK_DIR, "acoustic_panel.blend"), f"Akupanel_{p_idx}", col_r,
            loc=(px, 0.608, 0.092), rot_deg=(90, 0, 0), scale=(1.0, 1.08, 1.0),
            ground_z=0.092, center_xy=False
        )
        if ap_objs:
            # Rich dark oiled smoked-walnut slats over matte acoustic charcoal felt!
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

    # Sleek matte-black anodized aluminum edge trim terminating the acoustic wood panel + HIDDEN RECESSED COVE LED!
    # Terminates cleanly at desk level Z=0.76m (no stray vertical light line shining below the desk!)
    make_box("Akupanel_EdgeTrim", (0.014, 0.026, 2.58), (0.340, 0.604, 1.38), col_r, mats["dark_alu"], bevel=0.002)
    make_box("Akupanel_RecessedCoveLED", (0.005, 0.008, 1.86), (0.349, 0.612, 1.69), col_r, mats["led_cove_indirect"], bevel=0.0005)

    # 4. REAL ARCHITECTURAL LINEAR WALL SCONCES (BlenderKit "Asset Brynie Iron Metal LED" — REPLACES FAKE CORNER BOX!)
    # Primary back-wall architectural sconce softly grazing the dark charcoal Venetian plaster between slats & PC tower
    for s_tag, sloc, srot in (
        ("BackWall", (0.48, 0.620, 1.48), (90, 0, 0)),
        ("RightWall", (1.320, -0.58, 1.50), (90, 0, -90)),
    ):
        sc_root, sc_objs = import_blend_asset(
            os.path.join(BK_DIR, "wall_sconce_led.blend"), f"WallSconce_{s_tag}", col_r,
            loc=sloc, rot_deg=srot, scale=1.18, ground_z=None, center_xy=False
        )
        if sc_objs:
            for o in sc_objs:
                if o.type != "MESH": continue
                for m in o.data.materials:
                    if not m or not m.node_tree: continue
                    if "Emmision" in m.name or "Emission" in m.name:
                        em = next((n for n in m.node_tree.nodes if n.type == "EMISSION"), None)
                        if em:
                            em.inputs["Color"].default_value = (*c_sconce, 1.0)
                            em.inputs["Strength"].default_value = 9.5  # refined indirect architectural glow!
                            DYNAMIC_HOOKS["sconce_em"].append(m)
                    else:
                        bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
                        if bsdf:
                            bsdf.inputs["Base Color"].default_value = (0.018, 0.019, 0.023, 1.0)
                            bsdf.inputs["Metallic"].default_value = 0.88
                            bsdf.inputs["Roughness"].default_value = 0.28

    # 5. REAL MINIMALIST FRAMED ARCHITECTURAL PRINTS (Poly Haven CC0 hanging_picture_frame_01 + bespoke prints!)
    for f_tag, art_file, floc, frot, fscale in (
        ("BackPlaster", "wall_art_arch_01.png", (0.90, 0.618, 1.62), (0, 0, 0), 0.56),
        ("RightConcrete", "wall_art_arch_02.png", (1.318, -0.34, 1.84), (0, 0, -90), 0.52),
    ):
        fr_root, fr_objs = import_blend_asset(
            os.path.join(PH_MOD_DIR, "hanging_picture_frame_01", "hanging_picture_frame_01_2k.blend"),
            f"GalleryArt_{f_tag}", col_r, loc=floc, rot_deg=frot, scale=fscale, ground_z=None, center_xy=False
        )
        if fr_objs:
            for o in fr_objs:
                if o.type != "MESH": continue
                for slot_idx, m in enumerate(o.data.materials):
                    if not m: continue
                    # Make unique copy so frame 1 and frame 2 show different bespoke art prints!
                    m_copy = m.copy()
                    o.data.materials[slot_idx] = m_copy
                    nt = m_copy.node_tree
                    if not nt: continue
                    if "artwork" in m.name:
                        nt.nodes.clear()
                        out = nt.nodes.new("ShaderNodeOutputMaterial")
                        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
                        bsdf.inputs["Roughness"].default_value = 0.72
                        tex = nt.nodes.new("ShaderNodeTexImage")
                        im = bpy.data.images.load(os.path.join(TEX_DIR, art_file), check_existing=True)
                        im.colorspace_settings.name = "sRGB"
                        tex.image = im
                        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
                        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
                    elif "glass" in m.name:
                        # Clean low-reflection museum anti-glare glass
                        o.data.materials[slot_idx] = mats["frame_glass"]
                    else:
                        o.data.materials[slot_idx] = mats["dark_alu"]

    # 6. STAGGERED FLOATING SMOKED-WALNUT ARCHITECTURAL SHELVES + REAL CC0/RF STUDIO PROPS!
    # Lower floating walnut shelf on right concrete wall (clearly visible in CAM_03, CAM_05, CAM_07A, CAM_08!)
    shelf1_z = 1.38
    make_box("Wall_Shelf_Lower", (0.23, 0.96, 0.036), (1.205, 0.02, shelf1_z), col_r, mats["walnut_desk"], bevel=0.004, uv_box=True)
    make_box("Wall_Shelf_Lower_LED", (0.008, 0.90, 0.004), (1.295, 0.02, shelf1_z - 0.019), col_r, mats["led_cove_indirect"], bevel=0.0005)
    shelf1_top = shelf1_z + 0.018

    # Upper shorter staggered shelf on right concrete wall (adds real interior rhythm!)
    shelf2_z = 1.72
    make_box("Wall_Shelf_Upper", (0.21, 0.56, 0.034), (1.215, 0.24, shelf2_z), col_r, mats["walnut_desk"], bevel=0.004, uv_box=True)
    make_box("Wall_Shelf_Upper_LED", (0.008, 0.50, 0.004), (1.295, 0.24, shelf2_z - 0.018), col_r, mats["led_cove_indirect"], bevel=0.0005)
    shelf2_top = shelf2_z + 0.017

    # Prop A (Lower Shelf): Poly Haven CC0 21K-vert Cinema/Vintage Camera
    cam_objs = [o for o in bpy.data.objects if o.name.startswith("Camera_01")]
    if cam_objs:
        cp = bpy.data.objects.new("Prop_VintageCamera", None)
        cp.location = Vector((1.19, 0.16, shelf1_top))
        cp.rotation_euler = Euler((0, 0, math.radians(-122)), "XYZ")
        cp.scale = Vector((0.92, 0.92, 0.92))
        link_obj(cp, col_r)
        for co in cam_objs:
            co.parent = cp
            link_obj(co, col_r)

    # Prop B (Lower Shelf): BlenderKit 33K-poly Small Monstera Plant (lush real architectural greenery!)
    mp_root, mp_objs = import_blend_asset(
        os.path.join(BK_DIR, "plant_monstera.blend"), "ShelfMonstera", col_r,
        loc=(1.18, 0.36, shelf1_top), rot_deg=(0, 0, -45), scale=0.50, ground_z=shelf1_top, center_xy=True
    )
    if mp_objs:
        tint_asset_principled_mats(mp_objs, val_mult=0.55, sat_mult=0.78, mat_filter=lambda n: "ceramic" in n.lower() or "pot" in n.lower())

    # Prop C (Lower Shelf): Poly Haven CC0 Hardcover Design Books (curated neat row of 6 books!)
    books_keep = [
        "book_hardcover_01_cover02", "book_hardcover_01_cover06", "book_hardcover_01_cover07",
        "book_hardcover_01_cover08", "book_hardcover_01_cover13", "book_hardcover_01_cover15",
    ]
    bk_root, bk_objs = import_blend_asset(
        os.path.join(PH_MOD_DIR, "decorative_book_set_01", "decorative_book_set_01_2k.blend"),
        "ShelfBooks", col_r,
        loc=(1.20, -0.24, shelf1_top), rot_deg=(0, 0, 90), scale=0.78,
        ground_z=shelf1_top, keep_only_names=books_keep, center_xy=True
    )
    if bk_objs:
        tint_asset_principled_mats(bk_objs, val_mult=0.45, sat_mult=0.65)

    # Prop D (Upper Shelf): Poly Haven CC0 Sculptural Matte Ceramic Vase + Potted Succulent
    vs_root, vs_objs = import_blend_asset(
        os.path.join(PH_MOD_DIR, "ceramic_vase_01", "ceramic_vase_01_2k.blend"),
        "ShelfVase", col_r,
        loc=(1.21, 0.34, shelf2_top), rot_deg=(0, 0, 20), scale=0.56, ground_z=shelf2_top, center_xy=True
    )
    if vs_objs:
        tint_asset_principled_mats(vs_objs, val_mult=0.22, sat_mult=0.40, coat=0.25)

    plant_objs = [o for o in bpy.data.objects if o.name.startswith("potted_plant_04_") and "ground" not in o.name]
    if plant_objs:
        pp = bpy.data.objects.new("Prop_PottedPlant", None)
        pp.location = Vector((1.20, 0.12, shelf2_top))
        pp.scale = Vector((0.68, 0.68, 0.68))
        link_obj(pp, col_r)
        for po in plant_objs:
            po.parent = pp
            link_obj(po, col_r)

    # Prop E (Floor Botanical Accent): Tall Architectural Fiddle Leaf Fig on Mid-Century Walnut Stand (Far-Left Corner!)
    tp_root, tp_objs = import_blend_asset(
        os.path.join(BK_DIR, "plant_tall.blend"), "CornerPlantTall", col_r,
        loc=(-1.52, 0.20, 0.0), rot_deg=(0, 0, 35), scale=0.66, ground_z=0.0, center_xy=True
    )
    if tp_objs:
        tint_asset_principled_mats(tp_objs, val_mult=0.45, sat_mult=0.82, mat_filter=lambda n: "stone" in n.lower() or "wood" in n.lower())

    # 7. MONOLITHIC SMOKED-WALNUT STUDIO DESK (top dead-flush at Z=0.750)
    make_box("Desk_Top", (2.22, 0.88, 0.040), (0.00, 0.08, 0.730), col_d, mats["walnut_desk"], bevel=0.0045, segments=3, uv_box=True, uv_scale=0.65)
    for lx in (-0.98, 1.00):
        make_box(f"Desk_LegFront_{lx:.1f}", (0.055, 0.055, 0.710), (lx, -0.26, 0.355), col_d, mats["dark_alu"], bevel=0.004)
        make_box(f"Desk_LegRear_{lx:.1f}", (0.055, 0.055, 0.710), (lx, 0.42, 0.355), col_d, mats["dark_alu"], bevel=0.004)
        make_box(f"Desk_FootBar_{lx:.1f}", (0.055, 0.74, 0.024), (lx, 0.08, 0.012), col_d, mats["dark_alu"], bevel=0.004)
        make_box(f"Desk_TopBar_{lx:.1f}", (0.055, 0.74, 0.036), (lx, 0.08, 0.692), col_d, mats["dark_alu"], bevel=0.004)
    make_box("Desk_Crossbeam", (1.94, 0.045, 0.045), (0.01, 0.34, 0.678), col_d, mats["dark_alu"], bevel=0.003)
    # Recessed under-desk steel cable management tray (authentic studio realism!)
    make_box("Desk_CableTray", (1.20, 0.12, 0.075), (-0.05, 0.40, 0.650), col_d, mats["dark_pbt"], bevel=0.003)
    # Matte black wall outlet + tucked braided power spine down right-rear desk leg
    make_box("Wall_PowerOutlet", (0.115, 0.010, 0.072), (0.68, 0.614, 0.32), col_r, mats["dark_pbt"], bevel=0.0018)
    make_curve_tube("Desk_PowerCord", [(0.52, 0.42, 0.64), (0.78, 0.44, 0.50), (0.74, 0.54, 0.34), (0.68, 0.61, 0.32)], 0.005, col_d, mats["braided_black"])

    # Hidden Rear Desk Architectural Diffuser Strip (smooth traveling wave grazing the acoustic wall!)
    make_box("Desk_RearLED_Chan", (2.16, 0.016, 0.016), (0.00, 0.528, 0.730), col_d, mats["dark_alu"], bevel=0.002)
    make_box("Desk_RearLED_Glow", (2.14, 0.008, 0.010), (0.00, 0.538, 0.730), col_d, mats["led_deskstrip_wave"], bevel=0.001)

    # Deep Obsidian Felt/Microfiber XL Stitched Desk Mat (top dead-flush Z=0.754, low-specular non-glare!)
    make_box("Desk_Mat", (0.96, 0.44, 0.004), (-0.12, -0.10, 0.752), col_d, mats["desk_mat"], bevel=0.0015)

    # Ultra-subtle volumetric dark-room air scatter (keeps shadows crisp & clean!)
    vol = make_box("Room_AtmoVolume", (4.4, 3.6, 2.6), (-0.5, -1.0, 1.32), col_r, mats["atmo_volume"], bevel=0)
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

    # 1. Silky Indirect Desk-Rear Wall Graze (washes walnut acoustic slats + plaster cleanly!)
    add_area("Light_DeskWallWash", (-0.02, 0.50, 0.79), (156, 0, 0), 22.0, c_red, 2.00, 0.055, spread_deg=110)
    # 2. Subtle Under-Desk Floor Ambient Spill (soft, realistic bounce onto rug + herringbone edge — no giant red blob!)
    add_area("Light_FloorBounce", (0.04, 0.34, 0.67), (0, 0, 0), 7.5, c_red, 1.65, 0.24, spread_deg=115)
    # 3. Architectural Back-Wall Sconce Indirect Wash (grazes the Venetian charcoal plaster behind Brynie sconce!)
    add_area("Light_SconceBack", (0.48, 0.575, 1.48), (-90, 0, 0), 12.0, c_sc, 0.08, 0.62, spread_deg=135)
    # 4. Architectural Vertical Cove Graze along the edge of the Walnut Acoustic Panel!
    add_area("Light_AkupanelCove", (0.37, 0.585, 1.45), (-90, 0, -28), 9.0, c_red, 0.06, 1.65, spread_deg=115)
    # 5. Subtle Right-Wall Concrete & Floating Shelf Indirect Cove Wash (brings right wall texture & camera/monstera alive!)
    add_area("Light_ShelfGlow_Lower", (1.22, 0.02, 1.35), (0, 0, 0), 6.5, c_sc, 0.14, 0.88, spread_deg=120)
    add_area("Light_ShelfGlow_Upper", (1.22, 0.24, 1.69), (0, 0, 0), 4.5, c_sc, 0.12, 0.50, spread_deg=120)
    # 6. Soft BenQ Asymmetric Keycap Highlight (calibrated low so ZERO washed-out grey blob on desk mat!)
    add_area("Light_MonitorTask", (-0.20, -0.02, 1.22), (-26, 0, 0), 2.4, (1.0, 0.90, 0.80), 0.38, 0.030, spread_deg=44)
    # 7. Subtle Natural Cool Skylight/Window Rim from Upper-Left (gives black anodized metal, headphones, speakers & plants real 3D form!)
    add_area("Light_StudioRim", (-1.15, -1.45, 2.30), (42, 0, -36), 8.5, (0.68, 0.78, 1.0), 1.9, 1.3, spread_deg=130)
    return lights

# ---------- CAMERAS (EXACT PHOTO BENCHMARK + ALL 9 BEAT-SYNCED REEL ANGLES!) ----------
CAMERA_SPECS = [
    ("CAM_00_PhotoMatchPC",  ( 0.05, -0.34, 1.040), ( 0.63, 0.14, 0.975), 35.0, 2.8,  0.0, "blue",    "mon_compare_blue.png"),
    ("CAM_01_FrontHook",     (-0.20, -1.16, 1.035), (-0.20, 0.24, 1.020), 34.0, 5.6,  0.0, "crimson", "mon_hero_active.png"),
    ("CAM_02_PreDropBreath", (-0.18, -1.36, 1.030), (-0.14, 0.24, 1.005), 28.0, 4.5,  0.0, "crimson", "mon_hero_final.png"),
    ("CAM_03_Hero34Sweep",   (-0.62, -1.58, 1.120), ( 0.06, 0.20, 0.990), 22.0, 4.0,  0.0, "crimson", "mon_work.png"),
    ("CAM_04_LowKeyboard",   (-0.62, -0.58, 0.870), ( 0.00, 0.22, 1.010), 21.0, 2.4, -2.2, "crimson", "mon_work.png"),
    ("CAM_05_RightPastPC",   ( 0.48, -1.04, 1.060), ( 0.10, 0.18, 0.995), 21.0, 4.0,  0.0, "crimson", "mon_proof.png"),
    ("CAM_06_TowerMacro",    ( 0.06, -0.26, 1.010), ( 0.63, 0.14, 0.980), 34.0, 2.4,  1.0, "crimson", "mon_proof.png"),
    ("CAM_07A_BlueFlipWide", (-0.82, -1.62, 1.300), ( 0.04, 0.18, 0.960), 21.0, 4.5,  0.0, "blue",    "mon_compare_blue.png"),
    ("CAM_07B_CrimsonSlam",  (-0.58, -0.98, 1.035), (-0.14, 0.24, 1.025), 26.0, 3.2,  2.8, "crimson", "mon_compare_crimson.png"),
    ("CAM_08_WideFinale",    (-0.04, -1.74, 1.080), (-0.02, 0.20, 0.990), 22.0, 5.6,  0.0, "crimson", "mon_hero_final.png"),
]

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

def set_theme_and_screen(mats, lights, accent_mode, mon_tex_name, wave_phase=0.28):
    cfg = ACCENTS[accent_mode]
    rgb, hot, soft, lcol, scol, kacc = cfg["rgb"], cfg["hot"], cfg["soft"], cfg["light"], cfg["sconce"], cfg["key_acc"]

    for m_key, col_val in (
        ("led_accent", rgb), ("led_thin", rgb), ("led_soft", soft),
        ("led_cove_indirect", scol), ("led_gpu_core", rgb),
        ("led_inf_core", hot), ("led_inf_dim", rgb),
    ):
        bsdf = mats[m_key].node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Emission Color"].default_value = (*col_val, 1.0)
            bsdf.inputs["Base Color"].default_value = (*col_val, 1.0)

    for m_key in ("strimer_wave", "gpu_blade_radial", "ram_grad", "led_deskstrip_wave"):
        nt = mats[m_key].node_tree
        n_acc = nt.nodes.get("AccentRGB")
        n_hot = nt.nodes.get("HotRGB")
        n_ph = nt.nodes.get("WavePhase")
        if n_acc: n_acc.outputs[0].default_value = (*rgb, 1.0)
        if n_hot: n_hot.outputs[0].default_value = (*hot, 1.0)
        if n_ph:  n_ph.outputs[0].default_value = wave_phase

    # Update all customizable open-source asset RGB / accent hooks!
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
    for lname in ("Light_SconceBack", "Light_ShelfGlow_Lower", "Light_ShelfGlow_Upper"):
        if lname in lights:
            lights[lname].data.color = scol

    for m_key, fname in (("oled", mon_tex_name), ("aio_lcd", cfg["aio"]), ("minibar", cfg["minibar"])):
        tex_node = mats[m_key].node_tree.nodes.get("ScreenTex")
        if tex_node:
            fp = os.path.join(TEX_DIR, fname)
            img = bpy.data.images.load(fp, check_existing=True)
            img.colorspace_settings.name = "sRGB"
            tex_node.image = img

# ---------- SONY FX3 OPTICAL COMPOSITOR (CALIBRATED SO OLED SCREEN NEVER BLOOMS!) ----------
def setup_fx3_compositor(scene):
    try:
        ng = bpy.data.node_groups.new("V2_FX3_Optics", "CompositorNodeTree")
        ng.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        rl = ng.nodes.new("CompositorNodeRLayers")

        # High Threshold (2.6) catches ONLY physical LED strips & hardware highlights — ZERO blur/glow on OLED monitor text!
        gl = ng.nodes.new("CompositorNodeGlare")
        for k, val in (("Type", "Fog Glow"), ("Quality", "High"), ("Threshold", 2.6), ("Strength", 0.11), ("Size", 0.52)):
            if k in gl.inputs:
                gl.inputs[k].default_value = val

        # Whisper-subtle real cinema lens distortion & dispersion (keeps tiny 8pt OLED UI text razor sharp!)
        ld = ng.nodes.new("CompositorNodeLensdist")
        ld.inputs["Distortion"].default_value = -0.002
        ld.inputs["Dispersion"].default_value = 0.0010
        ld.inputs["Fit"].default_value = True

        # Whisper-fine ISO 400 cinema sensor grain
        ns = ng.nodes.new("ShaderNodeTexNoise")
        ns.inputs["Scale"].default_value = 1500.0
        ns.inputs["Detail"].default_value = 2.0
        mix_g = ng.nodes.new("ShaderNodeMix")
        mix_g.data_type = "RGBA"
        mix_g.blend_type = "OVERLAY"
        mix_g.inputs["Factor"].default_value = 0.018

        out = ng.nodes.new("NodeGroupOutput")
        ng.links.new(rl.outputs["Image"], gl.inputs["Image"])
        ng.links.new(gl.outputs["Image"], ld.inputs["Image"])
        ng.links.new(ld.outputs["Image"], mix_g.inputs[6])
        ng.links.new(ns.outputs["Fac"], mix_g.inputs[7])
        ng.links.new(mix_g.outputs[2], out.inputs["Image"])
        scene.compositing_node_group = ng
        print("Compositor FX3 Optics configured (Threshold=2.6, OLED-safe halation + cinema optics).", flush=True)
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

    # CALIBRATED NATURAL COLOR MANAGEMENT (Fixes crushed/fried website contrast!)
    # Base Contrast keeps natural dark-room architectural tone WITHOUT crushing UI cards or blowing out Mohieth's skin!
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
    pv.inputs["Density"].default_value = 0.0012
    pv.inputs["Anisotropy"].default_value = 0.40
    ntv.links.new(pv.outputs["Volume"], ov.inputs["Volume"])

    c_red = ACCENTS["crimson"]["rgb"]
    c_hot = ACCENTS["crimson"]["hot"]
    c_soft = ACCENTS["crimson"]["soft"]
    c_sconce = ACCENTS["crimson"]["sconce"]

    mats = {
        # Architectural 2K CC0 Poly Haven PBR Surfaces
        "wood_floor": load_polyhaven_pbr_from_disk("herringbone_parquet", "FloorHerringbone_2K", dark_mult=0.22, sat_mult=0.82, rough_mult=0.58, uv_scale=(2.4, 2.4, 1.0), coat=0.32, coat_rough=0.18, normal_str=0.95),
        "walnut_desk": load_polyhaven_pbr_from_disk("smoked_walnut_veneer", "SmokedWalnut_2K", dark_mult=0.24, sat_mult=0.85, rough_mult=0.62, uv_scale=(1.4, 1.4, 1.0), coat=0.18, coat_rough=0.18, normal_str=0.85),
        "wall_plaster": load_polyhaven_pbr_from_disk("plaster_grey_04", "VenetianPlaster_2K", dark_mult=0.075, sat_mult=0.40, rough_mult=0.90, uv_scale=(1.8, 1.8, 1.0), coat=0.02, normal_str=0.75),
        "wall_concrete": load_polyhaven_pbr_from_disk("concrete_panels", "ArchConcrete_2K", dark_mult=0.10, sat_mult=0.35, rough_mult=0.88, uv_scale=(1.5, 1.5, 1.0), coat=0.03, normal_str=0.90),
        "studio_rug": load_polyhaven_pbr_from_disk("wool_boucle", "StudioRugBoucle_2K", dark_mult=0.065, sat_mult=0.30, rough_mult=1.0, uv_scale=(4.0, 4.0, 1.0), coat=0.0, normal_str=1.10),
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
        # CALIBRATED TRUE-COLOR DISPLAY SHADERS (Light Path Is Camera Ray split!)
        "oled": make_calibrated_screen_mat("Mat_OLED_Monitor", "mon_hero_active.png", cam_strength=1.22, gi_strength=2.3, gamma_comp=0.94, sat_comp=1.08, coat=0.12, rough=0.045),
        "minibar": make_calibrated_screen_mat("Mat_MiniBar_Screen", "minibar_crimson.png", cam_strength=1.08, gi_strength=1.6, gamma_comp=0.93, sat_comp=1.08, coat=0.16, rough=0.05),
        "aio_lcd": make_calibrated_screen_mat("Mat_AIO_LCD", "aio_panorama_crimson.png", cam_strength=1.45, gi_strength=2.4, gamma_comp=0.94, sat_comp=1.08, coat=0.75, rough=0.025),
        # Dynamic Hardware Shaders
        "gpu_blade_radial": make_gpu_radial_blade_mat("Mat_GPU_RadialBlades", c_red, c_hot),
        "strimer_wave": make_strimer_wave_mat("Mat_StrimerWave", c_red, c_hot, phase=0.26),
        "ram_grad": make_ram_gradient_mat("Mat_RAM_Gradient", c_red, c_hot),
        "led_deskstrip_wave": make_wave_strip_mat("LED_DeskStripWave", c_red, c_hot, base_str=2.8, peak_str=6.4, freq=0.6, phase=0.35),
        "led_accent": make_emissive_mat("LED_Accent", c_red, strength=4.8),
        "led_thin": make_emissive_mat("LED_ThinStrip", c_red, strength=4.6),
        "led_soft": make_emissive_mat("LED_Soft", c_soft, strength=3.2),
        "led_cove_indirect": make_emissive_mat("LED_CoveIndirect", c_sconce, strength=3.6),
        "led_task": make_emissive_mat("LED_TaskWarm", (1.0, 0.90, 0.78), strength=1.35),
        "led_gpu_core": make_emissive_mat("LED_GPU_HubCore", c_red, strength=4.2),
        "led_inf_core": make_emissive_mat("LED_Inf_Core", c_hot, strength=6.0),
        "led_inf_dim": make_emissive_mat("LED_Inf_Dim", c_red, strength=2.2),
        "atmo_volume": m_vol,
    }

    build_architectural_room_and_desk(mats)
    build_curved_monitor(-0.20, 0.24, 1.045, mats)
    build_pc_tower((0.64, 0.14, 0.750), 22.0, mats)
    build_open_source_peripherals(mats)
    lights = build_lights()
    cams = build_cameras()

    sc.camera = cams["CAM_03_Hero34Sweep"]
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    print(f"v3.0 Architectural Studio + Open-Source Assets saved to {OUT_BLEND} in {time.time()-t0:.1f}s", flush=True)

    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--photo-check" in argv or "--fast-pass" in argv or "--render-previews" in argv:
        sc.render.image_settings.file_format = "PNG"
        if "--photo-check" in argv:
            subset = {"CAM_01_FrontHook", "CAM_03_Hero34Sweep", "CAM_04_LowKeyboard", "CAM_05_RightPastPC", "CAM_07A_BlueFlipWide", "CAM_08_WideFinale"}
            specs = [s for s in CAMERA_SPECS if s[0] in subset]
            for name, _loc, _tgt, _lens, _fstop, _roll, accent, mon_tex in specs:
                set_theme_and_screen(mats, lights, accent, mon_tex, wave_phase=0.28)
                sc.camera = cams[name]
                sc.render.resolution_x, sc.render.resolution_y = 648, 1152
                sc.cycles.samples = 36
                out_png = os.path.join(PREV_DIR, f"{name}.png")
                sc.render.filepath = out_png
                tr = time.time()
                bpy.ops.render.render(write_still=True)
                print(f"RENDERED {name} ({sc.render.resolution_x}x{sc.render.resolution_y} @ {sc.cycles.samples}s) in {time.time()-tr:.1f}s", flush=True)
        else:
            fast = "--fast-pass" in argv
            hero_set = {"CAM_00_PhotoMatchPC", "CAM_01_FrontHook", "CAM_03_Hero34Sweep", "CAM_06_TowerMacro", "CAM_07A_BlueFlipWide", "CAM_08_WideFinale"}
            for name, _loc, _tgt, _lens, _fstop, _roll, accent, mon_tex in CAMERA_SPECS:
                set_theme_and_screen(mats, lights, accent, mon_tex, wave_phase=0.28)
                sc.camera = cams[name]
                if name == "CAM_00_PhotoMatchPC":
                    sc.render.resolution_x, sc.render.resolution_y = 1080, 1080
                    sc.cycles.samples = 64
                elif fast:
                    sc.render.resolution_x, sc.render.resolution_y = 540, 960
                    sc.cycles.samples = 32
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
