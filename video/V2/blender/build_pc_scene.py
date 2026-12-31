# video/V2/blender/build_pc_scene.py
# Studio-grade, hard-surface dark-crimson PC battlestation & 9 beat-synced cameras for V2 Reel.
# Built for Blender 5.2.3 LTS (Cycles OPTIX/CUDA + AgX + Poly Haven CC0 2K PBR assets).
import bpy
import bmesh
import math
import os
import sys
import json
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
        "rgb": (1.0, 0.018, 0.012),
        "soft": (1.0, 0.045, 0.025),
        "light": (1.0, 0.035, 0.022),
        "aio": "aio_lcd_crimson.png",
        "minibar": "minibar_crimson.png",
    },
    "blue": {
        "rgb": (0.015, 0.28, 1.0),
        "soft": (0.08, 0.48, 1.0),
        "light": (0.04, 0.34, 1.0),
        "aio": "aio_lcd_blue.png",
        "minibar": "minibar_blue.png",
    },
}

# ---------- COLLECTION & MESH HELPERS ----------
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

def add_bevel(obj, width=0.003, segments=2, angle_deg=32.0):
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

def make_box(name, size, loc, col, mat=None, rot=(0, 0, 0), bevel=0.003, segments=2, parent=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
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

def make_cyl(name, r, depth, loc, col, mat=None, rot=(0, 0, 0), verts=36, bevel=0.002, parent=None):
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

def make_curve_tube(name, pts, radius, col, mat, parent=None, bevel_res=6):
    cd = bpy.data.curves.new(name, type="CURVE")
    cd.dimensions = "3D"
    cd.resolution_u = 20
    cd.bevel_depth = radius
    cd.bevel_resolution = bevel_res
    cd.use_fill_caps = True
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

# ---------- MATERIALS ----------
def make_pbr_mat(name, base_color, metallic=0.0, rough_lo=0.25, rough_hi=0.38, noise_scale=35.0, bump_str=0.05, coat=0.0):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = noise_scale
    ns.inputs["Detail"].default_value = 6.0
    ns.inputs["Roughness"].default_value = 0.62
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.28
    mr.inputs["From Max"].default_value = 0.72
    mr.inputs["To Min"].default_value = rough_lo
    mr.inputs["To Max"].default_value = rough_hi
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
    if bump_str > 0:
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump_str
        bp.inputs["Distance"].default_value = 0.0015
        nt.links.new(ns.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m

def make_emissive_mat(name, rgb, strength=12.0, rough=0.18):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Emission Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Emission Strength"].default_value = strength
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m

def make_tempered_glass_mat(name):
    # Physically based tinted tempered glass with Cycles Light-Path shadow bypass
    # so PC internals stay razor-sharp & noise-free while keeping authentic specular glass reflection.
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (0.94, 0.96, 0.97, 1.0)
    glass = nt.nodes.new("ShaderNodeBsdfPrincipled")
    glass.inputs["Base Color"].default_value = (0.78, 0.82, 0.85, 1.0)
    glass.inputs["Transmission Weight"].default_value = 0.96
    glass.inputs["IOR"].default_value = 1.52
    glass.inputs["Alpha"].default_value = 1.0
    # Subtle micro dust/smudge roughness breakup
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 28.0
    ns.inputs["Detail"].default_value = 5.0
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.35
    mr.inputs["From Max"].default_value = 0.72
    mr.inputs["To Min"].default_value = 0.012
    mr.inputs["To Max"].default_value = 0.055
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], glass.inputs["Roughness"])
    # Mix: camera/glossy rays see real glass, shadow rays pass cleanly through
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"])
    nt.links.new(glass.outputs["BSDF"], mix.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return m

def make_screen_mat(name, img_filename, emission_strength=2.9, coat=0.25, rough=0.05):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.003, 0.003, 0.004, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.22
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.04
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

def tune_polyhaven_mat(mat_name, dark_mult=0.45, rough_mult=0.75, scale=(2.5, 2.5, 1.0)):
    mat = bpy.data.materials.get(mat_name)
    if not mat or not mat.node_tree:
        return None
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return mat
    # Scale UV mapping if Mapping node exists
    for n in nt.nodes:
        if n.type == "MAPPING":
            n.inputs["Scale"].default_value = scale
    # Darken albedo to moody studio tone without breaking PBR texture detail
    if bsdf.inputs["Base Color"].is_linked:
        src = bsdf.inputs["Base Color"].links[0].from_socket
        nt.links.remove(bsdf.inputs["Base Color"].links[0])
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.inputs["Value"].default_value = dark_mult
        hsv.inputs["Saturation"].default_value = 0.88
        nt.links.new(src, hsv.inputs["Color"])
        nt.links.new(hsv.outputs["Color"], bsdf.inputs["Base Color"])
    # Tune glossiness for rich crimson light reflections
    if bsdf.inputs["Roughness"].is_linked:
        src_r = bsdf.inputs["Roughness"].links[0].from_socket
        nt.links.remove(bsdf.inputs["Roughness"].links[0])
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = rough_mult
        mul.use_clamp = True
        nt.links.new(src_r, mul.inputs[0])
        nt.links.new(mul.outputs["Value"], bsdf.inputs["Roughness"])
    return mat

# ---------- BUILD CURVED SCREEN GEOMETRY ----------
def build_curved_monitor(center_x, center_y, center_z, mats):
    col = "Col_Monitor"
    piv = bpy.data.objects.new("Monitor_Root", None)
    piv.location = Vector((center_x, center_y, center_z))
    link_obj(piv, col)

    W, H = 0.720, 0.405  # 32.6" 16:9 OLED
    R = 1.65             # 1650R gentle cinema curve
    segs_x = 48

    # 1. Curved OLED glass panel with exact 0..1 UVs facing -Y
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    v_bot, v_top = [], []
    for i in range(segs_x + 1):
        u = i / segs_x
        x_flat = (u - 0.5) * W
        theta = x_flat / R
        x = R * math.sin(theta)
        y = R * (1.0 - math.cos(theta))  # curves forward toward viewer (-Y) at edges? Wait: viewer is at -Y!
        # Curve edges TOWARD viewer (-Y) so monitor wraps gently around user:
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
    # Ensure normals face -Y (toward viewer)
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

    # 2. Curved metallic bezel + rear shell (thick curved body slightly behind screen)
    bm2 = bmesh.new()
    bw_l, bw_r, bw_t, bw_b = 0.007, 0.007, 0.007, 0.015
    W2 = W + bw_l + bw_r
    H2 = H + bw_t + bw_b
    z_off = (bw_t - bw_b) * 0.5
    depth = 0.022
    front_b, front_t, back_b, back_t = [], [], [], []
    for i in range(segs_x + 1):
        u = i / segs_x
        x_flat = (u - 0.5) * W2
        theta = x_flat / R
        x = R * math.sin(theta)
        y_f = -R * (1.0 - math.cos(theta)) + 0.0025  # 2.5mm behind OLED front glass
        y_b = y_f + depth + 0.016 * math.cos(math.pi * (u - 0.5))  # sculpted thicker center spine!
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
    add_bevel(body, width=0.0025, segments=2)

    # Chin micro-accent power LED
    make_box("Monitor_PowerLED", (0.014, 0.003, 0.0025), (0.0, 0.001, -H * 0.5 - 0.008), col, mats["led_accent"], bevel=0.0005, parent=piv)

    # Rear ambient LED halo strip on back of monitor
    make_ring_mesh("Monitor_RearHalo", 0.145, 0.132, 0.008, (0.0, 0.042, 0.0), col, mats["led_soft"], rot=(math.radians(90), 0, 0), segs=40, parent=piv)

    # Heavy-duty Articulated Desk-Clamp Monitor Arm (anchored to desk Z=0.750, Y=+0.50 -> world relative to piv)
    desk_z_rel = 0.750 - center_z
    arm_y_rel = 0.49 - center_y
    make_box("Monitor_VESA", (0.115, 0.018, 0.115), (0.0, 0.046, 0.0), col, mats["gunmetal"], bevel=0.003, parent=piv)
    make_cyl("Monitor_Arm_Post", 0.022, abs(desk_z_rel) + 0.05, (0.0, arm_y_rel, desk_z_rel * 0.5 + 0.02), col, mats["dark_alu"], parent=piv)
    make_box("Monitor_Arm_Clamp", (0.095, 0.095, 0.030), (0.0, arm_y_rel, desk_z_rel + 0.015), col, mats["gunmetal"], bevel=0.004, parent=piv)
    make_curve_tube(
        "Monitor_Arm_Link",
        [(0.0, arm_y_rel, 0.02), (0.0, (arm_y_rel + 0.05) * 0.5, 0.04), (0.0, 0.052, 0.0)],
        0.017, col, mats["dark_alu"], parent=piv
    )

    # Top Monitor Light Bar (snow.techzone signature!)
    lb_z = H * 0.5 + 0.024
    make_cyl("Monitor_LightBar_Tube", 0.012, 0.44, (0.0, -0.018, lb_z), col, mats["dark_alu"], rot=(0, math.radians(90), 0), verts=28, bevel=0.002, parent=piv)
    make_box("Monitor_LightBar_Clamp", (0.055, 0.052, 0.024), (0.0, 0.012, lb_z - 0.004), col, mats["gunmetal"], bevel=0.003, parent=piv)
    make_box("Monitor_LightBar_Diffuser", (0.41, 0.008, 0.003), (0.0, -0.020, lb_z - 0.011), col, mats["led_task"], bevel=0.0005, parent=piv)

    # Slim Secondary Mini Bar Display right beneath main monitor (snow.techzone detail!)
    mb_piv = bpy.data.objects.new("MiniBar_Root", None)
    mb_piv.location = Vector((center_x, 0.145, 0.796))
    mb_piv.rotation_euler = Euler((math.radians(-24), 0, 0), "XYZ")
    link_obj(mb_piv, col)
    make_box("MiniBar_Body", (0.392, 0.014, 0.095), (0, 0.007, 0), col, mats["dark_alu"], bevel=0.003, parent=mb_piv)
    # Screen quad facing -Y with exact 0..1 UV
    bm3 = bmesh.new()
    uv3 = bm3.loops.layers.uv.new("UVMap")
    mw, mh = 0.376, 0.083
    v0 = bm3.verts.new((-mw/2, -0.0008, -mh/2))
    v1 = bm3.verts.new((+mw/2, -0.0008, -mh/2))
    v2 = bm3.verts.new((+mw/2, -0.0008, +mh/2))
    v3 = bm3.verts.new((-mw/2, -0.0008, +mh/2))
    f3 = bm3.faces.new((v0, v1, v2, v3))
    f3.loops[0][uv3].uv = (0, 0)
    f3.loops[1][uv3].uv = (1, 0)
    f3.loops[2][uv3].uv = (1, 1)
    f3.loops[3][uv3].uv = (0, 1)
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
    # Kickstand resting on desk mat
    make_box("MiniBar_Stand", (0.18, 0.045, 0.008), (center_x, 0.175, 0.758), col, mats["gunmetal"], bevel=0.002)

    return piv

# ---------- BUILD HIGH-DETAIL FAN HELPER ----------
def build_rgb_fan(name, loc, rot, radius, col, mats, parent):
    # Lian Li infinity-mirror style chamfered square RGB fan (120mm standard = radius 0.058)
    fp = bpy.data.objects.new(name, None)
    fp.location = Vector(loc)
    fp.rotation_euler = Euler(rot, "XYZ")
    fp.parent = parent
    link_obj(fp, col)

    sz = radius * 2.04
    thick = 0.025
    # Outer housing frame (4 perimeter rails so the fan has a real open bore!)
    rail = 0.011
    make_box(f"{name}_Top", (sz, rail, thick), (0, sz*0.5 - rail*0.5, 0), col, mats["dark_alu"], bevel=0.002, parent=fp)
    make_box(f"{name}_Bot", (sz, rail, thick), (0, -sz*0.5 + rail*0.5, 0), col, mats["dark_alu"], bevel=0.002, parent=fp)
    make_box(f"{name}_L", (rail, sz - 2*rail, thick), (-sz*0.5 + rail*0.5, 0, 0), col, mats["dark_alu"], bevel=0.002, parent=fp)
    make_box(f"{name}_R", (rail, sz - 2*rail, thick), (sz*0.5 - rail*0.5, 0, 0), col, mats["dark_alu"], bevel=0.002, parent=fp)
    # Inner glowing LED halo ring
    make_ring_mesh(f"{name}_GlowRing", radius * 0.94, radius * 0.85, 0.007, (0, 0, thick*0.42), col, mats["fan_glow"], segs=32, parent=fp)
    # Glowing side accent bars (Lian Li infinity edge look)
    make_box(f"{name}_EdgeL", (0.003, sz * 0.72, 0.004), (-sz*0.5 + 0.002, 0, thick*0.46), col, mats["led_accent"], bevel=0.0005, parent=fp)
    make_box(f"{name}_EdgeR", (0.003, sz * 0.72, 0.004), (sz*0.5 - 0.002, 0, thick*0.46), col, mats["led_accent"], bevel=0.0005, parent=fp)
    # Center infinity hub + glowing ring
    make_cyl(f"{name}_Hub", radius * 0.30, 0.018, (0, 0, 0.001), col, mats["gunmetal"], verts=24, bevel=0.002, parent=fp)
    make_ring_mesh(f"{name}_HubLED", radius * 0.27, radius * 0.21, 0.004, (0, 0, 0.010), col, mats["fan_glow"], segs=24, parent=fp)
    # 9 pitched translucent-glow fan blades in one clean mesh
    bm = bmesh.new()
    n_blades = 9
    for k in range(n_blades):
        a0 = 2.0 * math.pi * k / n_blades
        a1 = a0 + 0.42
        r0, r1 = radius * 0.28, radius * 0.84
        v0 = bm.verts.new((math.cos(a0)*r0, math.sin(a0)*r0, -0.005))
        v1 = bm.verts.new((math.cos(a0)*r1, math.sin(a0)*r1, -0.007))
        v2 = bm.verts.new((math.cos(a1)*r1, math.sin(a1)*r1, +0.007))
        v3 = bm.verts.new((math.cos(a1)*r0, math.sin(a1)*r0, +0.005))
        bm.faces.new((v0, v1, v2, v3))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm_m = bpy.data.meshes.new(f"{name}_Blades")
    bm.to_mesh(bm_m)
    bm.free()
    bl = bpy.data.objects.new(f"{name}_Blades", bm_m)
    bl.parent = fp
    bl.data.materials.append(mats["blade_frosted"])
    sol = bl.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = 0.0022
    link_obj(bl, col)
    set_smooth(bl)
    return fp

# ---------- BUILD DUAL-CHAMBER GLASS ATX PC TOWER ----------
def build_pc_tower(world_loc, rot_z_deg, mats):
    col = "Col_PC_Tower"
    root = bpy.data.objects.new("PC_Tower_Root", None)
    root.location = Vector(world_loc)  # Z=0.750 (desk top)
    root.rotation_euler = Euler((0, 0, math.radians(rot_z_deg)), "XYZ")
    link_obj(root, col)

    # Local coordinates:
    # X = width (-0.145 Left glass side .. +0.145 Right cable chamber wall)
    # Y = depth (-0.225 Front glass .. +0.225 Rear I/O panel)
    # Z = height (0.000 desk top .. 0.460 top lid; feet occupy 0.000..0.020)
    W, D, H = 0.290, 0.450, 0.440
    z0 = 0.020  # case bottom above 20mm rubber/chrome feet

    # 1. 4 machined case feet resting flush at Z=0.0
    for fx in (-W*0.38, W*0.38):
        for fy in (-D*0.38, D*0.38):
            make_cyl(f"PC_Foot_{fx:.2f}_{fy:.2f}", 0.022, 0.020, (fx, fy, 0.010), col, mats["chrome"], verts=24, bevel=0.002, parent=root)

    # 2. Structural Dual-Chamber Frame (Bottom plinth, Top lid, Rear wall, Right solid panel, Motherboard divider tray)
    make_box("PC_BottomPlinth", (W, D, 0.026), (0, 0, z0 + 0.013), col, mats["dark_alu"], bevel=0.004, parent=root)
    make_box("PC_TopLid", (W, D, 0.026), (0, 0, z0 + H - 0.013), col, mats["dark_alu"], bevel=0.004, parent=root)
    make_box("PC_RearWall", (W, 0.016, H), (0, D*0.5 - 0.008, z0 + H*0.5), col, mats["dark_alu"], bevel=0.003, parent=root)
    make_box("PC_RightWall", (0.016, D, H), (W*0.5 - 0.008, 0, z0 + H*0.5), col, mats["dark_alu"], bevel=0.003, parent=root)
    # Dual-chamber motherboard tray divider (separates main showcase chamber from PSU/cable rear chamber)
    tray_x = 0.055
    make_box("PC_MB_Tray", (0.010, D - 0.04, H - 0.05), (tray_x, 0.005, z0 + H*0.5), col, mats["gunmetal"], bevel=0.002, parent=root)

    # 3. Thin Perimeter Edge-Lit LED Strips along top & bottom left/front edges (Lian Li O11D EVO RGB!)
    make_box("PC_LED_TopL", (0.005, D - 0.014, 0.005), (-W*0.5 + 0.002, 0, z0 + H - 0.013), col, mats["led_accent"], bevel=0.001, parent=root)
    make_box("PC_LED_TopF", (W - 0.014, 0.005, 0.005), (0, -D*0.5 + 0.002, z0 + H - 0.013), col, mats["led_accent"], bevel=0.001, parent=root)
    make_box("PC_LED_BotL", (0.005, D - 0.014, 0.005), (-W*0.5 + 0.002, 0, z0 + 0.013), col, mats["led_accent"], bevel=0.001, parent=root)
    make_box("PC_LED_BotF", (W - 0.014, 0.005, 0.005), (0, -D*0.5 + 0.002, z0 + 0.013), col, mats["led_accent"], bevel=0.001, parent=root)

    # 4. ATX Motherboard mounted on tray facing -X (toward left glass showcase panel!)
    mb_x = tray_x - 0.010
    mb_y = 0.055
    mb_z = z0 + 0.225
    make_box("PC_Motherboard_PCB", (0.006, 0.244, 0.305), (mb_x, mb_y, mb_z), col, mats["pcb_dark"], bevel=0.001, parent=root)
    # VRM Heatsinks (brushed metallic machined blocks)
    make_box("PC_MB_VRM_Rear", (0.024, 0.044, 0.125), (mb_x - 0.014, mb_y + 0.092, mb_z + 0.058), col, mats["brushed_metal"], bevel=0.003, parent=root)
    make_box("PC_MB_VRM_Top", (0.022, 0.115, 0.032), (mb_x - 0.013, mb_y + 0.010, mb_z + 0.125), col, mats["brushed_metal"], bevel=0.003, parent=root)
    make_box("PC_MB_IO_Glow", (0.003, 0.028, 0.055), (mb_x - 0.027, mb_y + 0.092, mb_z + 0.068), col, mats["led_soft"], bevel=0.0005, parent=root)
    # Chipset & M.2 NVMe armor shields
    make_box("PC_MB_Chipset", (0.014, 0.075, 0.078), (mb_x - 0.010, mb_y - 0.062, mb_z - 0.088), col, mats["gunmetal"], bevel=0.002, parent=root)
    make_box("PC_MB_M2_Shield", (0.010, 0.110, 0.026), (mb_x - 0.008, mb_y + 0.020, mb_z - 0.038), col, mats["brushed_metal"], bevel=0.002, parent=root)

    # 5. 4x RGB DDR5 RAM Modules (vertical right of CPU socket)
    for r_idx in range(4):
        ry = mb_y - 0.052 - r_idx * 0.0125
        make_box(f"PC_RAM_Body_{r_idx}", (0.042, 0.007, 0.132), (mb_x - 0.024, ry, mb_z + 0.035), col, mats["gunmetal"], bevel=0.0015, parent=root)
        make_box(f"PC_RAM_RGB_{r_idx}", (0.007, 0.007, 0.128), (mb_x - 0.046, ry, mb_z + 0.035), col, mats["led_accent"], bevel=0.001, parent=root)

    # 6. CURVED-GLASS PANORAMIC LCD AIO PUMP BLOCK (snow.techzone iconic detail! Faces -X toward glass!)
    aio_x = mb_x - 0.042
    aio_y = mb_y + 0.018
    aio_z = mb_z + 0.042
    make_box("PC_AIO_Housing", (0.064, 0.096, 0.066), (aio_x + 0.010, aio_y, aio_z), col, mats["dark_alu"], bevel=0.006, parent=root)
    # Curved glass screen face wrapping gently on -X face with clean 0..1 UV
    bm_a = bmesh.new()
    uva = bm_a.loops.layers.uv.new("UVMap")
    aw, ah, ar = 0.090, 0.056, 0.16
    asegs = 20
    ab, at = [], []
    for i in range(asegs + 1):
        u = i / asegs
        yf = (u - 0.5) * aw  # left-to-right when viewed from -X: +Y is left, -Y is right! Wait:
        # From -X looking toward +X: left is -Y (front of case), right is +Y (rear of case)!
        # Let's map u=0 at -Y (front/left in viewer frame) to u=1 at +Y (rear/right in viewer frame) so text reads LEFT-TO-RIGHT!
        y_pos = aio_y + (u - 0.5) * aw
        th = (u - 0.5) * aw / ar
        x_pos = aio_x - 0.025 + ar * (1.0 - math.cos(th)) * 0.45
        ab.append(bm_a.verts.new((x_pos, y_pos, aio_z - ah * 0.5)))
        at.append(bm_a.verts.new((x_pos, y_pos, aio_z + ah * 0.5)))
    for i in range(asegs):
        f = bm_a.faces.new((ab[i], ab[i + 1], at[i + 1], at[i]))
        # Flip U so text reads left-to-right when viewed from -X glass side!
        u0, u1 = 1.0 - (i / asegs), 1.0 - ((i + 1) / asegs)
        f.loops[0][uva].uv = (u0, 0.0)
        f.loops[1][uva].uv = (u1, 0.0)
        f.loops[2][uva].uv = (u1, 1.0)
        f.loops[3][uva].uv = (u0, 1.0)
    bmesh.ops.recalc_face_normals(bm_a, faces=bm_a.faces)
    if bm_a.faces[0].normal.x > 0:
        bmesh.ops.reverse_faces(bm_a, faces=bm_a.faces)
    aio_m = bpy.data.meshes.new("PC_AIO_LCD")
    bm_a.to_mesh(aio_m)
    bm_a.free()
    aio_scr = bpy.data.objects.new("PC_AIO_LCD", aio_m)
    aio_scr.parent = root
    aio_scr.data.materials.append(mats["aio_lcd"])
    link_obj(aio_scr, col)
    set_smooth(aio_scr)
    # 2 Braided AIO coolant tubes curving smoothly to top 360mm radiator
    make_curve_tube(
        "PC_AIO_Tube_1",
        [(aio_x + 0.008, aio_y + 0.036, aio_z + 0.024),
         (aio_x - 0.028, aio_y + 0.055, aio_z + 0.095),
         (aio_x - 0.015, -0.055, z0 + H - 0.072),
         (aio_x + 0.015, -0.155, z0 + H - 0.058)],
        0.0072, col, mats["braided_black"], parent=root
    )
    make_curve_tube(
        "PC_AIO_Tube_2",
        [(aio_x + 0.008, aio_y + 0.020, aio_z + 0.028),
         (aio_x - 0.022, aio_y + 0.030, aio_z + 0.105),
         (aio_x - 0.008, -0.075, z0 + H - 0.076),
         (aio_x + 0.015, -0.172, z0 + H - 0.058)],
        0.0072, col, mats["braided_black"], parent=root
    )

    # 7. VERTICALLY MOUNTED FLAGSHIP TRIPLE-FAN RTX GPU (facing -X out the glass panel!)
    gpu_x = -0.052
    gpu_y = 0.025
    gpu_z = z0 + 0.145
    gpu_len = 0.315
    gpu_h = 0.132
    gpu_thick = 0.056
    make_box("PC_GPU_Shroud", (gpu_thick, gpu_len, gpu_h), (gpu_x, gpu_y, gpu_z), col, mats["dark_alu"], bevel=0.006, parent=root)
    # Brushed chamfered upper accent ridge + glowing RTX lightbar
    make_box("PC_GPU_TopTrim", (gpu_thick + 0.004, gpu_len - 0.02, 0.012), (gpu_x, gpu_y, gpu_z + gpu_h*0.5 - 0.005), col, mats["brushed_metal"], bevel=0.002, parent=root)
    make_box("PC_GPU_Lightbar", (0.006, gpu_len * 0.72, 0.007), (gpu_x - gpu_thick*0.5 - 0.001, gpu_y, gpu_z + gpu_h*0.5 - 0.014), col, mats["led_accent"], bevel=0.001, parent=root)
    # Vertical PCIe riser pedestal
    make_box("PC_GPU_Riser", (0.032, 0.14, 0.055), (gpu_x + 0.012, gpu_y + 0.04, z0 + 0.055), col, mats["gunmetal"], bevel=0.002, parent=root)
    # 3 recessed glowing GPU axial fans along Y on the -X face
    for g_idx, gy_off in enumerate((-0.096, 0.0, 0.096)):
        g_pos = (gpu_x - gpu_thick*0.5 - 0.001, gpu_y + gy_off, gpu_z - 0.004)
        make_ring_mesh(f"PC_GPU_FanRing_{g_idx}", 0.046, 0.040, 0.006, g_pos, col, mats["fan_glow"], rot=(0, math.radians(-90), 0), segs=32, parent=root)
        make_cyl(f"PC_GPU_FanHub_{g_idx}", 0.016, 0.009, (g_pos[0] + 0.002, g_pos[1], g_pos[2]), col, mats["chrome"], rot=(0, math.radians(-90), 0), verts=24, bevel=0.002, parent=root)
        # GPU fan blades
        bm_gb = bmesh.new()
        for k in range(9):
            a0 = 2.0 * math.pi * k / 9
            a1 = a0 + 0.44
            r0, r1 = 0.015, 0.041
            v0 = bm_gb.verts.new((-0.002, math.cos(a0)*r0, math.sin(a0)*r0))
            v1 = bm_gb.verts.new((-0.003, math.cos(a0)*r1, math.sin(a0)*r1))
            v2 = bm_gb.verts.new((+0.003, math.cos(a1)*r1, math.sin(a1)*r1))
            v3 = bm_gb.verts.new((+0.002, math.cos(a1)*r0, math.sin(a1)*r0))
            bm_gb.faces.new((v0, v1, v2, v3))
        bmesh.ops.recalc_face_normals(bm_gb, faces=bm_gb.faces)
        gbm = bpy.data.meshes.new(f"PC_GPU_Blades_{g_idx}")
        bm_gb.to_mesh(gbm)
        bm_gb.free()
        gbo = bpy.data.objects.new(f"PC_GPU_Blades_{g_idx}", gbm)
        gbo.location = Vector((g_pos[0] + 0.003, g_pos[1], g_pos[2]))
        gbo.parent = root
        gbo.data.materials.append(mats["blade_frosted"])
        gbo.modifiers.new("Solidify", "SOLIDIFY").thickness = 0.002
        link_obj(gbo, col)
        set_smooth(gbo)

    # 8. GLOWING BRAIDED STRIMER CABLES (24-Pin ATX + 12VHPWR GPU — snow.techzone signature!)
    # 24-pin ATX Strimer: 8 parallel fiber ribs curving from motherboard right-edge to grommet
    for s_i in range(8):
        z_off = (s_i - 3.5) * 0.0058
        pts_24 = [
            (mb_x - 0.005, mb_y - 0.118, mb_z + 0.025 + z_off),
            (mb_x - 0.055, mb_y - 0.132, mb_z + 0.025 + z_off),
            (mb_x - 0.042, mb_y - 0.175, mb_z + 0.022 + z_off),
            (tray_x + 0.005, mb_y - 0.188, mb_z + 0.022 + z_off),
        ]
        make_curve_tube(f"PC_Strimer24_{s_i}", pts_24, 0.0023, col, mats["strimer"], parent=root, bevel_res=4)
    # GPU 12VHPWR Strimer curving cleanly over top of GPU into grommet
    for s_i in range(6):
        y_off = (s_i - 2.5) * 0.0055
        pts_gpu = [
            (gpu_x - 0.005, gpu_y - 0.055 + y_off, gpu_z + gpu_h*0.5),
            (gpu_x - 0.032, gpu_y - 0.085 + y_off, gpu_z + gpu_h*0.5 + 0.042),
            (mb_x - 0.025, gpu_y - 0.145 + y_off, gpu_z + gpu_h*0.5 + 0.025),
            (tray_x + 0.005, gpu_y - 0.165 + y_off, gpu_z + gpu_h*0.5 - 0.005),
        ]
        make_curve_tube(f"PC_StrimerGPU_{s_i}", pts_gpu, 0.0021, col, mats["strimer"], parent=root, bevel_res=4)

    # 9. 360mm Top Radiator + 3 Top RGB Fans + 3 Side Intake Fans + 2 Bottom Intake Fans + 1 Rear Exhaust Fan
    make_box("PC_Radiator_360", (0.122, 0.385, 0.028), (-0.022, 0.0, z0 + H - 0.042), col, mats["dark_alu"], bevel=0.002, parent=root)
    for idx, fy in enumerate((-0.122, 0.0, 0.122)):
        build_rgb_fan(f"PC_Fan_Top_{idx}", (-0.022, fy, z0 + H - 0.068), (math.radians(180), 0, 0), 0.056, col, mats, root)
    for idx, fz in enumerate((z0 + 0.095, z0 + 0.215, z0 + 0.335)):
        build_rgb_fan(f"PC_Fan_Side_{idx}", (tray_x - 0.016, -0.152, fz), (0, math.radians(-90), 0), 0.055, col, mats, root)
    for idx, fy in enumerate((-0.095, 0.035)):
        build_rgb_fan(f"PC_Fan_Bot_{idx}", (-0.025, fy, z0 + 0.038), (0, 0, 0), 0.056, col, mats, root)
    build_rgb_fan("PC_Fan_Rear", (-0.022, D*0.5 - 0.028, z0 + 0.285), (math.radians(90), 0, 0), 0.054, col, mats, root)

    # 10. Frameless Panoramic Tempered Glass Panels (Left side & Front) + Ceramic Black Frit Borders
    make_box("PC_Glass_Left", (0.004, D - 0.024, H - 0.054), (-W*0.5 + 0.004, 0, z0 + H*0.5), col, mats["glass"], bevel=0.001, parent=root)
    make_box("PC_Glass_Front", (W - 0.024, 0.004, H - 0.054), (0, -D*0.5 + 0.004, z0 + H*0.5), col, mats["glass"], bevel=0.001, parent=root)

    return root

# ---------- BUILD CUSTOM 75% MECHANICAL KEYBOARD + COILED PUCK + MOUSE ----------
def build_peripherals(mats):
    col = "Col_Peripherals"
    z_mat = 0.754  # top of XL desk mat

    # 1. Custom 75% Mechanical Keyboard
    kb = bpy.data.objects.new("Keyboard_Root", None)
    kb.location = Vector((-0.20, -0.135, z_mat))
    kb.rotation_euler = Euler((math.radians(-6.0), 0, 0), "XYZ")  # 6-deg typing incline
    link_obj(kb, col)

    kw, kd, kh = 0.326, 0.138, 0.022
    make_box("KB_Case", (kw, kd, kh), (0, 0, kh * 0.5), col, mats["dark_alu"], bevel=0.0035, parent=kb)
    # Glowing RGB diffuser plate right under the keycaps!
    make_box("KB_RGB_Plate", (kw - 0.014, kd - 0.014, 0.003), (0, 0, kh + 0.0005), col, mats["key_glow"], bevel=0.0005, parent=kb)
    # Side RGB underglow trim strip
    make_box("KB_SideGlow_L", (0.003, kd * 0.78, 0.004), (-kw*0.5 - 0.0005, 0, kh*0.42), col, mats["led_accent"], bevel=0.0005, parent=kb)
    make_box("KB_SideGlow_R", (0.003, kd * 0.78, 0.004), (kw*0.5 + 0.0005, 0, kh*0.42), col, mats["led_accent"], bevel=0.0005, parent=kb)
    make_box("KB_SideGlow_F", (kw * 0.88, 0.003, 0.004), (0, -kd*0.5 - 0.0005, kh*0.42), col, mats["led_accent"], bevel=0.0005, parent=kb)

    # 80+ individual sculpted OEM keycaps merged into ONE fast clean mesh (6 rows, true 75% layout!)
    bm = bmesh.new()
    u = 0.01905  # true 19.05mm MX switch pitch!
    rows = [
        # (y_idx, [(width_u, is_accent)...])
        (5, [(1,1),(1,0),(1,0),(1,0),(1,0),(1,0),(1,0),(1,0),(1,0),(1,0),(1,0),(1,0),(1,0),(1,0),(1,0)]),
        (4, [(1,0)]*13 + [(2,1),(1,0)]),
        (3, [(1.5,0)] + [(1,0)]*12 + [(1.5,0),(1,0)]),
        (2, [(1.75,0)] + [(1,0)]*11 + [(2.25,1),(1,0)]),
        (1, [(2.25,0)] + [(1,0)]*10 + [(1.75,0),(1,1),(1,0)]),
        (0, [(1.25,0),(1.25,0),(1.25,0),(6.25,0),(1,0),(1,0),(1,0),(1,1),(1,1),(1,1)]),
    ]
    x_start = -kw * 0.5 + 0.013
    y_start = -kd * 0.5 + 0.018
    for r_i, keys in rows:
        cx = x_start
        cy = y_start + r_i * u
        for w_u, _acc in keys:
            key_w = w_u * u - 0.0028
            key_d = u - 0.0028
            key_h = 0.0095 + (0.0015 if r_i in (0, 5) else 0.0)
            # Tapered keycap frustum (wider base, dished narrow top — real OEM silhouette!)
            bot_w, bot_d = key_w * 0.5, key_d * 0.5
            top_w, top_d = key_w * 0.37, key_d * 0.35
            kx = cx + w_u * u * 0.5
            z_b = kh + 0.002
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
            bm.faces.new((vt[0], vt[1], vt[2], vt[3]))
            for k in range(4):
                kn = (k + 1) % 4
                bm.faces.new((vb[k], vb[kn], vt[kn], vt[k]))
            cx += w_u * u
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    km = bpy.data.meshes.new("KB_Keycaps")
    bm.to_mesh(km)
    bm.free()
    ko = bpy.data.objects.new("KB_Keycaps", km)
    ko.parent = kb
    ko.data.materials.append(mats["keycap_dark"])
    link_obj(ko, col)
    add_bevel(ko, width=0.0009, segments=2)

    # Knurled aluminum rotary volume knob (top-right corner of 75% board!)
    make_cyl("KB_RotaryKnob", 0.0095, 0.015, (kw*0.5 - 0.019, kd*0.5 - 0.018, kh + 0.007), col, mats["chrome"], verts=28, bevel=0.0015, parent=kb)
    # Padded leatherette wrist rest right in front of keyboard
    make_box("KB_WristRest", (kw, 0.072, 0.017), (-0.20, -0.248, z_mat + 0.0085), col, mats["leather_dark"], bevel=0.006)

    # Coiled Aviator Cable + Glowing Circular Puck (snow.techzone detail!)
    coil_pts = []
    for i in range(48):
        t = i / 47.0
        ang = t * 2.0 * math.pi * 8.5
        coil_pts.append((-0.34 + t * 0.14, -0.025 + math.cos(ang) * 0.009, z_mat + 0.011 + math.sin(ang) * 0.009))
    make_curve_tube("KB_CoiledCable", coil_pts, 0.0026, col, mats["braided_black"])
    make_cyl("KB_CablePuck", 0.020, 0.011, (-0.175, -0.025, z_mat + 0.0055), col, mats["dark_alu"], verts=32, bevel=0.002)
    make_ring_mesh("KB_CablePuckLED", 0.014, 0.010, 0.003, (-0.175, -0.025, z_mat + 0.011), col, mats["led_accent"], segs=28)

    # 2. Sculpted Wireless Gaming Mouse (ergonomic curved shell + glowing scroll wheel)
    ms_loc = Vector((0.165, -0.145, z_mat))
    bm_m = bmesh.new()
    bmesh.ops.create_uvsphere(bm_m, u_segments=24, v_segments=16, radius=1.0)
    for v in bm_m.verts:
        # Sculpt mouse silhouette: narrow nose (+Y), arched palm hump (-Y), flat bottom
        v.co.x *= 0.032 * (1.0 - 0.14 * max(0, v.co.y))
        v.co.y *= 0.062
        if v.co.z < 0:
            v.co.z = 0.0
        else:
            v.co.z *= 0.037 * (1.0 - 0.25 * max(0, v.co.y))
    bmesh.ops.recalc_face_normals(bm_m, faces=bm_m.faces)
    mm = bpy.data.meshes.new("Mouse_Body")
    bm_m.to_mesh(mm)
    bm_m.free()
    mo = bpy.data.objects.new("Mouse_Body", mm)
    mo.location = ms_loc
    mo.rotation_euler = Euler((0, 0, math.radians(-10)), "XYZ")
    mo.data.materials.append(mats["dark_alu"])
    link_obj(mo, col)
    set_smooth(mo)
    make_cyl("Mouse_ScrollLED", 0.005, 0.005, (0, 0.036, 0.029), col, mats["led_accent"], rot=(0, math.radians(90), 0), verts=20, bevel=0.001, parent=mo)

    # 3. Compact Angled Studio Speakers (left & center-right of desk)
    for side, sx, sy, rz in (("L", -0.74, 0.20, -18), ("R", 0.26, 0.22, 16)):
        sp = bpy.data.objects.new(f"Speaker_{side}", None)
        sp.location = Vector((sx, sy, 0.750))
        sp.rotation_euler = Euler((0, 0, math.radians(rz)), "XYZ")
        link_obj(sp, col)
        make_box(f"Speaker_{side}_Cab", (0.115, 0.145, 0.195), (0, 0, 0.105), col, mats["dark_alu"], rot=(math.radians(8), 0, 0), bevel=0.012, segments=3, parent=sp)
        make_cyl(f"Speaker_{side}_Woofer", 0.038, 0.010, (0, -0.072, 0.088), col, mats["gunmetal"], rot=(math.radians(98), 0, 0), verts=28, bevel=0.002, parent=sp)
        make_ring_mesh(f"Speaker_{side}_WooferRing", 0.041, 0.036, 0.005, (0, -0.075, 0.088), col, mats["chrome"], rot=(math.radians(98), 0, 0), segs=28, parent=sp)
        make_cyl(f"Speaker_{side}_Tweeter", 0.016, 0.008, (0, -0.081, 0.155), col, mats["brushed_metal"], rot=(math.radians(98), 0, 0), verts=24, bevel=0.002, parent=sp)
        make_box(f"Speaker_{side}_Stand", (0.10, 0.12, 0.012), (0, 0.005, 0.006), col, mats["gunmetal"], bevel=0.003, parent=sp)

# ---------- BUILD ERGONOMIC STUDIO / RACING CHAIR ----------
def build_chair(loc, rot_z_deg, mats):
    col = "Col_Chair"
    ch = bpy.data.objects.new("Chair_Root", None)
    ch.location = Vector(loc)  # Z=0.0 floor
    ch.rotation_euler = Euler((0, 0, math.radians(rot_z_deg)), "XYZ")
    link_obj(ch, col)

    # 5-star steel wheelbase + 5 dual-wheel casters resting flush on Z=0.0
    make_cyl("Chair_Hub", 0.038, 0.075, (0, 0, 0.095), col, mats["gunmetal"], verts=24, parent=ch)
    for k in range(5):
        ang = 2.0 * math.pi * k / 5
        dx, dy = math.cos(ang), math.sin(ang)
        make_box(f"Chair_Leg_{k}", (0.29, 0.034, 0.024), (dx * 0.155, dy * 0.155, 0.075), col, mats["dark_alu"], rot=(0, math.radians(6), ang), bevel=0.005, parent=ch)
        make_cyl(f"Chair_Wheel_{k}", 0.028, 0.032, (dx * 0.295, dy * 0.295, 0.028), col, mats["gunmetal"], rot=(math.radians(90), 0, ang), verts=20, bevel=0.003, parent=ch)
    # Gas lift piston & tilt mechanism
    make_cyl("Chair_Piston", 0.024, 0.34, (0, 0, 0.26), col, mats["chrome"], verts=24, parent=ch)
    make_box("Chair_TiltMech", (0.18, 0.22, 0.06), (0, 0, 0.42), col, mats["dark_alu"], bevel=0.005, parent=ch)
    # Contoured seat cushion + side bolsters
    make_box("Chair_Seat", (0.48, 0.49, 0.095), (0, 0.02, 0.485), col, mats["leather_dark"], bevel=0.026, segments=3, parent=ch)
    for s in (-1, 1):
        make_box(f"Chair_SeatBolster_{s}", (0.075, 0.46, 0.095), (s * 0.235, 0.02, 0.515), col, mats["leather_accent"], rot=(0, math.radians(s * -14), 0), bevel=0.022, segments=3, parent=ch)
    # Tall bucket backrest + shoulder bolsters + lumbar & headrest pillows
    make_box("Chair_BackMain", (0.44, 0.085, 0.78), (0, -0.235, 0.90), col, mats["leather_dark"], rot=(math.radians(-11), 0, 0), bevel=0.028, segments=3, parent=ch)
    for s in (-1, 1):
        make_box(f"Chair_BackBolster_{s}", (0.095, 0.115, 0.68), (s * 0.225, -0.205, 0.89), col, mats["leather_accent"], rot=(math.radians(-11), 0, math.radians(s * -24)), bevel=0.025, segments=3, parent=ch)
    make_box("Chair_HeadPillow", (0.24, 0.075, 0.145), (0, -0.225, 1.175), col, mats["leather_dark"], rot=(math.radians(-11), 0, 0), bevel=0.028, segments=3, parent=ch)
    make_box("Chair_LumbarPillow", (0.29, 0.072, 0.155), (0, -0.155, 0.655), col, mats["leather_accent"], rot=(math.radians(-8), 0, 0), bevel=0.026, segments=3, parent=ch)
    # 4D Armrests
    for s in (-1, 1):
        make_box(f"Chair_ArmPost_{s}", (0.035, 0.055, 0.24), (s * 0.305, -0.02, 0.56), col, mats["dark_alu"], bevel=0.004, parent=ch)
        make_box(f"Chair_ArmPad_{s}", (0.092, 0.265, 0.032), (s * 0.310, 0.01, 0.685), col, mats["leather_dark"], bevel=0.010, segments=2, parent=ch)

# ---------- BUILD ROOM, DESK, ACCENT ARCHITECTURE ----------
def build_room_and_desk(mats):
    col_r = "Col_Room"
    col_d = "Col_Desk"

    # 1. Floor (oiled dark plank wood catching crimson bounce light!)
    bm_f = bmesh.new()
    uvf = bm_f.loops.layers.uv.new("UVMap")
    v0 = bm_f.verts.new((-2.6, -2.8, 0.0))
    v1 = bm_f.verts.new((+1.8, -2.8, 0.0))
    v2 = bm_f.verts.new((+1.8, +0.75, 0.0))
    v3 = bm_f.verts.new((-2.6, +0.75, 0.0))
    ff = bm_f.faces.new((v0, v1, v2, v3))
    ff.loops[0][uvf].uv = (0, 0)
    ff.loops[1][uvf].uv = (3.0, 0)
    ff.loops[2][uvf].uv = (3.0, 2.5)
    ff.loops[3][uvf].uv = (0, 2.5)
    bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces)
    fm = bpy.data.meshes.new("Floor_WoodPlank")
    bm_f.to_mesh(fm)
    bm_f.free()
    fo = bpy.data.objects.new("Floor_WoodPlank", fm)
    fo.data.materials.append(mats["wood_floor"])
    link_obj(fo, col_r)

    # 2. Corner Room Walls & Ceiling (back wall Y=+0.62, right wall X=+1.32, left wall X=-2.20)
    make_box("Wall_Back", (4.2, 0.08, 2.85), (-0.4, 0.66, 1.425), col_r, mats["wall_matte"], bevel=0)
    make_box("Wall_Right", (0.08, 3.6, 2.85), (1.36, -1.1, 1.425), col_r, mats["wall_matte"], bevel=0)
    make_box("Wall_Left", (0.08, 3.6, 2.85), (-2.24, -1.1, 1.425), col_r, mats["wall_matte"], bevel=0)
    make_box("Ceiling", (4.2, 3.6, 0.08), (-0.4, -1.1, 2.74), col_r, mats["wall_matte"], bevel=0)
    # Baseboard trims
    make_box("Baseboard_Back", (3.6, 0.020, 0.095), (-0.4, 0.610, 0.0475), col_r, mats["dark_alu"], bevel=0.003)
    make_box("Baseboard_Right", (0.020, 3.4, 0.095), (1.310, -1.08, 0.0475), col_r, mats["dark_alu"], bevel=0.003)

    # 3. Architectural Dark Walnut Acoustic Wall Slats behind monitor (X=-1.12 .. +0.34)
    make_box("Acoustic_Felt", (1.52, 0.012, 1.85), (-0.38, 0.614, 1.62), col_r, mats["felt_black"], bevel=0)
    for i in range(28):
        sx = -1.10 + i * 0.053
        make_box(f"Acoustic_Slat_{i:02d}", (0.028, 0.020, 1.82), (sx, 0.598, 1.62), col_r, mats["walnut_slat"], bevel=0.0025)

    # 4. Modular Geometric LED Wall Light Bars above monitor (snow.techzone homage!)
    bar_pts = [
        (-0.82, 1.54), (-0.54, 1.69), (-0.24, 1.56), (0.06, 1.72), (0.30, 1.58)
    ]
    for idx in range(len(bar_pts) - 1):
        (x1, z1), (x2, z2) = bar_pts[idx], bar_pts[idx + 1]
        dx, dz = x2 - x1, z2 - z1
        length = math.hypot(dx, dz)
        ang = math.atan2(dz, dx)
        mx, mz = (x1 + x2) * 0.5, (z1 + z2) * 0.5
        make_box(f"WallBar_Chan_{idx}", (length, 0.016, 0.022), (mx, 0.578, mz), col_r, mats["dark_alu"], rot=(0, -ang, 0), bevel=0.002)
        make_box(f"WallBar_Glow_{idx}", (length - 0.014, 0.006, 0.011), (mx, 0.568, mz), col_r, mats["led_wallbar"], rot=(0, -ang, 0), bevel=0.001)
    for idx, (hx, hz) in enumerate(bar_pts):
        make_cyl(f"WallBar_Hub_{idx}", 0.020, 0.020, (hx, 0.576, hz), col_r, mats["dark_alu"], rot=(math.radians(90), 0, 0), verts=6, bevel=0.002)

    # 5. Tall Vertical Glowing Red Corner Light Pillar (User's Red Setup Photo signature piece!)
    px, py = 0.44, 0.52
    pw, ph = 0.19, 1.62
    make_box("CornerLamp_Base", (0.24, 0.14, 0.020), (px, py, 0.010), col_r, mats["dark_alu"], bevel=0.004)
    # Continuous open rectangular neon frame (left/right vertical pillars + top bridge)
    make_box("CornerLamp_PostL", (0.016, 0.024, ph), (px - pw*0.5, py, ph*0.5 + 0.02), col_r, mats["dark_alu"], bevel=0.002)
    make_box("CornerLamp_PostR", (0.016, 0.024, ph), (px + pw*0.5, py, ph*0.5 + 0.02), col_r, mats["dark_alu"], bevel=0.002)
    make_box("CornerLamp_Top", (pw + 0.016, 0.024, 0.016), (px, py, ph + 0.02), col_r, mats["dark_alu"], bevel=0.002)
    # Glowing frosted LED front edges
    make_box("CornerLamp_LED_L", (0.011, 0.008, ph - 0.02), (px - pw*0.5, py - 0.013, ph*0.5 + 0.02), col_r, mats["led_lamp"], bevel=0.001)
    make_box("CornerLamp_LED_R", (0.011, 0.008, ph - 0.02), (px + pw*0.5, py - 0.013, ph*0.5 + 0.02), col_r, mats["led_lamp"], bevel=0.001)
    make_box("CornerLamp_LED_T", (pw, 0.008, 0.011), (px, py - 0.013, ph + 0.02), col_r, mats["led_lamp"], bevel=0.001)
    # Matte studio headphones suspended inside upper pillar loop (exact silhouette detail!)
    make_cyl("CornerLamp_HeadphoneCupL", 0.044, 0.032, (px - 0.018, py - 0.005, 1.44), col_r, mats["dark_alu"], rot=(0, math.radians(90), 0), verts=28, bevel=0.005)
    make_cyl("CornerLamp_HeadphoneCupR", 0.044, 0.032, (px + 0.018, py - 0.005, 1.44), col_r, mats["dark_alu"], rot=(0, math.radians(90), 0), verts=28, bevel=0.005)
    make_ring_mesh("CornerLamp_Headband", 0.072, 0.062, 0.024, (px, py - 0.005, 1.49), col_r, mats["leather_dark"], rot=(math.radians(90), 0, 0), segs=28)

    # 6. Floating Wall Shelf on Right Wall + Under-Shelf LED + Poly Haven Potted Plant + Architectural Prints
    shelf_z = 1.46
    make_box("Wall_Shelf", (0.20, 0.82, 0.036), (1.22, 0.06, shelf_z), col_r, mats["walnut_desk"], bevel=0.004)
    make_box("Wall_Shelf_LED", (0.014, 0.78, 0.006), (1.28, 0.06, shelf_z - 0.019), col_r, mats["led_soft"], bevel=0.001)
    # Place real CC0 Poly Haven 3D potted succulent cleanly on floating shelf!
    plant_objs = [o for o in bpy.data.objects if o.name.startswith("potted_plant_04_") and "ground" not in o.name]
    if plant_objs:
        pp = bpy.data.objects.new("Prop_PottedPlant", None)
        pp.location = Vector((1.21, 0.34, shelf_z + 0.018))
        pp.scale = Vector((0.68, 0.68, 0.68))
        link_obj(pp, col_r)
        for po in plant_objs:
            po.parent = pp
            link_obj(po, col_r)
    # Sleek studio props on shelf (audio DAC & geometric dark matte cube trophy)
    make_box("Shelf_AudioDAC", (0.12, 0.17, 0.044), (1.22, 0.04, shelf_z + 0.040), col_r, mats["gunmetal"], bevel=0.004)
    make_cyl("Shelf_DAC_Knob", 0.014, 0.016, (1.158, 0.09, shelf_z + 0.040), col_r, mats["chrome"], rot=(0, math.radians(90), 0), verts=24)
    make_box("Shelf_DAC_LED", (0.003, 0.06, 0.005), (1.158, 0.01, shelf_z + 0.040), col_r, mats["led_accent"], bevel=0.0005)
    make_box("Shelf_ArtFrame", (0.018, 0.24, 0.30), (1.29, -0.18, shelf_z + 0.168), col_r, mats["dark_alu"], rot=(0, math.radians(-6), 0), bevel=0.003)
    make_box("Shelf_ArtInner", (0.004, 0.20, 0.26), (1.279, -0.18, shelf_z + 0.168), col_r, mats["led_soft"], rot=(0, math.radians(-6), 0), bevel=0.001)

    # 7. Hero Walnut Desk (top flush at Z=0.750)
    # Build desk slab with clean UVs so walnut grain flows cleanly along X
    bm_d = bmesh.new()
    bmesh.ops.create_cube(bm_d, size=1.0)
    bmesh.ops.scale(bm_d, vec=Vector((2.18, 0.88, 0.038)), verts=bm_d.verts)
    uvd = bm_d.loops.layers.uv.new("UVMap")
    for f in bm_d.faces:
        for l in f.loops:
            l[uvd].uv = (l.vert.co.x * 0.7 + 0.5, l.vert.co.y * 0.7 + 0.5)
    dm = bpy.data.meshes.new("Desk_Top")
    bm_d.to_mesh(dm)
    bm_d.free()
    desk = bpy.data.objects.new("Desk_Top", dm)
    desk.location = Vector((0.02, 0.08, 0.731))  # top = 0.731 + 0.019 = 0.750!
    desk.data.materials.append(mats["walnut_desk"])
    link_obj(desk, col_d)
    add_bevel(desk, width=0.004, segments=3)

    # Steel Desk Legs resting dead-flush at Z=0.0 .. 0.712
    for lx in (-0.96, 1.00):
        make_box(f"Desk_LegFront_{lx:.1f}", (0.055, 0.055, 0.712), (lx, -0.26, 0.356), col_d, mats["dark_alu"], bevel=0.004)
        make_box(f"Desk_LegRear_{lx:.1f}", (0.055, 0.055, 0.712), (lx, 0.42, 0.356), col_d, mats["dark_alu"], bevel=0.004)
        make_box(f"Desk_FootBar_{lx:.1f}", (0.055, 0.74, 0.024), (lx, 0.08, 0.012), col_d, mats["dark_alu"], bevel=0.004)
        make_box(f"Desk_TopBar_{lx:.1f}", (0.055, 0.74, 0.036), (lx, 0.08, 0.694), col_d, mats["dark_alu"], bevel=0.004)
    make_box("Desk_Crossbeam", (1.92, 0.045, 0.045), (0.02, 0.34, 0.680), col_d, mats["dark_alu"], bevel=0.003)

    # Glowing Rear Desk LED Diffuser Strip (User's Red Setup Photo signature floor+wall wash!)
    make_box("Desk_RearLED_Chan", (2.14, 0.018, 0.018), (0.02, 0.528, 0.731), col_d, mats["dark_alu"], bevel=0.002)
    make_box("Desk_RearLED_Glow", (2.12, 0.012, 0.014), (0.02, 0.538, 0.731), col_d, mats["led_deskstrip"], bevel=0.002)

    # XL Stitched Microfiber Desk Mat (top dead-flush at Z=0.754)
    make_box("Desk_Mat", (0.96, 0.44, 0.004), (-0.12, -0.10, 0.752), col_d, mats["desk_mat"], bevel=0.0015)

# ---------- PRACTICAL LIGHTING ----------
def build_lights():
    col = "Col_Lights"
    lights = {}

    def add_area(name, loc, rot_deg, energy, color, size, size_y=None, spread_deg=140):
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
    # 1. Rear desk strip upward wall wash
    add_area("Light_DeskWallWash", (0.0, 0.50, 0.78), (155, 0, 0), 42.0, c_red, 1.95, 0.08, spread_deg=120)
    # 2. Under-desk downward floor bounce (lush red reflection preserving wood plank grain!)
    add_area("Light_FloorBounce", (0.05, 0.25, 0.68), (0, 0, 0), 22.0, c_red, 1.75, 0.35, spread_deg=130)
    # 3. Corner lamp pillar forward-left rim
    add_area("Light_CornerPillar", (0.44, 0.46, 0.92), (90, 0, -22), 26.0, c_red, 0.16, 1.45, spread_deg=125)
    # 4. Monitor Light Bar asymmetric optical beam aimed forward ONLY onto keyboard & mat (ZERO OLED screen wash!)
    add_area("Light_MonitorTask", (-0.20, 0.04, 1.24), (-22, 0, 0), 10.0, (1.0, 0.92, 0.86), 0.40, 0.04, spread_deg=48)
    # 5. PC Case subtle internal showcase key (keeps black anodized hardware moody while showing bevels!)
    add_area("Light_PCInternal", (0.56, 0.08, 1.13), (0, 0, 0), 2.4, c_red, 0.18, 0.34, spread_deg=100)
    # 6. Subtle cool overhead studio fill so dark aluminum bevels & chair leather never crush to pure black
    add_area("Light_CoolFill", (-0.55, -1.15, 2.15), (38, 0, -22), 14.0, (0.62, 0.72, 1.0), 1.6, 1.2, spread_deg=145)
    # 7. Right shelf warm-red underglow
    add_area("Light_ShelfGlow", (1.20, 0.06, 1.42), (0, 0, 0), 9.0, c_red, 0.16, 0.72, spread_deg=115)

    return lights

# ---------- 9 BEAT-SYNCED CAMERA PRESETS ----------
CAMERA_SPECS = [
    # (name, cam_loc, target_loc, lens_mm, fstop, roll_deg, accent, monitor_tex)
    ("CAM_01_FrontHook",     (-0.20, -1.16, 1.035), (-0.20, 0.24, 1.020), 34.0, 5.6,  0.0, "crimson", "mon_hero_active.png"),
    ("CAM_02_PreDropBreath", (-0.18, -1.36, 1.030), (-0.14, 0.24, 1.005), 28.0, 4.5,  0.0, "crimson", "mon_hero_final.png"),
    ("CAM_03_Hero34Sweep",   (-0.56, -1.48, 1.110), ( 0.08, 0.20, 0.985), 22.0, 4.0,  0.0, "crimson", "mon_work.png"),
    ("CAM_04_LowKeyboard",   (-0.62, -0.58, 0.870), ( 0.00, 0.22, 1.010), 21.0, 2.8, -2.2, "crimson", "mon_work.png"),
    ("CAM_05_RightPastPC",   ( 0.48, -1.04, 1.060), ( 0.10, 0.18, 0.995), 21.0, 4.0,  0.0, "crimson", "mon_proof.png"),
    ("CAM_06_TowerMacro",    ( 0.10, -0.14, 0.995), ( 0.62, 0.14, 0.980), 34.0, 2.8,  1.2, "crimson", "mon_proof.png"),
    ("CAM_07A_BlueFlipWide", (-0.82, -1.58, 1.300), ( 0.08, 0.18, 0.960), 21.0, 4.5,  0.0, "blue",    "mon_compare_blue.png"),
    ("CAM_07B_CrimsonSlam",  (-0.58, -0.98, 1.035), (-0.14, 0.24, 1.025), 26.0, 3.5,  2.8, "crimson", "mon_compare_crimson.png"),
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
        co = bpy.data.objects.new(name, cd)
        co.location = Vector(loc)
        link_obj(co, col)

        # Aim cleanly at target with exact level horizon + optional subtle dutch roll
        direction = Vector(tgt) - Vector(loc)
        rot_quat = direction.to_track_quat("-Z", "Y")
        co.rotation_euler = rot_quat.to_euler()
        if abs(roll_deg) > 0.01:
            # Local Z roll
            co.rotation_mode = "XYZ"
            mat_r = co.rotation_euler.to_matrix() @ Matrix.Rotation(math.radians(roll_deg), 3, "Z")
            co.rotation_euler = mat_r.to_euler()
        cams[name] = co
    return cams

def set_theme_and_screen(mats, lights, accent_mode, mon_tex_name):
    cfg = ACCENTS[accent_mode]
    rgb = cfg["rgb"]
    soft = cfg["soft"]
    lcol = cfg["light"]

    for m_key, col_val in (
        ("led_accent", rgb), ("led_soft", soft), ("led_wallbar", rgb),
        ("led_lamp", rgb), ("led_deskstrip", rgb), ("fan_glow", rgb),
        ("strimer", soft), ("key_glow", rgb), ("blade_frosted", soft),
    ):
        bsdf = mats[m_key].node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Emission Color"].default_value = (*col_val, 1.0)
            if m_key != "blade_frosted":
                bsdf.inputs["Base Color"].default_value = (*col_val, 1.0)

    for lname in ("Light_DeskWallWash", "Light_FloorBounce", "Light_CornerPillar", "Light_PCInternal", "Light_ShelfGlow"):
        if lname in lights:
            lights[lname].data.color = lcol

    # Swap 3 live display textures atomically
    for m_key, fname in (("oled", mon_tex_name), ("aio_lcd", cfg["aio"]), ("minibar", cfg["minibar"])):
        tex_node = mats[m_key].node_tree.nodes.get("ScreenTex")
        if tex_node:
            fp = os.path.join(TEX_DIR, fname)
            img = bpy.data.images.load(fp, check_existing=True)
            img.colorspace_settings.name = "sRGB"
            tex_node.image = img

# ---------- COMPOSITOR (BLENDER 5.2 FOG GLOW BLOOM) ----------
def setup_compositor(scene):
    try:
        ng = bpy.data.node_groups.new("V2_Bloom_Comp", "CompositorNodeTree")
        ng.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        rl = ng.nodes.new("CompositorNodeRLayers")
        gl = ng.nodes.new("CompositorNodeGlare")
        for k, val in (("Type", "Bloom"), ("Quality", "High"), ("Threshold", 2.2), ("Strength", 0.16), ("Size", 0.56)):
            if k in gl.inputs:
                gl.inputs[k].default_value = val
        out = ng.nodes.new("NodeGroupOutput")
        ng.links.new(rl.outputs["Image"], gl.inputs["Image"])
        ng.links.new(gl.outputs["Image"], out.inputs["Image"])
        scene.compositing_node_group = ng
        print("Compositor Bloom configured cleanly (Blender 5.2 node group).", flush=True)
    except Exception as e:
        scene.compositing_node_group = None
        print(f"Compositor setup skipped ({e}); disabled cleanly.", flush=True)

# ---------- MAIN BUILD & PREVIEW RENDER ----------
def main():
    t0 = time.time()
    bpy.ops.wm.open_mainfile(filepath=POLY_BLEND)

    # Remove scaffold placeholders while keeping Poly Haven textures, HDRI, and potted_plant_04!
    for nm in ("Camera", "Key", "potted_plant_04_ground"):
        o = bpy.data.objects.get(nm)
        if o:
            bpy.data.objects.remove(o, do_unlink=True)

    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.max_bounces = 8
    sc.cycles.diffuse_bounces = 4
    sc.cycles.glossy_bounces = 4
    sc.cycles.transmission_bounces = 6
    sc.cycles.transparent_max_bounces = 8
    sc.cycles.sample_clamp_indirect = 10.0

    # Enable OPTIX/CUDA GPU cleanly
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

    # Tune World HDRI subtle reflections
    if sc.world and sc.world.node_tree:
        bg = next((n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND"), None)
        if bg:
            bg.inputs["Strength"].default_value = 0.045

    # Color Management: AgX cinema contrast
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        sc.view_settings.look = "None"
    sc.view_settings.exposure = 0.15

    setup_compositor(sc)

    # Materials dictionary
    c_red = ACCENTS["crimson"]["rgb"]
    c_soft = ACCENTS["crimson"]["soft"]
    mats = {
        "wood_floor": tune_polyhaven_mat("plank_flooring_04", dark_mult=0.34, rough_mult=0.52, scale=(4.2, 4.2, 1.0)) or make_pbr_mat("WoodFloor", (0.06, 0.035, 0.02), 0.0, 0.22, 0.34),
        "walnut_desk": tune_polyhaven_mat("black_walnut_veneer_02", dark_mult=0.28, rough_mult=0.62, scale=(1.8, 1.8, 1.0)) or make_pbr_mat("WalnutDesk", (0.04, 0.025, 0.018), 0.0, 0.25, 0.36),
        "walnut_slat": make_pbr_mat("Walnut_Slat", (0.045, 0.026, 0.018), metallic=0.0, rough_lo=0.34, rough_hi=0.48, noise_scale=22.0, bump_str=0.07),
        "leather_dark": tune_polyhaven_mat("fabric_leather_02", dark_mult=0.14, rough_mult=0.82, scale=(3.5, 3.5, 1.0)) or make_pbr_mat("LeatherDark", (0.03, 0.03, 0.035), 0.0, 0.42, 0.56),
        "leather_accent": make_pbr_mat("Leather_StealthBolster", (0.042, 0.044, 0.052), metallic=0.05, rough_lo=0.34, rough_hi=0.46, noise_scale=65.0, bump_str=0.09),
        "wall_matte": make_pbr_mat("Wall_MatteDark", (0.020, 0.020, 0.026), metallic=0.0, rough_lo=0.76, rough_hi=0.88, noise_scale=18.0, bump_str=0.04),
        "felt_black": make_pbr_mat("Acoustic_Felt", (0.015, 0.015, 0.020), metallic=0.0, rough_lo=0.88, rough_hi=0.96, noise_scale=95.0, bump_str=0.12),
        "dark_alu": make_pbr_mat("Dark_Anodized_Alu", (0.026, 0.028, 0.034), metallic=0.76, rough_lo=0.20, rough_hi=0.34, noise_scale=65.0, bump_str=0.03, coat=0.15),
        "gunmetal": make_pbr_mat("Gunmetal_Steel", (0.055, 0.058, 0.068), metallic=0.86, rough_lo=0.18, rough_hi=0.32, noise_scale=80.0, bump_str=0.03),
        "brushed_metal": make_pbr_mat("Brushed_Alloy", (0.26, 0.28, 0.32), metallic=0.95, rough_lo=0.16, rough_hi=0.28, noise_scale=120.0, bump_str=0.04),
        "chrome": make_pbr_mat("Machined_Chrome", (0.72, 0.74, 0.78), metallic=0.98, rough_lo=0.06, rough_hi=0.14, noise_scale=90.0, bump_str=0.01),
        "pcb_dark": make_pbr_mat("PCB_MatteBlack", (0.018, 0.020, 0.024), metallic=0.15, rough_lo=0.32, rough_hi=0.48, noise_scale=140.0, bump_str=0.06),
        "desk_mat": make_pbr_mat("DeskMat_Weave", (0.018, 0.019, 0.023), metallic=0.0, rough_lo=0.82, rough_hi=0.92, noise_scale=220.0, bump_str=0.09),
        "keycap_dark": make_pbr_mat("Keycap_PBT", (0.030, 0.031, 0.036), metallic=0.0, rough_lo=0.38, rough_hi=0.50, noise_scale=120.0, bump_str=0.05),
        "braided_black": make_pbr_mat("Braided_Sleeve", (0.020, 0.020, 0.025), metallic=0.0, rough_lo=0.68, rough_hi=0.84, noise_scale=180.0, bump_str=0.15),
        "glass": make_tempered_glass_mat("Tempered_Glass"),
        "oled": make_screen_mat("Mat_OLED_Monitor", "mon_hero_active.png", emission_strength=2.9, coat=0.25, rough=0.05),
        "minibar": make_screen_mat("Mat_MiniBar_Screen", "minibar_crimson.png", emission_strength=2.4, coat=0.25, rough=0.06),
        "aio_lcd": make_screen_mat("Mat_AIO_LCD", "aio_lcd_crimson.png", emission_strength=3.1, coat=0.45, rough=0.05),
        "led_accent": make_emissive_mat("LED_Accent", c_red, strength=7.5),
        "led_soft": make_emissive_mat("LED_Soft", c_soft, strength=5.0),
        "led_wallbar": make_emissive_mat("LED_WallBar", c_red, strength=9.5),
        "led_lamp": make_emissive_mat("LED_CornerLamp", c_red, strength=13.0),
        "led_deskstrip": make_emissive_mat("LED_DeskStrip", c_red, strength=14.0),
        "led_task": make_emissive_mat("LED_TaskWarm", (1.0, 0.94, 0.88), strength=8.0),
        "fan_glow": make_emissive_mat("LED_FanRing", c_red, strength=5.8),
        "strimer": make_emissive_mat("LED_Strimer", c_soft, strength=5.4, rough=0.25),
        "key_glow": make_emissive_mat("LED_KeyPlate", c_red, strength=6.5),
        "blade_frosted": make_emissive_mat("FanBlade_Frosted", c_soft, strength=0.45, rough=0.24),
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
    print(f"Scene built & saved to {OUT_BLEND} in {time.time()-t0:.1f}s", flush=True)

    # Render mode from argv after "--"
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--render-previews" in argv or "--fast-pass" in argv:
        fast = "--fast-pass" in argv
        sc.render.image_settings.file_format = "PNG"
        hero_set = {"CAM_01_FrontHook", "CAM_03_Hero34Sweep", "CAM_06_TowerMacro", "CAM_07A_BlueFlipWide"}
        for name, _loc, _tgt, _lens, _fstop, _roll, accent, mon_tex in CAMERA_SPECS:
            set_theme_and_screen(mats, lights, accent, mon_tex)
            sc.camera = cams[name]
            if fast:
                sc.render.resolution_x, sc.render.resolution_y = 540, 960
                sc.cycles.samples = 24
            elif name in hero_set:
                sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
                sc.cycles.samples = 48
            else:
                sc.render.resolution_x, sc.render.resolution_y = 720, 1280
                sc.cycles.samples = 36
            out_png = os.path.join(PREV_DIR, f"{name}.png")
            sc.render.filepath = out_png
            tr = time.time()
            bpy.ops.render.render(write_still=True)
            print(f"RENDERED {name} ({sc.render.resolution_x}x{sc.render.resolution_y} @ {sc.cycles.samples}s) in {time.time()-tr:.1f}s", flush=True)

if __name__ == "__main__":
    main()
