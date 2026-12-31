# video/V2/blender/build_pc_scene.py — v2.0 PHOTOREALISM OVERHAUL
# Indistinguishable dark-room photography build for Blender 5.2.3 LTS (Cycles OPTIX + AgX + FX3 Optics).
# Hardware modeled to exact real-world specs:
#   - Lian Li O11D EVO RGB (pillar-less 4mm tempered glass, 1.8mm L-strips, 3D hex rear mesh, front-bottom I/O)
#   - Tilted 12-deg Vertical Flagship Triple-Fan RTX GPU (real circular shroud bores, inner-hub radial glow, corner L-strips)
#   - TRYX Panorama 360 90-deg L-Curved AMOLED AIO (2160x1080 wrap-around glass + braided tubes + luminous collar)
#   - Lian Li UNI FAN SL-INF / TL (matte-black impellers, multi-depth parallax infinity-mirror center hubs, 45-deg edge rails)
#   - Lian Li Strimer Plus V2 24-pin & GPU (12-rib translucent silicone + animated traveling light-pulse wave shader!)
#   - 2x XPG Lancer Angular Prism-Cut DDR5 RAM (gradient frosted top diffusers)
#   - Custom 75% Mechanical Keyboard with 2K backlit keycap legend projection + coiled GX16 aviator cable
#   - Varnished dark oak wood floor, walnut acoustic slats, CC0 studio camera & succulent, Sony FX3 lens optics & grain.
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
PREV_DIR = os.path.join(V2_DIR, "previews")
POLY_BLEND = os.path.join(CACHE_DIR, "polyhaven_pack.blend")
OUT_BLEND = os.path.join(SCRIPT_DIR, "pc_setup_v2.blend")
os.makedirs(PREV_DIR, exist_ok=True)

ACCENTS = {
    "crimson": {
        "rgb": (1.0, 0.009, 0.004),
        "hot": (1.0, 0.085, 0.035),
        "soft": (0.95, 0.018, 0.008),
        "light": (1.0, 0.025, 0.014),
        "aio": "aio_panorama_crimson.png",
        "minibar": "minibar_crimson.png",
    },
    "blue": {
        "rgb": (0.0, 0.56, 1.0),
        "hot": (0.02, 0.74, 1.0),
        "soft": (0.0, 0.42, 0.95),
        "light": (0.01, 0.52, 1.0),
        "aio": "aio_panorama_blue.png",
        "minibar": "minibar_blue.png",
    },
}

POLY_CACHE_ROOT = os.path.join(os.path.expanduser("~"), ".cache", "blender-cli", "polyhaven")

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

def make_box(name, size, loc, col, mat=None, rot=(0, 0, 0), bevel=0.0025, segments=2, parent=None, uv_box=False):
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
                    l[uv].uv = (co.x * 0.9 + 0.5, co.y * 0.9 + 0.5)
                elif abs(n.y) > 0.7:
                    l[uv].uv = (co.x * 0.9 + 0.5, co.z * 0.9 + 0.5)
                else:
                    l[uv].uv = (co.y * 0.9 + 0.5, co.z * 0.9 + 0.5)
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

# ---------- PHOTOREALISTIC PROCEDURAL & ANIMATABLE SHADERS ----------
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
    # Multi-scale real micro-imperfection roughness (fine grain + subtle smudges)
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
    # Photorealistic Lian Li Strimer Plus V2 moving light-wave translucent silicone shader!
    # Animatable via the "WavePhase" Value node so luminous pulse bands glide continuously down the ribs.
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

    # Traveling pulse along UV.x (cable length) + subtle micro-rib modulation along UV.y
    ph = nt.nodes.new("ShaderNodeValue")
    ph.name = "WavePhase"
    ph.outputs[0].default_value = phase

    add_p = nt.nodes.new("ShaderNodeMath")
    add_p.operation = "ADD"
    nt.links.new(sep.outputs["X"], add_p.inputs[0])
    nt.links.new(ph.outputs[0], add_p.inputs[1])

    # Sine wave squared twice -> crisp bright traveling pulse band with soft translucent silicone between pulses!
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
    pw.inputs[1].default_value = 5.5  # tight hot traveling band!
    nt.links.new(mr_w.outputs["Result"], pw.inputs[0])

    # Emission color shifts from rich saturated accent body -> hot bright core on the pulse crest!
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

    # Emission strength: saturated translucent glowing silicone (1.1) surging to 8.5 on traveling wave pulse!
    str_mr = nt.nodes.new("ShaderNodeMapRange")
    str_mr.inputs["From Min"].default_value = 0.0
    str_mr.inputs["From Max"].default_value = 1.0
    str_mr.inputs["To Min"].default_value = 1.1
    str_mr.inputs["To Max"].default_value = 8.5
    nt.links.new(pw.outputs["Value"], str_mr.inputs["Value"])
    nt.links.new(str_mr.outputs["Result"], bsdf.inputs["Emission Strength"])

    # Fine silicone cross-grain micro-bump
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
    # Inner-hub radial glow across curved translucent GPU impeller blades (matches photo 1:1!)
    # Object coords are centered on each GPU fan hub (radius 0.015 .. 0.044m)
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

    # Falloff from bright hub core (r=0.014) to dark outer blade tips (r=0.043)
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
    str_mr.inputs["To Min"].default_value = 0.12
    str_mr.inputs["To Max"].default_value = 6.2
    nt.links.new(pw.outputs["Value"], str_mr.inputs["Value"])
    nt.links.new(str_mr.outputs["Result"], bsdf.inputs["Emission Strength"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m

def make_ram_gradient_mat(name, rgb, hot_rgb):
    # Frosted milky XPG Lancer prism top diffuser with smooth top-to-bottom luminosity gradient!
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

    # Gentle gradient: richer bright tip at top/middle fading smoothly toward ends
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
    str_mr.inputs["To Max"].default_value = 4.2
    nt.links.new(grad.outputs["Result"], str_mr.inputs["Value"])
    nt.links.new(str_mr.outputs["Result"], bsdf.inputs["Emission Strength"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m

def make_wave_strip_mat(name, rgb, hot_rgb, base_str=4.5, peak_str=11.5, freq=1.6, phase=0.2):
    # Animated subtly-traveling light bar shader for wall bars & desk rear LED strip!
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.18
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
    pw.inputs[1].default_value = 3.0
    nt.links.new(mr.outputs["Result"], pw.inputs[0])

    c_body = nt.nodes.new("ShaderNodeRGB"); c_body.name = "AccentRGB"
    c_body.outputs[0].default_value = (*rgb, 1.0)
    c_hot = nt.nodes.new("ShaderNodeRGB"); c_hot.name = "HotRGB"
    c_hot.outputs[0].default_value = (*hot_rgb, 1.0)
    mix_c = nt.nodes.new("ShaderNodeMix"); mix_c.data_type = "RGBA"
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
    # Physically accurate 4mm smoked tempered glass: Fresnel reflection + subtle dust/smudge + shadow bypass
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
    # Semi-silvered smoked optical mirror glass over the recessed infinity-mirror fan hub!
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

def make_screen_mat(name, img_filename, emission_strength=2.8, coat=0.35, rough=0.04):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.002, 0.002, 0.003, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.24
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.03
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.name = "ScreenTex"
    img_path = os.path.join(TEX_DIR, img_filename)
    img = bpy.data.images.load(img_path, check_existing=True)
    img.colorspace_settings.name = "sRGB"
    tex.image = img
    tex.extension = "CLIP"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = emission_strength
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m

def make_keycap_legend_mat(name, rgb):
    # Dark textured PBT keycap plastic with backlit translucent glowing crisp legends!
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.022, 0.023, 0.027, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0

    # Micro-textured PBT surface
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 340.0
    ns.inputs["Detail"].default_value = 6.0
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.3
    mr.inputs["From Max"].default_value = 0.7
    mr.inputs["To Min"].default_value = 0.34
    mr.inputs["To Max"].default_value = 0.48
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.05
    bp.inputs["Distance"].default_value = 0.0005
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(ns.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])

    # Backlit legend emission from 2K mask (UV-projected onto keycap top faces!)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.name = "KeyLegendTex"
    img = bpy.data.images.load(os.path.join(TEX_DIR, "kb_legends_mask.png"), check_existing=True)
    img.colorspace_settings.name = "Non-Color"
    tex.image = img
    tex.extension = "CLIP"
    nt.links.new(tc.outputs["UV"], tex.inputs["Vector"])

    # Slight tint from white-accent legend glow
    c_acc = nt.nodes.new("ShaderNodeRGB"); c_acc.name = "AccentRGB"
    c_acc.outputs[0].default_value = (min(1.0, rgb[0] * 0.65 + 0.35), min(1.0, rgb[1] * 0.65 + 0.35), min(1.0, rgb[2] * 0.65 + 0.35), 1.0)
    nt.links.new(c_acc.outputs[0], bsdf.inputs["Emission Color"])

    mul_s = nt.nodes.new("ShaderNodeMath"); mul_s.operation = "MULTIPLY"
    mul_s.inputs[1].default_value = 3.8
    nt.links.new(tex.outputs["Color"], mul_s.inputs[0])
    nt.links.new(mul_s.outputs["Value"], bsdf.inputs["Emission Strength"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m

def load_polyhaven_pbr_from_disk(asset_id, mat_name, dark_mult=0.30, rough_mult=0.60, uv_scale=(2.4, 2.4, 1.0), coat=0.0, coat_rough=0.14, normal_str=0.85):
    folder = os.path.join(POLY_CACHE_ROOT, asset_id, "2k")
    diff_p = os.path.join(folder, f"{asset_id}_diff_2k.jpg")
    rough_p = os.path.join(folder, f"{asset_id}_rough_2k.jpg")
    nor_p = os.path.join(folder, f"{asset_id}_nor_gl_2k.jpg")
    if not os.path.exists(diff_p):
        print(f"WARN: Missing cached Poly Haven map {diff_p}", flush=True)
        return make_pbr_mat(mat_name, (0.04, 0.03, 0.025), 0.0, 0.25, 0.40)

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
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    # Diffuse + mood darkening
    td = nt.nodes.new("ShaderNodeTexImage")
    idiff = bpy.data.images.load(diff_p, check_existing=True)
    idiff.colorspace_settings.name = "sRGB"
    td.image = idiff
    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Value"].default_value = dark_mult
    hsv.inputs["Saturation"].default_value = 0.85
    nt.links.new(mp.outputs["Vector"], td.inputs["Vector"])
    nt.links.new(td.outputs["Color"], hsv.inputs["Color"])
    nt.links.new(hsv.outputs["Color"], bsdf.inputs["Base Color"])

    # Roughness
    if os.path.exists(rough_p):
        tr = nt.nodes.new("ShaderNodeTexImage")
        ir = bpy.data.images.load(rough_p, check_existing=True)
        ir.colorspace_settings.name = "Non-Color"
        tr.image = ir
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = rough_mult
        mul.use_clamp = True
        nt.links.new(mp.outputs["Vector"], tr.inputs["Vector"])
        nt.links.new(tr.outputs["Color"], mul.inputs[0])
        nt.links.new(mul.outputs["Value"], bsdf.inputs["Roughness"])

    # OpenGL Normal Map
    if os.path.exists(nor_p):
        tn = nt.nodes.new("ShaderNodeTexImage")
        inor = bpy.data.images.load(nor_p, check_existing=True)
        inor.colorspace_settings.name = "Non-Color"
        tn.image = inor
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

    # Articulated Desk-Clamp Monitor Arm + routed braided display cables!
    desk_z_rel = 0.750 - center_z
    arm_y_rel = 0.48 - center_y
    make_box("Monitor_VESA", (0.115, 0.018, 0.115), (0.0, 0.046, 0.0), col, mats["gunmetal"], bevel=0.003, parent=piv)
    make_cyl("Monitor_Arm_Post", 0.022, abs(desk_z_rel) + 0.05, (0.0, arm_y_rel, desk_z_rel * 0.5 + 0.02), col, mats["dark_alu"], parent=piv)
    make_box("Monitor_Arm_Clamp", (0.095, 0.095, 0.030), (0.0, arm_y_rel, desk_z_rel + 0.015), col, mats["gunmetal"], bevel=0.004, parent=piv)
    make_curve_tube("Monitor_Arm_Link", [(0.0, arm_y_rel, 0.02), (0.0, (arm_y_rel + 0.05) * 0.5, 0.04), (0.0, 0.052, 0.0)], 0.016, col, mats["dark_alu"], parent=piv)
    # Braided DisplayPort + power cables tucked cleanly down monitor arm
    make_curve_tube("Monitor_Cable_DP", [(-0.04, 0.035, -0.09), (-0.02, 0.16, -0.14), (0.02, arm_y_rel - 0.02, desk_z_rel + 0.04), (0.04, arm_y_rel + 0.04, desk_z_rel - 0.04)], 0.0042, col, mats["braided_black"], parent=piv)

    # Top BenQ-style Asymmetric Monitor Light Bar
    lb_z = H * 0.5 + 0.023
    make_cyl("Monitor_LightBar_Tube", 0.011, 0.44, (0.0, -0.022, lb_z), col, mats["dark_alu"], rot=(0, math.radians(90), 0), verts=28, bevel=0.002, parent=piv)
    make_box("Monitor_LightBar_Clamp", (0.052, 0.052, 0.022), (0.0, 0.010, lb_z - 0.004), col, mats["gunmetal"], bevel=0.003, parent=piv)
    make_box("Monitor_LightBar_Diffuser", (0.40, 0.007, 0.0025), (0.0, -0.026, lb_z - 0.010), col, mats["led_task"], bevel=0.0004, parent=piv)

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

# ---------- LIAN LI UNI FAN SL-INF / TL (MATTE BLACK BLADES + REAL INFINITY-MIRROR HUB + 45-DEG RAILS) ----------
def build_unifan_inf(name, loc, rot, radius, col, mats, parent, show_side_strips=True):
    # Matches media_1798736532428_65b19893.jpg 1:1:
    # - Matte black octagonal PBT housing (NO neon circular ring!)
    # - Matte black sculpted 7-blade impeller
    # - Real recessed multi-depth infinity-mirror center hub (5 receding luminous diagonal mirror stripes behind optical glass!)
    # - Razor-sharp 1.5mm 45-degree chamfered corner accent lines + side infinity-mirror trim!
    fp = bpy.data.objects.new(name, None)
    fp.location = Vector(loc)
    fp.rotation_euler = Euler(rot, "XYZ")
    fp.parent = parent
    link_obj(fp, col)

    sz = radius * 2.04  # ~120mm standard
    thick = 0.026
    hs = sz * 0.5
    cham = 0.017

    # 1. Real Octagonal Chamfered Fan Frame WITH Circular Open Bore!
    bm = bmesh.new()
    segs = 32
    r_bore = radius * 0.92
    # Outer octagon vertices (8 points matching chamfered UNI FAN corners!)
    oct_pts = [
        ( hs,  hs - cham), ( hs - cham,  hs),
        (-hs + cham,  hs), (-hs,  hs - cham),
        (-hs, -hs + cham), (-hs + cham, -hs),
        ( hs - cham, -hs), ( hs, -hs + cham),
    ]
    # Sample 32 perimeter points around the octagon to cleanly bridge with the 32-seg inner circle!
    perim = []
    for k in range(8):
        p0 = Vector(oct_pts[k])
        p1 = Vector(oct_pts[(k + 1) % 8])
        for s in range(4):
            p = p0.lerp(p1, s / 4.0)
            perim.append((p.x, p.y))
    # Sort inner bore angles to match octagon perimeter angles cleanly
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

    # 2. Razor-Thin 1.6mm Angled Corner Accent Light Segments (exact Lian Li UNI FAN TL/SL-INF lines!)
    if show_side_strips:
        for sx in (-1, 1):
            make_box(f"{name}_SideLine_{sx}", (0.0016, sz - cham * 2.1, 0.0016), (sx * (hs - 0.002), 0, hz + 0.0005), col, mats["led_thin"], bevel=0.0002, parent=fp)
            # Sleek razor-thin recessed side infinity strip (1.8mm tall, flanked by dark anodized metal — NOT a thick white brick!)
            make_box(f"{name}_SideBezel_{sx}", (0.0024, sz * 0.72, 0.0095), (sx * (hs + 0.0004), 0, 0), col, mats["dark_alu"], bevel=0.0005, parent=fp)
            make_box(f"{name}_SideRail_{sx}", (0.0014, sz * 0.64, 0.0018), (sx * (hs + 0.0014), 0, 0), col, mats["led_thin"], bevel=0.0002, parent=fp)
            for sy in (-1, 1):
                cx = sx * (hs - cham * 0.52)
                cy = sy * (hs - cham * 0.52)
                ang = math.radians(-45 if (sx * sy > 0) else 45)
                make_box(f"{name}_ChamLine_{sx}_{sy}", (cham * 1.18, 0.0016, 0.0016), (cx, cy, hz + 0.0005), col, mats["led_thin"], rot=(0, 0, ang), bevel=0.0002, parent=fp)

    # 3. Sculpted MATTE BLACK 7-Blade Impeller (REALISTIC curved sweep, ZERO cartoon glow!)
    bm_b = bmesh.new()
    n_blades = 7
    r_hub = radius * 0.34
    for k in range(n_blades):
        a0 = 2.0 * math.pi * k / n_blades
        # 3 radial rings for true swept curved airfoil blade!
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

    # 4. TRUE MULTI-DEPTH INFINITY-MIRROR CENTER HUB (recessed open cavity so ALL 5 glowing mirror layers shine!)
    # HubBody sits recessed at z=-0.006 (depth=0.012 -> front face at z=0.000), leaving a clean 10mm optical tunnel!
    make_cyl(f"{name}_HubBody", r_hub, 0.012, (0, 0, -0.006), col, mats["dark_alu"], verts=32, bevel=0.001, parent=fp)
    make_ring_mesh(f"{name}_HubRim", r_hub, r_hub * 0.87, 0.011, (0, 0, 0.0055), col, mats["dark_alu"], segs=32, parent=fp)
    make_cyl(f"{name}_HubMirrorBack", r_hub * 0.86, 0.001, (0, 0, 0.0006), col, mats["chrome_dark"], verts=28, bevel=0, parent=fp)
    # 5 Receding stacked luminous parallel diagonal mirror stripes inside the open optical cavity!
    # Offset perpendicular to the -38 deg bar orientation (+sin38, +cos38) so all parallel tunnel stripes separate cleanly!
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
    # Smoked optical glass cover over the open infinity-mirror tunnel!
    make_cyl(f"{name}_HubGlass", r_hub * 0.87, 0.0012, (0, 0, 0.0108), col, mats["inf_glass"], verts=32, bevel=0.0003, parent=fp)
    return fp

# ---------- BUILD FLAGSHIP TILTED VERTICAL TRIPLE-FAN RTX GPU (REAL CIRCULAR SHROUD BORES!) ----------
def build_flagship_gpu(loc, tilt_deg, col, mats, parent):
    # Matches media_1798736532428_65b19893.jpg 1:1:
    # - Tilted 12-deg diagonally on an angled vertical GPU mount!
    # - Thick matte-black chamfered shroud WITH 3 REAL RECESSED CIRCULAR FAN CUTOUT BORES!
    # - 3x curved translucent spinning impellers with INNER-HUB RADIAL GLOW (bright hub -> soft blade fade -> NO outer ring!)
    # - 3 razor-thin diagonal/L corner accent lines on the right shroud edge + straight bottom lightbar + heatsink fins!
    gp = bpy.data.objects.new("PC_GPU_Root", None)
    gp.location = Vector(loc)
    # Tilt diagonally in YZ plane when viewed from -X!
    gp.rotation_euler = Euler((math.radians(-tilt_deg), 0, 0), "XYZ")
    gp.parent = parent
    link_obj(gp, col)

    L, H, T = 0.326, 0.136, 0.056  # Y length, Z height, X thickness
    # Backplate + internal dark heatsink block (behind the fan bores so fans sit inside deep real dark cavities!)
    make_box("PC_GPU_Backplate", (0.006, L - 0.004, H - 0.004), (T * 0.5 - 0.003, 0, 0), col, mats["dark_alu"], bevel=0.0015, parent=gp)
    make_box("PC_GPU_FinBlock", (T - 0.022, L - 0.016, H - 0.014), (0.006, 0, 0), col, mats["heatsink_metal"], bevel=0.001, parent=gp)
    # Visible nickel-plated heatpipes & top cooling fins
    for hp_i in range(4):
        make_cyl(f"PC_GPU_Heatpipe_{hp_i}", 0.0035, L - 0.04, (0.002 + (hp_i - 1.5) * 0.008, 0, H * 0.5 - 0.010), col, mats["chrome_dark"], rot=(math.radians(90), 0, 0), verts=16, bevel=0, parent=gp)

    # REAL PIERCED FRONT SHROUD FACEPLATE WITH 3 CIRCULAR CHAMFERED FAN CUTOUT BORES!
    # Built cleanly out of 3 contiguous square-with-hole bay tiles along Y + chamfered side rails!
    bay_w = 0.102
    r_hole = 0.0455
    plate_thick = 0.014
    x_front = -T * 0.5
    bm_sh = bmesh.new()
    for b_idx, cy in enumerate((-bay_w, 0.0, bay_w)):
        # Outer rectangle of this bay (with slight wider left/right overhang on ends)
        y_lo = cy - bay_w * 0.5 - (0.010 if b_idx == 0 else 0.0)
        y_hi = cy + bay_w * 0.5 + (0.010 if b_idx == 2 else 0.0)
        z_lo, z_hi = -H * 0.5, +H * 0.5
        # Sample 32 points on bay outer rectangle matching angles around (cy, 0)
        segs = 32
        f_out, f_in, b_out, b_in = [], [], [], []
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            dy, dz = math.cos(ang), math.sin(ang)
            # Ray-box intersection from (cy, 0) to bay rectangle [y_lo, y_hi] x [z_lo, z_hi]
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

    # Top & Bottom sculpted aluminum shroud wrap cheeks
    make_box("PC_GPU_TopWrap", (T - 0.006, L, 0.008), (0.002, 0, H * 0.5 - 0.003), col, mats["dark_alu"], bevel=0.002, parent=gp)
    make_box("PC_GPU_BotWrap", (T - 0.006, L, 0.008), (0.002, 0, -H * 0.5 + 0.003), col, mats["dark_alu"], bevel=0.002, parent=gp)

    # Razor-thin 3-line corner L-accent light (exact front-right corner of GPU in media_1798736532428_65b19893.jpg!)
    # Notice: front of case is -Y, so right side of GPU when viewing from -X is -Y!
    for l_i in range(3):
        y_line = -L * 0.5 + 0.008 + l_i * 0.0055
        z_len = 0.044 - l_i * 0.008
        make_box(f"PC_GPU_CornerL_{l_i}", (0.0022, 0.0018, z_len), (x_front - 0.0006, y_line, H * 0.5 - 0.012 - z_len * 0.5), col, mats["led_thin"], bevel=0.0003, parent=gp)
    # Crisp thin straight bottom mount accent bar (exact bottom-left line under GPU in photo!)
    make_box("PC_GPU_BotLightbar", (0.004, L * 0.58, 0.0032), (x_front - 0.001, 0.038, -H * 0.5 - 0.008), col, mats["led_thin"], bevel=0.0004, parent=gp)

    # 3x Recessed Curved Translucent GPU Fans WITH INNER-HUB RADIAL GLOW!
    for g_idx, cy in enumerate((-bay_w, 0.0, bay_w)):
        f_root = bpy.data.objects.new(f"PC_GPU_Fan_{g_idx}", None)
        f_root.location = Vector((x_front + 0.009, cy, 0.0))
        f_root.parent = gp
        link_obj(f_root, col)

        # Brushed aluminum center hub cap (catches crisp reflection, center of radial light!)
        make_cyl(f"PC_GPU_Hub_{g_idx}", 0.0155, 0.012, (0, 0, 0), col, mats["chrome_dark"], rot=(0, math.radians(-90), 0), verts=28, bevel=0.0015, parent=f_root)
        # Inner bright collar ring tucked RIGHT AROUND the center hub (the real physical LED source inside the hub!)
        make_ring_mesh(f"PC_GPU_HubLED_{g_idx}", 0.019, 0.015, 0.008, (0.001, 0, 0), col, mats["led_gpu_core"], rot=(0, math.radians(-90), 0), segs=28, parent=f_root)

        # 11 Swept Overlapping Translucent Blades (silky motion-blurred fan vortex match!)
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

    # Angled vertical GPU mount bracket underneath
    make_box("PC_GPU_Bracket", (0.030, 0.16, 0.048), (0.012, 0.02, -H * 0.5 - 0.025), col, mats["dark_alu"], bevel=0.002, parent=gp)
    return gp

# ---------- BUILD TRYX PANORAMA 360 90-DEG L-CURVED AMOLED AIO BLOCK ----------
def build_tryx_panorama_aio(loc, col, mats, parent):
    # Matches media_1798736532428_65b19893.jpg 1:1:
    # Seamless 90-degree L-curved panoramic AMOLED glass wrapping from left showcase face (-X)
    # smoothly around the front-left corner onto the front face (-Y)!
    ap = bpy.data.objects.new("PC_AIO_Root", None)
    ap.location = Vector(loc)
    ap.parent = parent
    link_obj(ap, col)

    # Dimensions: 112mm along Y (left showcase face), 62mm along X (front wrap face), 68mm tall, 16mm corner fillet!
    w_left = 0.096   # straight section on -X face
    w_front = 0.052  # straight section on -Y face
    r_bend = 0.016   # smooth 90-deg curved glass corner radius!
    H = 0.068

    # Inner brushed dark aluminum pump block housing behind the curved glass
    make_box("PC_AIO_PumpCore", (w_front + r_bend - 0.004, w_left + r_bend - 0.004, H - 0.002),
             ((w_front + r_bend) * 0.5 + 0.002, (w_left + r_bend) * 0.5 + 0.002, 0),
             col, mats["dark_alu"], bevel=0.004, parent=ap)

    # Build continuous polyline along the L-curve (u=0 at rear +Y of -X face -> around corner at (0,0) -> u=1 at +X of -Y face!)
    # Viewed from -X looking toward +X: +Y is LEFT, -Y is RIGHT!
    # So u=0 starts at (x=0, y=w_left+r_bend) [LEFT], runs straight to (0, r_bend), curves 90-deg around center (r_bend, r_bend)
    # to (r_bend, 0), then runs straight along -Y face to (r_bend+w_front, 0) [RIGHT]!
    # That puts MOHIETH on the main left-facing showcase screen (u=0..0.65) and the 36°C AIO gauge wrapping around the 90-deg corner (u=0.65..1.0)!!
    pts = []
    # Segment 1: straight along -X face (+Y -> corner)
    for i in range(10):
        t = i / 10.0
        pts.append((0.0, r_bend + w_left * (1.0 - t)))
    # Segment 2: 90-deg smooth curved glass corner (14 segments for mirror-like specular bend!)
    for i in range(15):
        ang = math.pi - (math.pi * 0.5) * (i / 14.0)  # pi -> pi/2? Wait: center is (r_bend, r_bend);
        # At start (0, r_bend): vector from center = (-r, 0) -> angle = pi
        # At end (r_bend, 0): vector from center = (0, -r) -> angle = 1.5*pi!
        a = math.pi + (math.pi * 0.5) * (i / 14.0)
        pts.append((r_bend + r_bend * math.cos(a), r_bend + r_bend * math.sin(a)))
    # Segment 3: straight along -Y front face (corner -> +X)
    for i in range(1, 9):
        t = i / 8.0
        pts.append((r_bend + w_front * t, 0.0))

    # Compute exact arc-length U coordinate so 2:1 image never stretches!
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
    # Verify outward normal at start point (x=0 face should point -X!)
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

    # Razor-thin 1.5mm glowing upper metallic trim lip along the top of the curved AMOLED (matches photo!)
    top_pts_3d = [(x - 0.0005, y - 0.0005, H * 0.5 + 0.0012) for (x, y) in pts[::2]]
    make_curve_tube("PC_AIO_TopTrimLED", top_pts_3d, 0.0012, col, mats["led_thin"], parent=ap, bevel_res=3)
    return ap

# ---------- BUILD 3D HEXAGONAL HONEYCOMB VENT PANEL ----------
def build_hex_vent_panel(name, loc, width_x, height_z, col, mats, parent):
    # Real 3D hexagonal mesh struts on the rear exhaust wall (catches realistic backlight — zero flat black wall!)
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
            # Build 6 outer + 6 inner vertices forming a crisp real hollow hexagon cell!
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
    # Builds 12 true UV-mapped parallel translucent silicone ribs + 2 matte black cable combs!
    # UV.x runs 0->1 cleanly along the curve length so our traveling light-wave shader glides smoothly!
    comb_indices = [0.28, 0.72]
    for r_i in range(n_ribs):
        off_s = (r_i - (n_ribs - 1) * 0.5) * rib_pitch
        off_vec = Vector(normal_axis) * off_s
        # Sample smooth cubic Catmull-Rom / Bezier along centerline_pts (4 pts)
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

    # Matte-black precision cable combs holding the 12 translucent ribs together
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

    # Exact Lian Li O11D EVO RGB dimensions: 290mm W x 478mm D x 471mm H!
    W, D, H = 0.290, 0.478, 0.452
    z0 = 0.019

    # 1. 4 machined aluminum/rubber feet resting flush at Z=0
    for fx in (-W*0.38, W*0.38):
        for fy in (-D*0.40, D*0.40):
            make_box(f"PC_Foot_{fx:.2f}_{fy:.2f}", (0.048, 0.058, z0), (fx, fy, z0 * 0.5), col, mats["dark_alu"], bevel=0.003, parent=root)

    # 2. Structural Dual-Chamber Frame (pitch-dark anodized matte aluminum)
    make_box("PC_BottomPlinth", (W, D, 0.028), (0, 0, z0 + 0.014), col, mats["dark_alu"], bevel=0.0035, parent=root)
    make_box("PC_TopLid", (W, D, 0.028), (0, 0, z0 + H - 0.014), col, mats["dark_alu"], bevel=0.0035, parent=root)
    make_box("PC_RightWall", (0.016, D, H), (W*0.5 - 0.008, 0, z0 + H*0.5), col, mats["dark_alu"], bevel=0.003, parent=root)
    # Rear wall split into solid cable-chamber strip + REAL 3D HEXAGONAL HONEYCOMB VENT MESH on showcase side!
    make_box("PC_RearWall_Right", (W*0.38, 0.014, H), (W*0.31, D*0.5 - 0.007, z0 + H*0.5), col, mats["dark_alu"], bevel=0.002, parent=root)
    make_box("PC_RearWall_FrameTop", (W*0.64, 0.014, 0.045), (-W*0.18, D*0.5 - 0.007, z0 + H - 0.022), col, mats["dark_alu"], bevel=0.002, parent=root)
    make_box("PC_RearWall_FrameBot", (W*0.64, 0.014, 0.045), (-W*0.18, D*0.5 - 0.007, z0 + 0.022), col, mats["dark_alu"], bevel=0.002, parent=root)
    build_hex_vent_panel("PC_Rear_HexMesh", (-W*0.18, D*0.5 - 0.008, z0 + H*0.5), W*0.58, H - 0.085, col, mats, root)

    # Dual-chamber recessed motherboard divider tray + angled rubber cable grommets
    tray_x = 0.056
    make_box("PC_MB_Tray", (0.008, D - 0.044, H - 0.056), (tray_x, 0.006, z0 + H*0.5), col, mats["dark_pbt"], bevel=0.0015, parent=root)
    for gz in (z0 + 0.16, z0 + 0.28):
        make_box(f"PC_Grommet_{gz:.2f}", (0.014, 0.032, 0.072), (tray_x - 0.003, -0.078, gz), col, mats["rubber_matte"], bevel=0.003, parent=root)

    # 3. Real 1.8mm Continuous Razor-Thin L-Shaped Perimeter ARGB Strips (O11D EVO RGB signature!)
    make_box("PC_LED_TopL", (0.0022, D - 0.008, 0.0022), (-W*0.5 + 0.0005, 0, z0 + H - 0.014), col, mats["led_thin"], bevel=0.0004, parent=root)
    make_box("PC_LED_TopF", (W - 0.008, 0.0022, 0.0022), (0, -D*0.5 + 0.0005, z0 + H - 0.014), col, mats["led_thin"], bevel=0.0004, parent=root)
    make_box("PC_LED_BotL", (0.0022, D - 0.008, 0.0022), (-W*0.5 + 0.0005, 0, z0 + 0.014), col, mats["led_thin"], bevel=0.0004, parent=root)
    make_box("PC_LED_BotF", (W - 0.008, 0.0022, 0.0022), (0, -D*0.5 + 0.0005, z0 + 0.014), col, mats["led_thin"], bevel=0.0004, parent=root)

    # 4. Real Bottom-Front Recessed I/O Panel (USB-A, USB-C, 3.5mm Audio Jack, Power button!)
    io_z = z0 + 0.014
    io_y = -D*0.5 + 0.001
    make_box("PC_IO_Plate", (0.115, 0.006, 0.018), (-0.045, io_y, io_z), col, mats["gunmetal"], bevel=0.001, parent=root)
    for ux in (-0.082, -0.062):
        make_box(f"PC_IO_USBA_{ux:.3f}", (0.013, 0.004, 0.006), (ux, io_y - 0.002, io_z), col, mats["dark_pbt"], bevel=0.0004, parent=root)
    make_box("PC_IO_USBC", (0.009, 0.004, 0.0038), (-0.042, io_y - 0.002, io_z), col, mats["chrome_dark"], bevel=0.001, parent=root)
    make_cyl("PC_IO_AudioJack", 0.0026, 0.004, (-0.025, io_y - 0.002, io_z), col, mats["chrome_dark"], rot=(math.radians(90), 0, 0), verts=16, bevel=0, parent=root)
    make_box("PC_IO_PowerBtn", (0.014, 0.004, 0.005), (-0.004, io_y - 0.002, io_z), col, mats["brushed_metal"], bevel=0.0006, parent=root)

    # 5. Detailed ATX Motherboard (finned VRM heatsinks, M.2 armor, capacitors, matte dark PCB)
    mb_x = tray_x - 0.009
    mb_y = 0.062
    mb_z = z0 + 0.232
    make_box("PC_Motherboard_PCB", (0.005, 0.244, 0.305), (mb_x, mb_y, mb_z), col, mats["pcb_dark"], bevel=0.0008, parent=root)
    # Multi-fin anodized VRM heatsinks
    make_box("PC_MB_VRM_Rear", (0.026, 0.046, 0.132), (mb_x - 0.015, mb_y + 0.092, mb_z + 0.062), col, mats["dark_alu"], bevel=0.0025, parent=root)
    for fi in range(6):
        make_box(f"PC_MB_VRMFin_{fi}", (0.028, 0.003, 0.120), (mb_x - 0.016, mb_y + 0.075 + fi*0.0068, mb_z + 0.062), col, mats["gunmetal"], bevel=0.0005, parent=root)
    make_box("PC_MB_VRM_Top", (0.024, 0.118, 0.032), (mb_x - 0.014, mb_y + 0.010, mb_z + 0.128), col, mats["dark_alu"], bevel=0.0025, parent=root)
    make_box("PC_MB_Chipset", (0.014, 0.078, 0.078), (mb_x - 0.009, mb_y - 0.062, mb_z - 0.088), col, mats["dark_alu"], bevel=0.002, parent=root)
    make_box("PC_MB_M2_Shield", (0.010, 0.115, 0.028), (mb_x - 0.007, mb_y + 0.020, mb_z - 0.038), col, mats["gunmetal"], bevel=0.0018, parent=root)
    # Subtle micro-LED accent slash on rear VRM shroud (NOT a giant glowing rectangle!)
    make_box("PC_MB_VRMSlash", (0.002, 0.003, 0.052), (mb_x - 0.029, mb_y + 0.086, mb_z + 0.078), col, mats["led_thin"], rot=(math.radians(14), 0, 0), bevel=0.0003, parent=root)
    # Capacitor row near CPU socket
    for ci in range(7):
        make_cyl(f"PC_MB_Cap_{ci}", 0.0032, 0.009, (mb_x - 0.007, mb_y + 0.064, mb_z + 0.010 + ci*0.011), col, mats["chrome_dark"], rot=(0, math.radians(90), 0), verts=14, bevel=0.0005, parent=root)

    # 6. 2x Sculpted Angular XPG Lancer Prism-Cut DDR5 RAM Modules (matches photo 1:1!)
    for r_idx in range(2):
        ry = mb_y - 0.054 - r_idx * 0.017
        make_box(f"PC_RAM_Body_{r_idx}", (0.038, 0.0075, 0.134), (mb_x - 0.022, ry, mb_z + 0.036), col, mats["dark_alu"], bevel=0.0015, parent=root)
        # Sculpted translucent milky prism light-guide bar with gradient shader!
        make_box(f"PC_RAM_Prism_{r_idx}", (0.011, 0.0072, 0.130), (mb_x - 0.045, ry, mb_z + 0.036), col, mats["ram_grad"], bevel=0.0018, parent=root)

    # 7. TRYX PANORAMA 360 90-DEGREE L-CURVED AMOLED AIO PUMP BLOCK!
    aio_origin = (mb_x - 0.072, mb_y - 0.028, mb_z + 0.038)
    build_tryx_panorama_aio(aio_origin, col, mats, root)
    # 2 Braided black AIO coolant tubes routing cleanly up-left to 360mm radiator + luminous collar!
    make_curve_tube(
        "PC_AIO_Tube_1",
        [(mb_x - 0.030, mb_y + 0.062, mb_z + 0.072),
         (mb_x - 0.052, mb_y + 0.095, mb_z + 0.132),
         (mb_x - 0.028, mb_y + 0.060, z0 + H - 0.072),
         (mb_x - 0.010, -0.100, z0 + H - 0.055)],
        0.0072, col, mats["braided_black"], parent=root
    )
    make_curve_tube(
        "PC_AIO_Tube_2",
        [(mb_x - 0.030, mb_y + 0.048, mb_z + 0.074),
         (mb_x - 0.046, mb_y + 0.076, mb_z + 0.138),
         (mb_x - 0.022, mb_y + 0.042, z0 + H - 0.076),
         (mb_x - 0.010, -0.120, z0 + H - 0.055)],
        0.0072, col, mats["braided_black"], parent=root
    )
    # Luminous ribbed tube collar clip near top-left tube bend (matches exact glowing upper-left curve in photo!)
    build_strimer_ribbon(
        "PC_AIO_Collar",
        [(mb_x - 0.036, mb_y + 0.074, mb_z + 0.098),
         (mb_x - 0.050, mb_y + 0.090, mb_z + 0.126),
         (mb_x - 0.036, mb_y + 0.075, mb_z + 0.150),
         (mb_x - 0.024, mb_y + 0.052, mb_z + 0.162)],
        4, 0.0038, 0.0017, (0, 1, 0), col, mats, root
    )

    # 8. TILTED 12-DEGREE VERTICAL FLAGSHIP TRIPLE-FAN RTX GPU!
    build_flagship_gpu((-0.052, 0.032, z0 + 0.148), 11.5, col, mats, root)

    # 9. ANIMATED TRAVELING-WAVE LIAN LI STRIMER PLUS V2 CABLES (sleek dual curved ribbons above GPU!)
    build_strimer_ribbon(
        "PC_Strimer_ATX24",
        [(mb_x - 0.006, mb_y - 0.095, mb_z + 0.062),
         (mb_x - 0.088, mb_y - 0.104, mb_z + 0.064),
         (mb_x - 0.082, mb_y - 0.162, mb_z + 0.050),
         (tray_x + 0.004, mb_y - 0.172, mb_z + 0.044)],
        12, 0.0044, 0.0019, (0, 0, 1), col, mats, root
    )
    build_strimer_ribbon(
        "PC_Strimer_GPU",
        [(-0.046, 0.025, z0 + 0.222),
         (-0.078, -0.045, z0 + 0.264),
         (-0.064, -0.118, z0 + 0.246),
         (tray_x + 0.004, -0.136, z0 + 0.192)],
        10, 0.0042, 0.0018, (1, 0, 0), col, mats, root
    )

    # 10. LIAN LI UNI FAN SL-INF / TL FANS (MATTE BLACK BLADES + INFINITY MIRROR HUBS + 45-DEG CORNER LINES!)
    make_box("PC_Radiator_360", (0.124, 0.400, 0.030), (-0.024, 0.005, z0 + H - 0.044), col, mats["dark_alu"], bevel=0.002, parent=root)
    for idx, fy in enumerate((-0.124, 0.0, 0.124)):
        build_unifan_inf(f"PC_Fan_Top_{idx}", (-0.024, fy, z0 + H - 0.072), (math.radians(180), 0, 0), 0.057, col, mats, root, show_side_strips=True)
    # 3 Right-side vertical intake stack (facing -X!)
    for idx, fz in enumerate((z0 + 0.095, z0 + 0.219, z0 + 0.343)):
        build_unifan_inf(f"PC_Fan_Side_{idx}", (tray_x - 0.017, -0.162, fz), (0, math.radians(-90), 0), 0.057, col, mats, root, show_side_strips=True)
    # 2 Bottom intake fans (facing +Z upward!)
    for idx, fy in enumerate((-0.115, 0.015)):
        build_unifan_inf(f"PC_Fan_Bot_{idx}", (-0.024, fy, z0 + 0.041), (0, 0, 0), 0.057, col, mats, root, show_side_strips=True)
    # 1 Rear exhaust fan (facing -Y forward!)
    build_unifan_inf("PC_Fan_Rear", (-0.024, D*0.5 - 0.028, z0 + 0.296), (math.radians(90), 0, 0), 0.055, col, mats, root, show_side_strips=False)

    # 11. Pillar-less 4mm Tinted Tempered Glass (Left + Front, thin ceramic edge trim)
    make_box("PC_Glass_Left", (0.004, D - 0.016, H - 0.056), (-W*0.5 + 0.003, 0, z0 + H*0.5), col, mats["glass"], bevel=0.0008, parent=root)
    make_box("PC_Glass_Front", (W - 0.016, 0.004, H - 0.056), (0, -D*0.5 + 0.003, z0 + H*0.5), col, mats["glass"], bevel=0.0008, parent=root)
    return root

# ---------- CUSTOM 75% MECHANICAL KEYBOARD WITH REAL BACKLIT LEGENDS + PERIPHERALS ----------
def build_peripherals(mats):
    col = "Col_Peripherals"
    z_mat = 0.754

    kb = bpy.data.objects.new("Keyboard_Root", None)
    kb.location = Vector((-0.20, -0.135, z_mat))
    kb.rotation_euler = Euler((math.radians(-6.0), 0, 0), "XYZ")
    link_obj(kb, col)

    kw, kd, kh = 0.326, 0.138, 0.021
    # CNC chamfered matte-black anodized aluminum keyboard case (ZERO chunky fake glowing front slab!)
    make_box("KB_Case", (kw, kd, kh), (0, 0, kh * 0.5), col, mats["dark_alu"], bevel=0.003, parent=kb)
    # Recessed subtle switch-plate RGB diffuser deep under the keycap gaps
    make_box("KB_RGB_Plate", (kw - 0.018, kd - 0.018, 0.002), (0, 0, kh + 0.0002), col, mats["key_glow"], bevel=0.0003, parent=kb)
    # Authentic ultra-thin 1.5mm recessed side accent slit only on left/right cheeks!
    make_box("KB_SideSlit_L", (0.0018, kd * 0.65, 0.0018), (-kw*0.5 - 0.0003, 0, kh*0.45), col, mats["led_thin"], bevel=0.0003, parent=kb)
    make_box("KB_SideSlit_R", (0.0018, kd * 0.65, 0.0018), (kw*0.5 + 0.0003, 0, kh*0.45), col, mats["led_thin"], bevel=0.0003, parent=kb)

    # 82 Sculpted OEM-Profile Keycaps UV-mapped 1:1 to kb_legends_mask.png!
    bm = bmesh.new()
    uv_k = bm.loops.layers.uv.new("UVMap")
    u = 0.01905
    rows = [
        (5, [1,1,1,1,1,1,1,1,1,1,1,1,1,1]),
        (4, [1]*13 + [2,1]),
        (3, [1.5] + [1]*12 + [1.5,1]),
        (2, [1.75] + [1]*11 + [2.25,1]),
        (1, [2.25] + [1]*10 + [1.75,1,1]),
        (0, [1.25,1.25,1.25,6.25,1,1,1,1,1,1]),
    ]
    x_start = -kw * 0.5 + 0.013
    y_start = -kd * 0.5 + 0.018
    for r_i, widths in rows:
        cx = x_start
        cy = y_start + r_i * u
        for w_u in widths:
            key_w = w_u * u - 0.0028
            key_d = u - 0.0028
            key_h = 0.0092 + (0.0012 if r_i in (0, 5) else 0.0)
            bot_w, bot_d = key_w * 0.5, key_d * 0.5
            top_w, top_d = key_w * 0.37, key_d * 0.35
            kx = cx + w_u * u * 0.5
            z_b = kh + 0.0018
            z_t = z_b + key_h
            vb = [
                bm.verts.new((kx - bot_w, cy - bot_d, z_b)),
                bm.verts.new((kx + bot_w, cy - bot_d, z_b)),
                bm.verts.new((kx + bot_w, cy + bot_d, z_b)),
                bm.verts.new((kx - bot_w, cy + bot_d, z_b)),
            ]
            vt = [
                bm.verts.new((kx - top_w, cy - top_d, z_t)),
                bm.verts.new((kx + top_w, cy - top_d, z_t)),
                bm.verts.new((kx + top_w, cy + top_d, z_t)),
                bm.verts.new((kx - top_w, cy + top_d, z_t)),
            ]
            f_top = bm.faces.new((vt[0], vt[1], vt[2], vt[3]))
            for lp in f_top.loops:
                co = lp.vert.co
                # Project exact keyboard XY into [0..1] UV matching kb_legends_mask.png!
                lp[uv_k].uv = ((co.x + kw * 0.5) / kw, (co.y + kd * 0.5) / kd)
            for k in range(4):
                kn = (k + 1) % 4
                fs = bm.faces.new((vb[k], vb[kn], vt[kn], vt[k]))
                for lp in fs.loops:
                    lp[uv_k].uv = (0.002, 0.002)  # black corner -> zero bleed on sides!
            cx += w_u * u
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    km = bpy.data.meshes.new("KB_Keycaps")
    bm.to_mesh(km)
    bm.free()
    ko = bpy.data.objects.new("KB_Keycaps", km)
    ko.parent = kb
    ko.data.materials.append(mats["keycap_legend"])
    link_obj(ko, col)
    add_bevel(ko, width=0.0008, segments=2)

    # Knurled anodized rotary volume knob + sleek walnut/leather wrist rest
    make_cyl("KB_RotaryKnob", 0.009, 0.014, (kw*0.5 - 0.018, kd*0.5 - 0.017, kh + 0.007), col, mats["chrome_dark"], verts=32, bevel=0.0012, parent=kb)
    make_box("KB_WristRest", (kw, 0.072, 0.016), (-0.20, -0.246, z_mat + 0.008), col, mats["leather_dark"], bevel=0.0055, uv_box=True)

    # Coiled Aviator Cable + Metallic GX16 Connector + Glowing Circular Puck (snow.techzone detail!)
    coil_pts = []
    for i in range(52):
        t = i / 51.0
        ang = t * 2.0 * math.pi * 9.0
        coil_pts.append((-0.34 + t * 0.125, -0.024 + math.cos(ang) * 0.0085, z_mat + 0.010 + math.sin(ang) * 0.0085))
    make_curve_tube("KB_CoiledCable", coil_pts, 0.0024, col, mats["braided_silver"])
    make_cyl("KB_GX16_Connector", 0.0068, 0.036, (-0.202, -0.024, z_mat + 0.008), col, mats["chrome_dark"], rot=(0, math.radians(90), 0), verts=24, bevel=0.0012)
    make_cyl("KB_CablePuck", 0.019, 0.010, (-0.168, -0.024, z_mat + 0.005), col, mats["dark_alu"], verts=32, bevel=0.0018)
    make_ring_mesh("KB_CablePuckLED", 0.013, 0.0105, 0.002, (-0.168, -0.024, z_mat + 0.0102), col, mats["led_thin"], segs=28)

    # Sculpted Ergonomic Wireless Gaming Mouse + side thumb buttons + illuminated scroll
    ms_loc = Vector((0.165, -0.145, z_mat))
    bm_m = bmesh.new()
    bmesh.ops.create_uvsphere(bm_m, u_segments=28, v_segments=18, radius=1.0)
    for v in bm_m.verts:
        v.co.x *= 0.032 * (1.0 - 0.15 * max(0, v.co.y))
        v.co.y *= 0.062
        v.co.z = 0.0 if v.co.z < 0 else v.co.z * 0.037 * (1.0 - 0.26 * max(0, v.co.y))
    bmesh.ops.recalc_face_normals(bm_m, faces=bm_m.faces)
    mm = bpy.data.meshes.new("Mouse_Body")
    bm_m.to_mesh(mm)
    bm_m.free()
    mo = bpy.data.objects.new("Mouse_Body", mm)
    mo.location = ms_loc
    mo.rotation_euler = Euler((0, 0, math.radians(-10)), "XYZ")
    mo.data.materials.append(mats["dark_pbt"])
    link_obj(mo, col)
    set_smooth(mo)
    make_cyl("Mouse_ScrollLED", 0.0048, 0.0045, (0, 0.036, 0.029), col, mats["led_thin"], rot=(0, math.radians(90), 0), verts=20, bevel=0.0008, parent=mo)
    make_box("Mouse_ThumbBtn1", (0.003, 0.014, 0.0045), (-0.030, 0.010, 0.018), col, mats["gunmetal"], bevel=0.0008, parent=mo)
    make_box("Mouse_ThumbBtn2", (0.003, 0.014, 0.0045), (-0.030, -0.007, 0.018), col, mats["gunmetal"], bevel=0.0008, parent=mo)

    # Studio Audio Interface / Desktop DAC + Matte Ceramic Mug on Coaster (subtle human realism!)
    make_box("Desk_AudioDAC", (0.145, 0.095, 0.036), (-0.66, -0.06, 0.750 + 0.018), col, mats["dark_alu"], rot=(0, 0, math.radians(14)), bevel=0.003)
    make_cyl("Desk_DAC_Knob", 0.014, 0.015, (-0.625, -0.105, 0.750 + 0.018), col, mats["chrome_dark"], rot=(math.radians(90), 0, math.radians(14)), verts=28, bevel=0.0015)
    make_box("Desk_DAC_Meter", (0.048, 0.002, 0.004), (-0.685, -0.098, 0.750 + 0.020), col, mats["led_thin"], rot=(0, 0, math.radians(14)), bevel=0.0003)
    # Matte black ceramic coffee mug on dark walnut coaster (far left desk)
    make_cyl("Desk_Coaster", 0.048, 0.005, (-0.82, -0.18, 0.750 + 0.0025), col, mats["walnut_desk"], verts=32, bevel=0.0012)
    make_cyl("Desk_Mug", 0.038, 0.088, (-0.82, -0.18, 0.750 + 0.049), col, mats["ceramic_matte"], verts=32, bevel=0.003)

    # Compact Angled Studio Monitor Speakers (with Kevlar-style woofer dome + tweeter + metallic rings)
    for side, sx, sy, rz in (("L", -0.74, 0.21, -18), ("R", 0.25, 0.22, 16)):
        sp = bpy.data.objects.new(f"Speaker_{side}", None)
        sp.location = Vector((sx, sy, 0.750))
        sp.rotation_euler = Euler((0, 0, math.radians(rz)), "XYZ")
        link_obj(sp, col)
        make_box(f"Speaker_{side}_Cab", (0.115, 0.145, 0.195), (0, 0, 0.105), col, mats["dark_alu"], rot=(math.radians(8), 0, 0), bevel=0.011, segments=3, parent=sp)
        make_cyl(f"Speaker_{side}_Woofer", 0.038, 0.009, (0, -0.072, 0.088), col, mats["kevlar_cone"], rot=(math.radians(98), 0, 0), verts=32, bevel=0.002, parent=sp)
        make_ring_mesh(f"Speaker_{side}_WooferRing", 0.042, 0.036, 0.005, (0, -0.075, 0.088), col, mats["chrome_dark"], rot=(math.radians(98), 0, 0), segs=32, parent=sp)
        make_cyl(f"Speaker_{side}_Tweeter", 0.015, 0.008, (0, -0.081, 0.155), col, mats["brushed_metal"], rot=(math.radians(98), 0, 0), verts=24, bevel=0.002, parent=sp)
        make_box(f"Speaker_{side}_Stand", (0.10, 0.12, 0.012), (0, 0.005, 0.006), col, mats["gunmetal"], bevel=0.003, parent=sp)

# ---------- ERGONOMIC STUDIO CHAIR ----------
def build_chair(loc, rot_z_deg, mats):
    col = "Col_Chair"
    ch = bpy.data.objects.new("Chair_Root", None)
    ch.location = Vector(loc)
    ch.rotation_euler = Euler((0, 0, math.radians(rot_z_deg)), "XYZ")
    link_obj(ch, col)

    make_cyl("Chair_Hub", 0.038, 0.075, (0, 0, 0.095), col, mats["gunmetal"], verts=24, parent=ch)
    for k in range(5):
        ang = 2.0 * math.pi * k / 5
        dx, dy = math.cos(ang), math.sin(ang)
        make_box(f"Chair_Leg_{k}", (0.29, 0.034, 0.024), (dx * 0.155, dy * 0.155, 0.075), col, mats["dark_alu"], rot=(0, math.radians(6), ang), bevel=0.005, parent=ch)
        make_cyl(f"Chair_Wheel_{k}", 0.028, 0.032, (dx * 0.295, dy * 0.295, 0.028), col, mats["gunmetal"], rot=(math.radians(90), 0, ang), verts=20, bevel=0.003, parent=ch)
    make_cyl("Chair_Piston", 0.024, 0.34, (0, 0, 0.26), col, mats["chrome_dark"], verts=24, parent=ch)
    make_box("Chair_TiltMech", (0.18, 0.22, 0.06), (0, 0, 0.42), col, mats["dark_alu"], bevel=0.005, parent=ch)
    make_box("Chair_Seat", (0.48, 0.49, 0.095), (0, 0.02, 0.485), col, mats["leather_dark"], bevel=0.026, segments=3, parent=ch)
    for s in (-1, 1):
        make_box(f"Chair_SeatBolster_{s}", (0.075, 0.46, 0.095), (s * 0.235, 0.02, 0.515), col, mats["leather_stealth"], rot=(0, math.radians(s * -14), 0), bevel=0.022, segments=3, parent=ch)
    make_box("Chair_BackMain", (0.44, 0.085, 0.78), (0, -0.235, 0.90), col, mats["leather_dark"], rot=(math.radians(-11), 0, 0), bevel=0.028, segments=3, parent=ch)
    for s in (-1, 1):
        make_box(f"Chair_BackBolster_{s}", (0.095, 0.115, 0.68), (s * 0.225, -0.205, 0.89), col, mats["leather_stealth"], rot=(math.radians(-11), 0, math.radians(s * -24)), bevel=0.025, segments=3, parent=ch)
    make_box("Chair_HeadPillow", (0.24, 0.075, 0.145), (0, -0.225, 1.175), col, mats["leather_dark"], rot=(math.radians(-11), 0, 0), bevel=0.028, segments=3, parent=ch)
    make_box("Chair_LumbarPillow", (0.29, 0.072, 0.155), (0, -0.155, 0.655), col, mats["leather_stealth"], rot=(math.radians(-8), 0, 0), bevel=0.026, segments=3, parent=ch)
    for s in (-1, 1):
        make_box(f"Chair_ArmPost_{s}", (0.035, 0.055, 0.24), (s * 0.305, -0.02, 0.56), col, mats["dark_alu"], bevel=0.004, parent=ch)
        make_box(f"Chair_ArmPad_{s}", (0.092, 0.265, 0.032), (s * 0.310, 0.01, 0.685), col, mats["leather_dark"], bevel=0.010, segments=2, parent=ch)

# ---------- BUILD ARCHITECTURAL ROOM, VARNISHED WOOD FLOOR, WALNUT DESK & PROPS ----------
def build_room_and_desk(mats):
    col_r = "Col_Room"
    col_d = "Col_Desk"

    # 1. Varnished Dark Oak Plank Wood Floor (Poly Haven CC0 wood_floor with clearcoat varnish!)
    bm_f = bmesh.new()
    uvf = bm_f.loops.layers.uv.new("UVMap")
    ff = bm_f.faces.new((
        bm_f.verts.new((-2.6, -2.8, 0.0)),
        bm_f.verts.new((+1.8, -2.8, 0.0)),
        bm_f.verts.new((+1.8, +0.75, 0.0)),
        bm_f.verts.new((-2.6, +0.75, 0.0)),
    ))
    for lp, uv_co in zip(ff.loops, ((0,0),(3.2,0),(3.2,2.6),(0,2.6))):
        lp[uvf].uv = uv_co
    bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces)
    fm = bpy.data.meshes.new("Floor_WoodPlank")
    bm_f.to_mesh(fm)
    bm_f.free()
    fo = bpy.data.objects.new("Floor_WoodPlank", fm)
    fo.data.materials.append(mats["wood_floor"])
    link_obj(fo, col_r)

    # 2. Corner Architectural Walls & Ceiling + Baseboards
    make_box("Wall_Back", (4.2, 0.08, 2.85), (-0.4, 0.66, 1.425), col_r, mats["wall_matte"], bevel=0)
    make_box("Wall_Right", (0.08, 3.6, 2.85), (1.36, -1.1, 1.425), col_r, mats["wall_matte"], bevel=0)
    make_box("Wall_Left", (0.08, 3.6, 2.85), (-2.24, -1.1, 1.425), col_r, mats["wall_matte"], bevel=0)
    make_box("Ceiling", (4.2, 3.6, 0.08), (-0.4, -1.1, 2.74), col_r, mats["wall_matte"], bevel=0)
    make_box("Baseboard_Back", (3.6, 0.020, 0.095), (-0.4, 0.610, 0.0475), col_r, mats["dark_alu"], bevel=0.003)
    make_box("Baseboard_Right", (0.020, 3.4, 0.095), (1.310, -1.08, 0.0475), col_r, mats["dark_alu"], bevel=0.003)

    # 3. Real Walnut-Grain Vertical Acoustic Wall Slats (UV-mapped black_walnut_veneer_02!)
    make_box("Acoustic_Felt", (1.52, 0.012, 1.85), (-0.38, 0.614, 1.62), col_r, mats["felt_black"], bevel=0)
    for i in range(28):
        sx = -1.10 + i * 0.053
        make_box(f"Acoustic_Slat_{i:02d}", (0.028, 0.020, 1.82), (sx, 0.598, 1.62), col_r, mats["walnut_desk"], bevel=0.0025, uv_box=True)

    # 4. Modular Geometric Wall LED Bars WITH SUBTLE TRAVELING WAVE SHADER!
    bar_pts = [(-0.82, 1.54), (-0.54, 1.69), (-0.24, 1.56), (0.06, 1.72), (0.30, 1.58)]
    for idx in range(len(bar_pts) - 1):
        (x1, z1), (x2, z2) = bar_pts[idx], bar_pts[idx + 1]
        dx, dz = x2 - x1, z2 - z1
        length = math.hypot(dx, dz)
        ang = math.atan2(dz, dx)
        mx, mz = (x1 + x2) * 0.5, (z1 + z2) * 0.5
        make_box(f"WallBar_Chan_{idx}", (length, 0.016, 0.020), (mx, 0.578, mz), col_r, mats["dark_alu"], rot=(0, -ang, 0), bevel=0.002)
        make_box(f"WallBar_Glow_{idx}", (length - 0.014, 0.005, 0.009), (mx, 0.568, mz), col_r, mats["led_wallbar_wave"], rot=(0, -ang, 0), bevel=0.001)
    for idx, (hx, hz) in enumerate(bar_pts):
        make_cyl(f"WallBar_Hub_{idx}", 0.019, 0.020, (hx, 0.576, hz), col_r, mats["dark_alu"], rot=(math.radians(90), 0, 0), verts=6, bevel=0.002)

    # 5. Sleek Brushed Architectural Vertical Corner Lamp Pillar (refined diffuser, NO blinding wall slab!)
    px, py = 0.43, 0.525
    pw, ph = 0.16, 1.60
    make_box("CornerLamp_Base", (0.21, 0.12, 0.018), (px, py, 0.009), col_r, mats["dark_alu"], bevel=0.0035)
    make_box("CornerLamp_PostL", (0.014, 0.022, ph), (px - pw*0.5, py, ph*0.5 + 0.018), col_r, mats["dark_alu"], bevel=0.002)
    make_box("CornerLamp_PostR", (0.014, 0.022, ph), (px + pw*0.5, py, ph*0.5 + 0.018), col_r, mats["dark_alu"], bevel=0.002)
    make_box("CornerLamp_Top", (pw + 0.014, 0.022, 0.014), (px, py, ph + 0.018), col_r, mats["dark_alu"], bevel=0.002)
    # Recessed frosted milky acrylic LED strips (thin 7mm channels)
    make_box("CornerLamp_LED_L", (0.007, 0.006, ph - 0.024), (px - pw*0.5, py - 0.011, ph*0.5 + 0.018), col_r, mats["led_lamp"], bevel=0.001)
    make_box("CornerLamp_LED_R", (0.007, 0.006, ph - 0.024), (px + pw*0.5, py - 0.011, ph*0.5 + 0.018), col_r, mats["led_lamp"], bevel=0.001)
    make_box("CornerLamp_LED_T", (pw - 0.004, 0.006, 0.007), (px, py - 0.011, ph + 0.018), col_r, mats["led_lamp"], bevel=0.001)
    # Studio headphones hanging on upper pillar bar
    make_cyl("CornerLamp_HeadphoneCupL", 0.042, 0.030, (px - 0.018, py - 0.005, 1.43), col_r, mats["dark_alu"], rot=(0, math.radians(90), 0), verts=28, bevel=0.005)
    make_cyl("CornerLamp_HeadphoneCupR", 0.042, 0.030, (px + 0.018, py - 0.005, 1.43), col_r, mats["dark_alu"], rot=(0, math.radians(90), 0), verts=28, bevel=0.005)
    make_ring_mesh("CornerLamp_Headband", 0.070, 0.060, 0.022, (px, py - 0.005, 1.48), col_r, mats["leather_dark"], rot=(math.radians(90), 0, 0), segs=28)

    # 6. Floating Walnut Shelf + Poly Haven CC0 Potted Succulent + Poly Haven CC0 21K-Vert Studio Camera!
    shelf_z = 1.46
    make_box("Wall_Shelf", (0.21, 0.84, 0.036), (1.21, 0.05, shelf_z), col_r, mats["walnut_desk"], bevel=0.004, uv_box=True)
    make_box("Wall_Shelf_LED", (0.010, 0.80, 0.005), (1.29, 0.05, shelf_z - 0.019), col_r, mats["led_soft"], bevel=0.001)
    plant_objs = [o for o in bpy.data.objects if o.name.startswith("potted_plant_04_") and "ground" not in o.name]
    if plant_objs:
        pp = bpy.data.objects.new("Prop_PottedPlant", None)
        pp.location = Vector((1.20, 0.34, shelf_z + 0.018))
        pp.scale = Vector((0.68, 0.68, 0.68))
        link_obj(pp, col_r)
        for po in plant_objs:
            po.parent = pp
            link_obj(po, col_r)
    cam_objs = [o for o in bpy.data.objects if o.name.startswith("Camera_01")]
    if cam_objs:
        cp = bpy.data.objects.new("Prop_VintageCamera", None)
        cp.location = Vector((1.20, 0.16, shelf_z + 0.018))
        cp.rotation_euler = Euler((0, 0, math.radians(-125)), "XYZ")
        cp.scale = Vector((0.95, 0.95, 0.95))
        link_obj(cp, col_r)
        for co in cam_objs:
            co.parent = cp
            link_obj(co, col_r)
    make_box("Shelf_ArtFrame", (0.016, 0.24, 0.30), (1.29, -0.22, shelf_z + 0.168), col_r, mats["dark_alu"], rot=(0, math.radians(-5), 0), bevel=0.003)

    # 7. Hero Walnut Desk Slab (top dead-flush at Z=0.750)
    make_box("Desk_Top", (2.18, 0.88, 0.038), (0.02, 0.08, 0.731), col_d, mats["walnut_desk"], bevel=0.004, segments=3, uv_box=True)
    for lx in (-0.96, 1.00):
        make_box(f"Desk_LegFront_{lx:.1f}", (0.055, 0.055, 0.712), (lx, -0.26, 0.356), col_d, mats["dark_alu"], bevel=0.004)
        make_box(f"Desk_LegRear_{lx:.1f}", (0.055, 0.055, 0.712), (lx, 0.42, 0.356), col_d, mats["dark_alu"], bevel=0.004)
        make_box(f"Desk_FootBar_{lx:.1f}", (0.055, 0.74, 0.024), (lx, 0.08, 0.012), col_d, mats["dark_alu"], bevel=0.004)
        make_box(f"Desk_TopBar_{lx:.1f}", (0.055, 0.74, 0.036), (lx, 0.08, 0.694), col_d, mats["dark_alu"], bevel=0.004)
    make_box("Desk_Crossbeam", (1.92, 0.045, 0.045), (0.02, 0.34, 0.680), col_d, mats["dark_alu"], bevel=0.003)

    # Rear Desk Glowing LED Strip (animated traveling subtle wave!)
    make_box("Desk_RearLED_Chan", (2.14, 0.016, 0.016), (0.02, 0.528, 0.731), col_d, mats["dark_alu"], bevel=0.002)
    make_box("Desk_RearLED_Glow", (2.12, 0.010, 0.012), (0.02, 0.538, 0.731), col_d, mats["led_deskstrip_wave"], bevel=0.0015)

    # Deep Charcoal Carbon-Weave XL Stitched Desk Mat (top dead-flush Z=0.754)
    make_box("Desk_Mat", (0.96, 0.44, 0.004), (-0.12, -0.10, 0.752), col_d, mats["desk_mat"], bevel=0.0015)

    # Subtle Volumetric Dark-Room Atmospheric Air Box (gives real Sony FX3 optical light scatter!)
    vol = make_box("Room_AtmoVolume", (4.0, 3.3, 2.6), (-0.4, -1.0, 1.32), col_r, mats["atmo_volume"], bevel=0)
    vol.display_type = "WIRE"

# ---------- REALISTIC PHYSICALLY MOTIVATED LIGHTING ----------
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
    # Physically motivated practical lights ONLY — ZERO flat CG flood fill!
    add_area("Light_DeskWallWash", (0.0, 0.51, 0.78), (156, 0, 0), 34.0, c_red, 1.95, 0.06, spread_deg=115)
    add_area("Light_FloorBounce", (0.05, 0.28, 0.68), (0, 0, 0), 18.0, c_red, 1.70, 0.28, spread_deg=125)
    add_area("Light_CornerPillar", (0.43, 0.48, 0.92), (90, 0, -24), 15.0, c_red, 0.14, 1.40, spread_deg=120)
    # Asymmetric BenQ ScreenBar beam (soft warm highlight on keyboard keys, ZERO screen wash, ZERO bright grey deskmat!)
    add_area("Light_MonitorTask", (-0.20, 0.02, 1.23), (-24, 0, 0), 7.5, (1.0, 0.91, 0.84), 0.38, 0.035, spread_deg=42)
    # Ultra-subtle cool overhead cinema rim so black anodized chamfers catch hairline specular edges
    add_area("Light_CoolFill", (-0.65, -1.25, 2.25), (38, 0, -24), 5.0, (0.55, 0.68, 1.0), 1.8, 1.2, spread_deg=140)
    add_area("Light_ShelfGlow", (1.20, 0.05, 1.42), (0, 0, 0), 6.5, c_red, 0.14, 0.74, spread_deg=115)
    return lights

# ---------- CAMERAS (INCLUDING CAM_00 EXACT SIDE-BY-SIDE PHOTO BENCHMARK + ALL 9 REEL ANGLES!) ----------
CAMERA_SPECS = [
    # Benchmark angle matching media_1798736532428_65b19893.jpg (3/4 blue hero of the PC tower!)
    ("CAM_00_PhotoMatchPC",  ( 0.05, -0.34, 1.040), ( 0.63, 0.14, 0.975), 35.0, 2.8,  0.0, "blue",    "mon_compare_blue.png"),
    # All 9 Beat-Synced Reel Angles:
    ("CAM_01_FrontHook",     (-0.20, -1.16, 1.035), (-0.20, 0.24, 1.020), 34.0, 5.6,  0.0, "crimson", "mon_hero_active.png"),
    ("CAM_02_PreDropBreath", (-0.18, -1.36, 1.030), (-0.14, 0.24, 1.005), 28.0, 4.5,  0.0, "crimson", "mon_hero_final.png"),
    ("CAM_03_Hero34Sweep",   (-0.56, -1.48, 1.110), ( 0.08, 0.20, 0.985), 22.0, 4.0,  0.0, "crimson", "mon_work.png"),
    ("CAM_04_LowKeyboard",   (-0.62, -0.58, 0.870), ( 0.00, 0.22, 1.010), 21.0, 2.4, -2.2, "crimson", "mon_work.png"),
    ("CAM_05_RightPastPC",   ( 0.48, -1.04, 1.060), ( 0.10, 0.18, 0.995), 21.0, 4.0,  0.0, "crimson", "mon_proof.png"),
    ("CAM_06_TowerMacro",    ( 0.06, -0.26, 1.010), ( 0.63, 0.14, 0.980), 34.0, 2.4,  1.0, "crimson", "mon_proof.png"),
    ("CAM_07A_BlueFlipWide", (-0.82, -1.58, 1.300), ( 0.08, 0.18, 0.960), 21.0, 4.5,  0.0, "blue",    "mon_compare_blue.png"),
    ("CAM_07B_CrimsonSlam",  (-0.58, -0.98, 1.035), (-0.14, 0.24, 1.025), 26.0, 3.2,  2.8, "crimson", "mon_compare_crimson.png"),
    ("CAM_08_WideFinale",    ( 0.02, -1.62, 1.080), ( 0.06, 0.20, 0.985), 22.0, 5.6,  0.0, "crimson", "mon_hero_final.png"),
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
    rgb, hot, soft, lcol = cfg["rgb"], cfg["hot"], cfg["soft"], cfg["light"]

    # Simple emissives (use pure saturated rgb so AgX keeps deep jewel-like color instead of white clipping!)
    for m_key, col_val in (
        ("led_accent", rgb), ("led_thin", rgb), ("led_soft", soft),
        ("led_lamp", rgb), ("key_glow", rgb),
        ("led_gpu_core", rgb), ("led_inf_core", hot), ("led_inf_dim", rgb),
    ):
        bsdf = mats[m_key].node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Emission Color"].default_value = (*col_val, 1.0)
            bsdf.inputs["Base Color"].default_value = (*col_val, 1.0)

    # Procedural wave & radial gradient shaders
    for m_key in ("strimer_wave", "gpu_blade_radial", "ram_grad", "led_wallbar_wave", "led_deskstrip_wave"):
        nt = mats[m_key].node_tree
        n_acc = nt.nodes.get("AccentRGB")
        n_hot = nt.nodes.get("HotRGB")
        n_ph = nt.nodes.get("WavePhase")
        if n_acc:
            n_acc.outputs[0].default_value = (*rgb, 1.0)
        if n_hot:
            n_hot.outputs[0].default_value = (*hot, 1.0)
        if n_ph:
            n_ph.outputs[0].default_value = wave_phase

    # Backlit keyboard legends tint
    kb_acc = mats["keycap_legend"].node_tree.nodes.get("AccentRGB")
    if kb_acc:
        kb_acc.outputs[0].default_value = (min(1.0, rgb[0]*0.6 + 0.4), min(1.0, rgb[1]*0.6 + 0.4), min(1.0, rgb[2]*0.6 + 0.4), 1.0)

    for lname in ("Light_DeskWallWash", "Light_FloorBounce", "Light_CornerPillar", "Light_ShelfGlow"):
        if lname in lights:
            lights[lname].data.color = lcol

    for m_key, fname in (("oled", mon_tex_name), ("aio_lcd", cfg["aio"]), ("minibar", cfg["minibar"])):
        tex_node = mats[m_key].node_tree.nodes.get("ScreenTex")
        if tex_node:
            fp = os.path.join(TEX_DIR, fname)
            img = bpy.data.images.load(fp, check_existing=True)
            img.colorspace_settings.name = "sRGB"
            tex_node.image = img

# ---------- SONY FX3 OPTICAL COMPOSITOR (HALATION + CHROMATIC ABERRATION + 35MM SENSOR GRAIN) ----------
def setup_fx3_compositor(scene):
    try:
        ng = bpy.data.node_groups.new("V2_FX3_Optics", "CompositorNodeTree")
        ng.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        rl = ng.nodes.new("CompositorNodeRLayers")

        # 1. Subtle Optical Fog Glow Halation (physical lens bloom on LEDs only!)
        gl = ng.nodes.new("CompositorNodeGlare")
        for k, val in (("Type", "Fog Glow"), ("Quality", "High"), ("Threshold", 2.0), ("Strength", 0.14), ("Size", 0.56)):
            if k in gl.inputs:
                gl.inputs[k].default_value = val

        # 2. Subtle Real Cinema Lens Distortion + Edge Chromatic Aberration (Dispersion)
        ld = ng.nodes.new("CompositorNodeLensdist")
        ld.inputs["Distortion"].default_value = -0.004
        ld.inputs["Dispersion"].default_value = 0.0045
        ld.inputs["Fit"].default_value = True

        # 3. Subtle Fine ISO-800 Camera Sensor Grain (eliminates sterile denoiser plastic look!)
        ns = ng.nodes.new("ShaderNodeTexNoise")
        ns.inputs["Scale"].default_value = 1400.0
        ns.inputs["Detail"].default_value = 2.0
        mix_g = ng.nodes.new("ShaderNodeMix")
        mix_g.data_type = "RGBA"
        mix_g.blend_type = "OVERLAY"
        mix_g.inputs["Factor"].default_value = 0.026

        out = ng.nodes.new("NodeGroupOutput")
        ng.links.new(rl.outputs["Image"], gl.inputs["Image"])
        ng.links.new(gl.outputs["Image"], ld.inputs["Image"])
        ng.links.new(ld.outputs["Image"], mix_g.inputs[6])
        ng.links.new(ns.outputs["Fac"], mix_g.inputs[7])
        ng.links.new(mix_g.outputs[2], out.inputs["Image"])
        scene.compositing_node_group = ng
        print("Compositor FX3 Optics configured (Fog Glow + Lens Dispersion + ISO Grain).", flush=True)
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
            bg.inputs["Strength"].default_value = 0.028

    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        sc.view_settings.look = "None"
    sc.view_settings.exposure = 0.12

    setup_fx3_compositor(sc)

    # Volumetric dark-room atmosphere shader (subtle physical air scatter!)
    m_vol = bpy.data.materials.new("Room_AtmoVolume")
    ntv = m_vol.node_tree; ntv.nodes.clear()
    ov = ntv.nodes.new("ShaderNodeOutputMaterial")
    pv = ntv.nodes.new("ShaderNodeVolumePrincipled")
    pv.inputs["Color"].default_value = (0.85, 0.88, 0.95, 1.0)
    pv.inputs["Density"].default_value = 0.0018
    pv.inputs["Anisotropy"].default_value = 0.42
    ntv.links.new(pv.outputs["Volume"], ov.inputs["Volume"])

    c_red = ACCENTS["crimson"]["rgb"]
    c_hot = ACCENTS["crimson"]["hot"]
    c_soft = ACCENTS["crimson"]["soft"]

    mats = {
        "wood_floor": load_polyhaven_pbr_from_disk("wood_floor", "WoodFloor_2K", dark_mult=0.22, rough_mult=0.52, uv_scale=(2.2, 2.2, 1.0), coat=0.52, coat_rough=0.14, normal_str=1.0),
        "walnut_desk": load_polyhaven_pbr_from_disk("black_walnut_veneer_02", "WalnutDesk_2K", dark_mult=0.20, rough_mult=0.58, uv_scale=(1.6, 1.6, 1.0), coat=0.22, coat_rough=0.16, normal_str=0.85),
        "leather_dark": load_polyhaven_pbr_from_disk("fabric_leather_02", "LeatherDark_2K", dark_mult=0.10, rough_mult=0.80, uv_scale=(3.5, 3.5, 1.0), coat=0.08, coat_rough=0.30, normal_str=0.9),
        "leather_stealth": make_pbr_mat("Leather_Stealth", (0.025, 0.026, 0.032), metallic=0.04, rough_lo=0.36, rough_hi=0.48, noise_scale=70.0, bump_str=0.08),
        "wall_matte": make_pbr_mat("Wall_MatteDark", (0.015, 0.016, 0.021), metallic=0.0, rough_lo=0.78, rough_hi=0.90, noise_scale=24.0, bump_str=0.05),
        "felt_black": make_pbr_mat("Acoustic_Felt", (0.010, 0.010, 0.014), metallic=0.0, rough_lo=0.90, rough_hi=0.97, noise_scale=110.0, bump_str=0.12),
        "dark_alu": make_pbr_mat("Dark_Anodized_Alu", (0.016, 0.018, 0.023), metallic=0.84, rough_lo=0.18, rough_hi=0.30, noise_scale=75.0, bump_str=0.025, coat=0.18),
        "dark_pbt": make_pbr_mat("Matte_Black_PBT", (0.014, 0.015, 0.019), metallic=0.06, rough_lo=0.34, rough_hi=0.46, noise_scale=140.0, bump_str=0.045),
        "blade_matte_black": make_pbr_mat("FanBlade_MatteBlack", (0.012, 0.013, 0.017), metallic=0.08, rough_lo=0.26, rough_hi=0.38, noise_scale=110.0, bump_str=0.03, coat=0.12),
        "gunmetal": make_pbr_mat("Gunmetal_Steel", (0.040, 0.043, 0.052), metallic=0.88, rough_lo=0.18, rough_hi=0.30, noise_scale=85.0, bump_str=0.03),
        "heatsink_metal": make_pbr_mat("Heatsink_Aluminum", (0.085, 0.090, 0.105), metallic=0.94, rough_lo=0.24, rough_hi=0.38, noise_scale=220.0, bump_str=0.14),
        "brushed_metal": make_pbr_mat("Brushed_Alloy", (0.24, 0.26, 0.30), metallic=0.96, rough_lo=0.15, rough_hi=0.26, noise_scale=140.0, bump_str=0.035),
        "chrome_dark": make_pbr_mat("Dark_Chrome", (0.48, 0.50, 0.55), metallic=0.98, rough_lo=0.05, rough_hi=0.12, noise_scale=100.0, bump_str=0.01),
        "pcb_dark": make_pbr_mat("PCB_MatteBlack", (0.012, 0.013, 0.017), metallic=0.18, rough_lo=0.30, rough_hi=0.46, noise_scale=180.0, bump_str=0.06),
        "rubber_matte": make_pbr_mat("Rubber_Grommet", (0.014, 0.014, 0.016), metallic=0.0, rough_lo=0.72, rough_hi=0.86, noise_scale=130.0, bump_str=0.06),
        "desk_mat": make_pbr_mat("DeskMat_Carbon", (0.009, 0.010, 0.013), metallic=0.0, rough_lo=0.84, rough_hi=0.94, noise_scale=280.0, bump_str=0.10),
        "kevlar_cone": make_pbr_mat("Speaker_Kevlar", (0.032, 0.030, 0.028), metallic=0.10, rough_lo=0.42, rough_hi=0.58, noise_scale=260.0, bump_str=0.14),
        "ceramic_matte": make_pbr_mat("Ceramic_MatteBlack", (0.018, 0.018, 0.022), metallic=0.0, rough_lo=0.24, rough_hi=0.36, noise_scale=60.0, bump_str=0.02, coat=0.35),
        "braided_black": make_pbr_mat("Braided_Black", (0.016, 0.017, 0.021), metallic=0.0, rough_lo=0.68, rough_hi=0.84, noise_scale=240.0, bump_str=0.16),
        "braided_silver": make_pbr_mat("Braided_Silver", (0.36, 0.39, 0.44), metallic=0.55, rough_lo=0.34, rough_hi=0.48, noise_scale=280.0, bump_str=0.18),
        "glass": make_tempered_glass_mat("Tempered_Glass"),
        "inf_glass": make_infinity_lens_mat("Infinity_Mirror_Glass"),
        "oled": make_screen_mat("Mat_OLED_Monitor", "mon_hero_active.png", emission_strength=2.9, coat=0.25, rough=0.045),
        "minibar": make_screen_mat("Mat_MiniBar_Screen", "minibar_crimson.png", emission_strength=2.1, coat=0.28, rough=0.05),
        "aio_lcd": make_screen_mat("Mat_AIO_LCD", "aio_panorama_crimson.png", emission_strength=3.0, coat=0.85, rough=0.025),
        "keycap_legend": make_keycap_legend_mat("Mat_Keycap_Legends", c_red),
        "gpu_blade_radial": make_gpu_radial_blade_mat("Mat_GPU_RadialBlades", c_red, c_hot),
        "strimer_wave": make_strimer_wave_mat("Mat_StrimerWave", c_red, c_hot, phase=0.26),
        "ram_grad": make_ram_gradient_mat("Mat_RAM_Gradient", c_red, c_hot),
        "led_wallbar_wave": make_wave_strip_mat("LED_WallBarWave", c_red, c_hot, base_str=3.8, peak_str=8.2, freq=0.9, phase=0.15),
        "led_deskstrip_wave": make_wave_strip_mat("LED_DeskStripWave", c_red, c_hot, base_str=4.5, peak_str=9.5, freq=0.6, phase=0.35),
        "led_accent": make_emissive_mat("LED_Accent", c_red, strength=5.0),
        "led_thin": make_emissive_mat("LED_ThinStrip", c_red, strength=4.6),
        "led_soft": make_emissive_mat("LED_Soft", c_soft, strength=3.5),
        "led_lamp": make_emissive_mat("LED_CornerLamp", c_red, strength=6.8),
        "led_task": make_emissive_mat("LED_TaskWarm", (1.0, 0.93, 0.85), strength=6.5),
        "led_gpu_core": make_emissive_mat("LED_GPU_HubCore", c_red, strength=4.2),
        "led_inf_core": make_emissive_mat("LED_Inf_Core", c_hot, strength=6.0),
        "led_inf_dim": make_emissive_mat("LED_Inf_Dim", c_red, strength=2.2),
        "key_glow": make_emissive_mat("LED_KeyPlate", c_red, strength=4.2),
        "atmo_volume": m_vol,
    }

    build_room_and_desk(mats)
    build_curved_monitor(-0.20, 0.24, 1.045, mats)
    build_pc_tower((0.64, 0.14, 0.750), 22.0, mats)
    build_peripherals(mats)
    build_chair((0.98, -1.32, 0.0), 146.0, mats)
    lights = build_lights()
    cams = build_cameras()

    sc.camera = cams["CAM_03_Hero34Sweep"]
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    print(f"Photoreal scene built & saved to {OUT_BLEND} in {time.time()-t0:.1f}s", flush=True)

    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--photo-check" in argv or "--fast-pass" in argv or "--render-previews" in argv:
        sc.render.image_settings.file_format = "PNG"
        if "--photo-check" in argv:
            # Fast high-detail inspection of the PC side-by-side match + macro + 3/4 room + keyboard!
            subset = {"CAM_00_PhotoMatchPC", "CAM_06_TowerMacro", "CAM_03_Hero34Sweep", "CAM_04_LowKeyboard", "CAM_01_FrontHook", "CAM_07A_BlueFlipWide"}
            specs = [s for s in CAMERA_SPECS if s[0] in subset]
            for name, _loc, _tgt, _lens, _fstop, _roll, accent, mon_tex in specs:
                set_theme_and_screen(mats, lights, accent, mon_tex, wave_phase=0.28)
                sc.camera = cams[name]
                if name == "CAM_00_PhotoMatchPC":
                    sc.render.resolution_x, sc.render.resolution_y = 900, 900
                    sc.cycles.samples = 48
                else:
                    sc.render.resolution_x, sc.render.resolution_y = 648, 1152
                    sc.cycles.samples = 32
                out_png = os.path.join(PREV_DIR, f"{name}.png")
                sc.render.filepath = out_png
                tr = time.time()
                bpy.ops.render.render(write_still=True)
                print(f"RENDERED {name} ({sc.render.resolution_x}x{sc.render.resolution_y} @ {sc.cycles.samples}s) in {time.time()-tr:.1f}s", flush=True)
        else:
            fast = "--fast-pass" in argv
            hero_set = {"CAM_00_PhotoMatchPC", "CAM_01_FrontHook", "CAM_03_Hero34Sweep", "CAM_06_TowerMacro", "CAM_07A_BlueFlipWide"}
            for name, _loc, _tgt, _lens, _fstop, _roll, accent, mon_tex in CAMERA_SPECS:
                set_theme_and_screen(mats, lights, accent, mon_tex, wave_phase=0.28)
                sc.camera = cams[name]
                if name == "CAM_00_PhotoMatchPC":
                    sc.render.resolution_x, sc.render.resolution_y = 1080, 1080
                    sc.cycles.samples = 64
                elif fast:
                    sc.render.resolution_x, sc.render.resolution_y = 540, 960
                    sc.cycles.samples = 28
                elif name in hero_set:
                    sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
                    sc.cycles.samples = 64
                else:
                    sc.render.resolution_x, sc.render.resolution_y = 720, 1280
                    sc.cycles.samples = 44
                out_png = os.path.join(PREV_DIR, f"{name}.png")
                sc.render.filepath = out_png
                tr = time.time()
                bpy.ops.render.render(write_still=True)
                print(f"RENDERED {name} ({sc.render.resolution_x}x{sc.render.resolution_y} @ {sc.cycles.samples}s) in {time.time()-tr:.1f}s", flush=True)

if __name__ == "__main__":
    main()
