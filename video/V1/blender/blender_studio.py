"""blender_studio.py — Photoreal Dark-Studio Laptop Scene (Blender 5.2.3 LTS, Raytraced EEVEE, AgX)
Renders true 60 fps 1080x1920 bookends with zero optical-flow warping and zero pastel blowout:
  - intro: 144 frames (2.40s @ 60fps) -> moody dark establishment -> swarm ignition -> push into OLED screen
  - outro: 180 frames (3.00s @ 60fps) -> pull straight out from DESIGN IT. SHIP IT. poster -> exact Frame 0 pose & glow
"""
import os
import sys
import math
import bpy
import bmesh
from mathutils import Vector, Euler

def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    cfg = {
        "mode": "build",
        "blend": os.path.join(os.path.dirname(os.path.abspath(__file__)), "studio.blend"),
        "out": os.path.join(os.path.dirname(os.path.abspath(__file__)), "renders"),
        "samples": "32",
        "res": "1080x1920",
        "screen_img": "",
        "screen_vid": "",
        "outro_img": "",
        "frame": "0",
        "start_frame": "",
        "end_frame": "",
    }
    i = 0
    while i < len(argv):
        if argv[i].startswith("--") and i + 1 < len(argv):
            cfg[argv[i][2:]] = argv[i + 1]
            i += 2
        else:
            i += 1
    return cfg

def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def ensure_collection(name, parent=None):
    col = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(col)
    return col

def link_obj(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)

def add_bevel_wn(obj, width=0.002, segments=3, angle_deg=30):
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.object.shade_smooth()
    bev = obj.modifiers.new("Bevel", "BEVEL")
    bev.limit_method = "ANGLE"
    bev.angle_limit = math.radians(angle_deg)
    bev.width = width
    bev.segments = segments
    bev.miter_outer = "MITER_ARC"
    bev.use_clamp_overlap = True
    wn = obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
    wn.keep_sharp = True
    obj.select_set(False)

def make_box(name, size, loc, col, mat=None, bevel=0.002, segs=3, rot=(0, 0, 0)):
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
    if bevel > 0:
        add_bevel_wn(obj, width=bevel, segments=segs)
    if mat:
        obj.data.materials.append(mat)
    return obj

def mat_anodized_aluminum(name, base=(0.026, 0.027, 0.032, 1.0), r_min=0.24, r_max=0.36):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = base
    bsdf.inputs["Metallic"].default_value = 0.94
    bsdf.inputs["Specular IOR Level"].default_value = 0.5
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.12
        bsdf.inputs["Coat Roughness"].default_value = 0.25
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (180.0, 28.0, 60.0)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 18.0
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.62
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = r_min
    mr.inputs["To Max"].default_value = r_max
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.035
    bump.inputs["Distance"].default_value = 0.0004
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m

def mat_oiled_walnut():
    m = bpy.data.materials.new("Mat_Walnut")
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.22
        bsdf.inputs["Coat Roughness"].default_value = 0.34
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.65, 18.0, 2.0)
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "X"
    wave.inputs["Scale"].default_value = 2.4
    wave.inputs["Distortion"].default_value = 2.2
    wave.inputs["Detail"].default_value = 5.0
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 22.0
    noise.inputs["Detail"].default_value = 6.0
    mix_f = nt.nodes.new("ShaderNodeMix")
    mix_f.data_type = "FLOAT"
    mix_f.inputs["Factor"].default_value = 0.32
    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.22
    cr.color_ramp.elements[0].color = (0.032, 0.020, 0.014, 1.0)
    cr.color_ramp.elements[1].position = 0.85
    cr.color_ramp.elements[1].color = (0.088, 0.056, 0.036, 1.0)
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 0.28
    mr.inputs["To Max"].default_value = 0.45
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.07
    bump.inputs["Distance"].default_value = 0.0008
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], wave.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], mix_f.inputs["A"])
    nt.links.new(noise.outputs["Fac"], mix_f.inputs["B"])
    nt.links.new(mix_f.outputs["Result"], cr.inputs["Fac"])
    nt.links.new(cr.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(mix_f.outputs["Result"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(mix_f.outputs["Result"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m

def mat_desk_mat():
    m = bpy.data.materials.new("Mat_DeskMat")
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.025, 0.025, 0.029, 1.0)
    bsdf.inputs["Specular IOR Level"].default_value = 0.22
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.3
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 320.0
    noise.inputs["Detail"].default_value = 6.0
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 0.78
    mr.inputs["To Max"].default_value = 0.92
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.0005
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m

def mat_keycap():
    m = bpy.data.materials.new("Mat_Keycap")
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.016, 0.016, 0.019, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.52
    bsdf.inputs["Specular IOR Level"].default_value = 0.35
    return m

def mat_emission(name, color, strength):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.name = "KeyEmission"
    em.inputs["Color"].default_value = color
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return m

def mat_bezel_glass():
    m = bpy.data.materials.new("Mat_BezelGlass")
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.018, 0.018, 0.022, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.06
    bsdf.inputs["Specular IOR Level"].default_value = 0.62
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.9
        bsdf.inputs["Coat Roughness"].default_value = 0.035
    return m

def mat_oled(img_path="", strength=1.22):
    m = bpy.data.materials.new("Mat_OLED")
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.01, 0.01, 0.012, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.07
    bsdf.inputs["Specular IOR Level"].default_value = 0.55
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.85
        bsdf.inputs["Coat Roughness"].default_value = 0.035
    bsdf.inputs["Emission Strength"].default_value = strength
    bsdf.inputs["Emission Color"].default_value = (0.04, 0.01, 0.01, 1.0)
    if img_path and os.path.exists(img_path):
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.name = "ScreenTex"
        tex.image = bpy.data.images.load(img_path, check_existing=True)
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m

def mat_acoustic_slat():
    m = bpy.data.materials.new("Mat_Slat")
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.046, 0.032, 0.023, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.62
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 40.0
    n.inputs["Detail"].default_value = 6.0
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 0.48
    mr.inputs["To Max"].default_value = 0.72
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    nt.links.new(n.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
    return m

def build_screen_plane(name, w, h, col, mat):
    bm = bmesh.new()
    v0 = bm.verts.new((-w / 2, 0.0, 0.0))
    v1 = bm.verts.new((w / 2, 0.0, 0.0))
    v2 = bm.verts.new((w / 2, 0.0, h))
    v3 = bm.verts.new((-w / 2, 0.0, h))
    f = bm.faces.new((v0, v1, v2, v3))
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for loop, uv in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        loop[uv_layer].uv = uv
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, col)
    obj.data.materials.append(mat)
    return obj

def configure_eevee(scn, w, h, samples=32):
    scn.render.engine = "BLENDER_EEVEE"
    if hasattr(scn.eevee, "taa_render_samples"):
        scn.eevee.taa_render_samples = samples
    if hasattr(scn.eevee, "use_raytracing"):
        scn.eevee.use_raytracing = True
    scn.view_settings.view_transform = "AgX"
    for lk in ("AgX - Punchy", "AgX - Medium High Contrast", "None"):
        try:
            scn.view_settings.look = lk
            break
        except Exception:
            continue
    scn.view_settings.exposure = -0.65
    scn.render.resolution_x = w
    scn.render.resolution_y = h
    scn.render.resolution_percentage = 100
    scn.render.fps = 60

def build_scene(cfg):
    clear_scene()
    scn = bpy.context.scene
    w, h = [int(x) for x in cfg["res"].split("x")]
    configure_eevee(scn, w, h, int(cfg["samples"]))

    col_env = ensure_collection("Env")
    col_lap = ensure_collection("Laptop")
    col_lights = ensure_collection("Lights")

    m_alu = mat_anodized_aluminum("Mat_Aluminum", (0.026, 0.027, 0.032, 1.0), 0.24, 0.36)
    m_alu_dark = mat_anodized_aluminum("Mat_Aluminum_Dark", (0.012, 0.013, 0.016, 1.0), 0.42, 0.56)
    m_walnut = mat_oiled_walnut()
    m_mat = mat_desk_mat()
    m_key = mat_keycap()
    m_glow = mat_emission("Mat_KeyGlow", (1.0, 0.032, 0.016, 1.0), 3.4)
    m_bezel = mat_bezel_glass()
    m_screen = mat_oled(cfg["screen_img"], strength=1.22)
    m_slat = mat_acoustic_slat()
    m_bias = mat_emission("Mat_WallBias", (1.0, 0.30, 0.07, 1.0), 2.8)

    make_box("Desk_Top", (1.90, 0.92, 0.036), (0.0, 0.08, -0.018), col_env, m_walnut, bevel=0.004, segs=3)
    make_box("Desk_Mat", (0.86, 0.42, 0.003), (0.0, -0.02, 0.0015), col_env, m_mat, bevel=0.0012, segs=2)
    make_box("Wall_Backing", (2.60, 0.02, 1.40), (0.0, 0.55, 0.68), col_env, m_alu_dark, bevel=0.0, segs=1)
    for idx in range(-18, 19):
        make_box(f"Wall_Slat_{idx+18:02d}", (0.036, 0.024, 1.40), (idx * 0.064, 0.528, 0.68), col_env, m_slat, bevel=0.0025, segs=2)
    make_box("Wall_LED_Strip", (1.40, 0.006, 0.008), (0.0, 0.512, 0.022), col_lights, m_bias, bevel=0.001, segs=1)

    z0 = 0.003
    base_w, base_d, base_h = 0.356, 0.244, 0.014
    make_box("Lap_Base", (base_w, base_d, base_h), (0.0, 0.0, z0 + base_h / 2), col_lap, m_alu, bevel=0.0035, segs=4)
    deck_z = z0 + base_h + 0.0002
    make_box("Lap_KeyWell", (0.296, 0.118, 0.0016), (0.0, 0.028, deck_z - 0.0005), col_lap, m_alu_dark, bevel=0.0005, segs=1)
    make_box("Lap_KeyBacklight", (0.256, 0.088, 0.0005), (0.0, 0.032, deck_z + 0.0001), col_lap, m_glow, bevel=0.0, segs=1)

    bm_k = bmesh.new()
    rows = [
        (14, 0.0176, 0.0138, 0.073, 0.0),
        (14, 0.0178, 0.0160, 0.052, 0.003),
        (13, 0.0184, 0.0160, 0.032, 0.006),
        (12, 0.0190, 0.0160, 0.012, 0.009),
    ]
    for cnt, kw, kd, ry, stag in rows:
        total = (cnt - 1) * 0.0200
        for c in range(cnt):
            kx = -total / 2 + c * 0.0200 + (stag - 0.003)
            res = bmesh.ops.create_cube(bm_k, size=1.0)
            bmesh.ops.scale(bm_k, vec=Vector((kw, kd, 0.0038)), verts=res["verts"])
            bmesh.ops.translate(bm_k, vec=Vector((kx, ry, deck_z + 0.0023)), verts=res["verts"])
    for kx, kw in [(-0.125, 0.0265), (-0.092, 0.0225), (-0.065, 0.0225), (0.0, 0.099), (0.067, 0.0225), (0.095, 0.0225), (0.126, 0.0265)]:
        res = bmesh.ops.create_cube(bm_k, size=1.0)
        bmesh.ops.scale(bm_k, vec=Vector((kw, 0.0160, 0.0038)), verts=res["verts"])
        bmesh.ops.translate(bm_k, vec=Vector((kx, -0.009, deck_z + 0.0023)), verts=res["verts"])
    km = bpy.data.meshes.new("Lap_Keys")
    bm_k.to_mesh(km)
    bm_k.free()
    obj_keys = bpy.data.objects.new("Lap_Keys", km)
    link_obj(obj_keys, col_lap)
    add_bevel_wn(obj_keys, width=0.0007, segments=2, angle_deg=35)
    obj_keys.data.materials.append(m_key)

    make_box("Lap_Trackpad", (0.128, 0.082, 0.0008), (0.0, -0.072, deck_z - 0.0001), col_lap, m_bezel, bevel=0.0004, segs=2)

    hinge_y, hinge_z = base_d / 2 - 0.008, z0 + base_h + 0.002
    bm_h = bmesh.new()
    bmesh.ops.create_cone(bm_h, cap_ends=True, cap_tris=False, segments=24, radius1=0.0065, radius2=0.0065, depth=0.258)
    bmesh.ops.rotate(bm_h, matrix=Euler((0, math.pi / 2, 0)).to_matrix(), verts=bm_h.verts)
    hm = bpy.data.meshes.new("Lap_Hinge")
    bm_h.to_mesh(hm)
    bm_h.free()
    obj_h = bpy.data.objects.new("Lap_Hinge", hm)
    obj_h.location = Vector((0.0, hinge_y, hinge_z))
    link_obj(obj_h, col_lap)
    obj_h.data.materials.append(m_alu_dark)

    lid_pivot = bpy.data.objects.new("Lap_LidPivot", None)
    lid_pivot.location = Vector((0.0, hinge_y, hinge_z))
    lid_pivot.rotation_euler = Euler((math.radians(-16.0), 0.0, 0.0), "XYZ")
    link_obj(lid_pivot, col_lap)

    lid_w, lid_h, lid_t = 0.356, 0.214, 0.0062
    make_box("Lap_Lid", (lid_w, lid_t, lid_h), (0.0, lid_t / 2, lid_h / 2), col_lap, m_alu, bevel=0.0024, segs=3).parent = lid_pivot
    make_box("Lap_Bezel", (lid_w - 0.004, 0.0008, lid_h - 0.004), (0.0, -0.0004, lid_h / 2), col_lap, m_bezel, bevel=0.0003, segs=1).parent = lid_pivot
    scr_w = 0.336
    scr_h = scr_w * 9.0 / 16.0
    scr = build_screen_plane("Lap_Screen", scr_w, scr_h, col_lap, m_screen)
    scr.location = Vector((0.0, -0.0010, 0.015))
    scr.parent = lid_pivot

    bpy.context.view_layer.update()
    scr_center = lid_pivot.matrix_world @ Vector((0.0, -0.0010, 0.015 + scr_h / 2))
    scr_normal = (lid_pivot.matrix_world.to_3x3() @ Vector((0.0, -1.0, 0.0))).normalized()

    def add_area(name, loc, rot_deg, energy, sx, sy, color):
        ld = bpy.data.lights.new(name, "AREA")
        ld.shape = "RECTANGLE"; ld.size = sx; ld.size_y = sy; ld.energy = energy; ld.color = color
        lo = bpy.data.objects.new(name, ld)
        lo.location = Vector(loc)
        lo.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
        link_obj(lo, col_lights)
        return lo

    add_area("Light_KeyStrip", (0.05, -0.28, 0.72), (24, 0, -10), 3.6, 0.85, 0.14, (0.94, 0.96, 1.0))
    add_area("Light_RimR", (0.62, 0.24, 0.42), (55, 0, 128), 2.8, 0.50, 0.12, (0.74, 0.84, 1.0))
    add_area("Light_WallBias", (0.0, 0.44, 0.065), (-102, 0, 0), 4.2, 1.15, 0.04, (1.0, 0.34, 0.08))
    add_area("Light_ScreenSpill", tuple(scr_center + scr_normal * 0.025), (-125, 0, 0), 0.95, 0.28, 0.14, (1.0, 0.06, 0.03))

    world = bpy.data.worlds.new("StudioWorld")
    scn.world = world
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.008, 0.009, 0.013, 1.0)
    bg.inputs["Strength"].default_value = 0.09

    cam_target = bpy.data.objects.new("Cam_Target", None)
    cam_target.location = scr_center
    link_obj(cam_target, col_lights)

    cam_data = bpy.data.cameras.new("MainCam")
    cam_data.lens = 32.0; cam_data.sensor_width = 36.0; cam_data.clip_start = 0.01; cam_data.clip_end = 20.0
    cam_data.dof.use_dof = True; cam_data.dof.focus_object = cam_target; cam_data.dof.aperture_fstop = 2.8
    cam = bpy.data.objects.new("MainCam", cam_data)
    link_obj(cam, col_lights)
    scn.camera = cam
    tr = cam.constraints.new("TRACK_TO")
    tr.target = cam_target; tr.track_axis = "TRACK_NEGATIVE_Z"; tr.up_axis = "UP_Y"

    pose_base = scr_center + scr_normal * 0.92 + Vector((-0.16, 0.0, -0.05))
    pose_mid = scr_center + scr_normal * 0.56 + Vector((-0.035, 0.0, -0.012))
    pose_dive = scr_center + scr_normal * 0.195

    scn["pose_base"] = list(pose_base)
    scn["pose_mid"] = list(pose_mid)
    scn["pose_dive"] = list(pose_dive)
    cam.location = pose_base

    os.makedirs(os.path.dirname(os.path.abspath(cfg["blend"])), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(cfg["blend"]))
    print(f"[blender] Saved {cfg['blend']}")

def set_bez(obj):
    act = obj.animation_data and obj.animation_data.action
    if not act: return
    if hasattr(act, "fcurves"):
        for fc in act.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = "BEZIER"
    elif hasattr(act, "layers"):
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    for fc in cb.fcurves:
                        for kp in fc.keyframe_points: kp.interpolation = "BEZIER"

def swap_screen(path, is_video=False, frame_dur=240, strength=1.22):
    mat = bpy.data.materials.get("Mat_OLED")
    if not mat: return
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Emission Strength"].default_value = strength
    if not path or not os.path.exists(path): return
    tex = nt.nodes.get("ScreenTex") or nt.nodes.new("ShaderNodeTexImage")
    tex.name = "ScreenTex"
    img = bpy.data.images.load(path, check_existing=False)
    tex.image = img
    if is_video:
        tex.image_user.use_auto_refresh = True
        tex.image_user.frame_duration = frame_dur
        tex.image_user.frame_start = 1
        tex.image_user.frame_offset = 0
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

def render_anim(cfg, mode):
    scn = bpy.context.scene
    w, h = [int(x) for x in cfg["res"].split("x")]
    configure_eevee(scn, w, h, int(cfg["samples"]))

    cam = bpy.data.objects["MainCam"]
    spill = bpy.data.objects["Light_ScreenSpill"]
    wall = bpy.data.objects["Light_WallBias"]
    key_em = bpy.data.materials["Mat_KeyGlow"].node_tree.nodes["KeyEmission"]
    scr_bsdf = next(n for n in bpy.data.materials["Mat_OLED"].node_tree.nodes if n.type == "BSDF_PRINCIPLED")

    pose_base = Vector(scn["pose_base"])
    pose_mid = Vector(scn["pose_mid"])
    pose_dive = Vector(scn["pose_dive"])

    for o in (cam, cam.data, spill, wall):
        o.animation_data_clear()
    bpy.data.materials["Mat_KeyGlow"].node_tree.animation_data_clear()
    bpy.data.materials["Mat_OLED"].node_tree.animation_data_clear()

    if mode == "intro":
        # 144 frames = 2.40s @ 60fps: dark quiet glow -> cursors ignite deck -> dives into OLED glass!
        scn.frame_start = 0; scn.frame_end = 143
        swap_screen(cfg["screen_vid"], is_video=True, frame_dur=300, strength=0.72)

        cam.location = pose_base; cam.keyframe_insert("location", frame=0)
        cam.location = pose_mid; cam.keyframe_insert("location", frame=80)
        cam.location = pose_dive; cam.keyframe_insert("location", frame=143)
        set_bez(cam)
        cam.data.lens = 32.0; cam.data.keyframe_insert("lens", frame=0)
        cam.data.lens = 48.0; cam.data.keyframe_insert("lens", frame=143)

        key_em.inputs["Strength"].default_value = 0.85; key_em.inputs["Strength"].keyframe_insert("default_value", frame=0)
        key_em.inputs["Strength"].default_value = 4.20; key_em.inputs["Strength"].keyframe_insert("default_value", frame=52)
        key_em.inputs["Strength"].default_value = 3.20; key_em.inputs["Strength"].keyframe_insert("default_value", frame=143)

        scr_bsdf.inputs["Emission Strength"].default_value = 0.65; scr_bsdf.inputs["Emission Strength"].keyframe_insert("default_value", frame=0)
        scr_bsdf.inputs["Emission Strength"].default_value = 1.40; scr_bsdf.inputs["Emission Strength"].keyframe_insert("default_value", frame=58)
        scr_bsdf.inputs["Emission Strength"].default_value = 1.25; scr_bsdf.inputs["Emission Strength"].keyframe_insert("default_value", frame=143)

        spill.data.energy = 0.25; spill.data.keyframe_insert("energy", frame=0)
        spill.data.energy = 1.30; spill.data.keyframe_insert("energy", frame=58)
        spill.data.energy = 0.95; spill.data.keyframe_insert("energy", frame=143)

        wall.data.energy = 2.8; wall.data.keyframe_insert("energy", frame=0)
        wall.data.energy = 5.2; wall.data.keyframe_insert("energy", frame=75)
        wall.data.energy = 4.2; wall.data.keyframe_insert("energy", frame=143)
        out_dir = os.path.join(cfg["out"], "intro_frames")
    else:
        # outro: 180 frames = 3.00s @ 60fps: pulls straight out from DESIGN IT. SHIP IT. -> exact Frame 0 pose & glow!
        scn.frame_start = 0; scn.frame_end = 179
        swap_screen(cfg["outro_img"], is_video=False, strength=1.25)

        cam.location = pose_dive; cam.keyframe_insert("location", frame=0)
        cam.location = pose_mid; cam.keyframe_insert("location", frame=64)
        cam.location = pose_base; cam.keyframe_insert("location", frame=179)
        set_bez(cam)
        cam.data.lens = 48.0; cam.data.keyframe_insert("lens", frame=0)
        cam.data.lens = 32.0; cam.data.keyframe_insert("lens", frame=179)

        key_em.inputs["Strength"].default_value = 3.20; key_em.inputs["Strength"].keyframe_insert("default_value", frame=0)
        key_em.inputs["Strength"].default_value = 2.10; key_em.inputs["Strength"].keyframe_insert("default_value", frame=105)
        key_em.inputs["Strength"].default_value = 0.85; key_em.inputs["Strength"].keyframe_insert("default_value", frame=179)

        scr_bsdf.inputs["Emission Strength"].default_value = 1.25; scr_bsdf.inputs["Emission Strength"].keyframe_insert("default_value", frame=0)
        scr_bsdf.inputs["Emission Strength"].default_value = 0.98; scr_bsdf.inputs["Emission Strength"].keyframe_insert("default_value", frame=110)
        scr_bsdf.inputs["Emission Strength"].default_value = 0.65; scr_bsdf.inputs["Emission Strength"].keyframe_insert("default_value", frame=179)

        spill.data.energy = 0.95; spill.data.keyframe_insert("energy", frame=0)
        spill.data.energy = 0.25; spill.data.keyframe_insert("energy", frame=179)

        wall.data.energy = 4.2; wall.data.keyframe_insert("energy", frame=0)
        wall.data.energy = 2.8; wall.data.keyframe_insert("energy", frame=179)
        out_dir = os.path.join(cfg["out"], "outro_frames")

    os.makedirs(out_dir, exist_ok=True)
    if cfg["start_frame"] != "":
        scn.frame_start = int(cfg["start_frame"])
    if cfg["end_frame"] != "":
        scn.frame_end = int(cfg["end_frame"])
    scn.render.image_settings.file_format = "PNG"
    scn.render.image_settings.color_mode = "RGB"
    scn.render.filepath = os.path.join(out_dir, "f_")
    bpy.ops.render.render(animation=True)
    print(f"[blender] DONE {mode} ({scn.frame_start}..{scn.frame_end}) -> {out_dir}")

def main():
    cfg = parse_args()
    if cfg["mode"] == "build":
        build_scene(cfg)
    elif cfg["mode"] in ("intro", "outro"):
        bpy.ops.wm.open_mainfile(filepath=os.path.abspath(cfg["blend"]))
        render_anim(cfg, cfg["mode"])
    else:
        raise ValueError(cfg["mode"])

if __name__ == "__main__":
    main()
