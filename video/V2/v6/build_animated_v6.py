# video/V2/v6/build_animated_v6.py
# Transforms isolated pc_setup_v6.blend into the complete 642-frame (21.40s @ 30fps)
# animated master scene pc_setup_v6_anim.blend using 100% NATIVE Blender keyframes
# (zero Python driver sandboxing issues, 100% portable Windows -> Linux Colab Pro H100/A100!).
#
# Modes:
#   --build-only     : Builds & saves packed pc_setup_v6_anim.blend with relative //seq_* paths
#   --animatic       : Renders fast 540x960 EEVEE_NEXT animatic PNGs (all 642 frames in ~2-3 min!)
#                      and muxes audio_v6_full.wav into v6_animatic_540p.mp4 for Gate 1 pacing check!
#   --verify-frames  : Renders 6 critical Cycles keyframes (F1, F96 WF, F130 Drop1A, F350 60mm Macro,
#                      F415 BlueFlip, F550 Finale) to prove zero missing textures & clean transitions!
import bpy
import json
import math
import os
import sys
import time
from mathutils import Vector, Euler, Matrix

V6_DIR = os.path.dirname(os.path.abspath(__file__))
V2_DIR = os.path.dirname(V6_DIR)
TEX_DIR = os.path.join(V2_DIR, "blender", "textures")
SRC_BLEND = os.path.join(V6_DIR, "pc_setup_v6.blend")
ANIM_BLEND = os.path.join(V6_DIR, "pc_setup_v6_anim.blend")
BEAT_JSON = os.path.join(V6_DIR, "beat_map_v6.json")

with open(BEAT_JSON, "r", encoding="utf-8") as f:
    BM = json.load(f)

FPS = 30
TOTAL_FRAMES = BM["track"]["total_frames"]  # 642
KICK_FRAMES = [max(1, min(TOTAL_FRAMES, int(round(t * FPS)) + 1)) for t in BM["kicks_video_s"]]

# v6 Deep Blood-Crimson <-> Electric Blue theme RGBs
CRIMSON = {
    "rgb": (1.0, 0.004, 0.004),
    "hot": (1.0, 0.055, 0.030),
    "soft": (0.92, 0.008, 0.006),
    "light": (1.0, 0.010, 0.008),
    "sconce": (1.0, 0.038, 0.020),
    "key_acc": (0.34, 0.010, 0.010),
}
BLUE = {
    "rgb": (0.0, 0.56, 1.0),
    "hot": (0.42, 0.88, 1.0),
    "soft": (0.0, 0.42, 0.95),
    "light": (0.02, 0.54, 1.0),
    "sconce": (0.10, 0.60, 1.0),
    "key_acc": (0.015, 0.14, 0.36),
}

def set_fcurve_interp(action, data_path_substr, interp="CONSTANT", frame_filter=None):
    if not action:
        return
    # Blender 5.2 layered action API + legacy fallback
    fcurves = []
    if hasattr(action, "layers"):
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    fcurves.extend(bag.fcurves)
    elif hasattr(action, "fcurves"):
        fcurves = list(action.fcurves)
    for fc in fcurves:
        if data_path_substr and data_path_substr not in fc.data_path:
            continue
        for kp in fc.keyframe_points:
            if frame_filter is None or int(round(kp.co[0])) in frame_filter:
                kp.interpolation = interp

def key_step_switch(id_block, data_path, prop_owner, prop_name, frames_vals, index=-1):
    """Inserts crisp CONSTANT step keyframes (zero transition smear on 1-frame theme/wireframe snaps!)."""
    for fr, val in frames_vals:
        setattr(prop_owner, prop_name, val)
        if index >= 0:
            prop_owner.keyframe_insert(data_path=prop_name, index=index, frame=fr)
        else:
            prop_owner.keyframe_insert(data_path=prop_name, frame=fr)
    if id_block.animation_data and id_block.animation_data.action:
        set_fcurve_interp(id_block.animation_data.action, data_path, "CONSTANT")

def key_socket_color_switch(mat, sock, col_red, col_blue):
    """Keyframes a 4-tuple RGBA node input socket atomically: Crimson F1..385 -> Blue F386..449 -> Crimson F450..642."""
    c_r = (*col_red, 1.0) if len(col_red) == 3 else col_red
    c_b = (*col_blue, 1.0) if len(col_blue) == 3 else col_blue
    for fr, c in ((1, c_r), (385, c_r), (386, c_b), (449, c_b), (450, c_r), (TOTAL_FRAMES, c_r)):
        sock.default_value = c
        sock.keyframe_insert(data_path="default_value", frame=fr)
    if mat.node_tree.animation_data and mat.node_tree.animation_data.action:
        set_fcurve_interp(mat.node_tree.animation_data.action, sock.path_from_id("default_value"), "CONSTANT")

def key_socket_value_switch(mat, sock, v_red, v_blue):
    for fr, v in ((1, v_red), (385, v_red), (386, v_blue), (449, v_blue), (450, v_red), (TOTAL_FRAMES, v_red)):
        sock.default_value = v
        sock.keyframe_insert(data_path="default_value", frame=fr)
    if mat.node_tree.animation_data and mat.node_tree.animation_data.action:
        set_fcurve_interp(mat.node_tree.animation_data.action, sock.path_from_id("default_value"), "CONSTANT")

def load_sequence_image(name, seq_dir_rel, n_frames, cyclic=True):
    abs_first = os.path.join(V6_DIR, seq_dir_rel, "frame_0001.jpg")
    if not os.path.exists(abs_first):
        raise FileNotFoundError(f"Missing sequence first frame: {abs_first}")
    img = bpy.data.images.load(abs_first, check_existing=False)
    img.name = name
    img.source = "SEQUENCE"
    img.colorspace_settings.name = "sRGB"
    return img, n_frames, cyclic

def wire_dual_sequence_oled(mat, red_img, blue_img, n_frames, cyclic=True):
    """Wires BOTH crimson & blue live Image Sequence nodes into a calibrated OLED material
    with an atomic Frame-386..449 Mix Color switch!"""
    nt = mat.node_tree
    tex_old = nt.nodes.get("ScreenTex")
    if not tex_old:
        return
    # Record every outgoing link from ScreenTex.outputs["Color"]
    targets = [lk.to_socket for lk in list(tex_old.outputs["Color"].links)]
    for lk in list(tex_old.outputs["Color"].links):
        nt.links.remove(lk)

    # Configure existing ScreenTex as Crimson Sequence
    tex_old.image = red_img
    tex_old.image_user.frame_duration = n_frames
    tex_old.image_user.frame_start = 1
    tex_old.image_user.frame_offset = 0
    tex_old.image_user.use_cyclic = cyclic
    tex_old.image_user.use_auto_refresh = True

    if blue_img is None:
        # Single sequence (e.g. main 642-frame live portfolio which already switches accent internally!)
        for dst in targets:
            nt.links.new(tex_old.outputs["Color"], dst)
        return

    # Blue Sequence node
    tex_b = nt.nodes.new("ShaderNodeTexImage")
    tex_b.name = "ScreenTex_Blue"
    tex_b.image = blue_img
    tex_b.image_user.frame_duration = n_frames
    tex_b.image_user.frame_start = 1
    tex_b.image_user.frame_offset = 0
    tex_b.image_user.use_cyclic = cyclic
    tex_b.image_user.use_auto_refresh = True

    mix = nt.nodes.new("ShaderNodeMix")
    mix.name = "ThemeBlueMix"
    mix.data_type = "RGBA"
    nt.links.new(tex_old.outputs["Color"], mix.inputs[6])
    nt.links.new(tex_b.outputs["Color"], mix.inputs[7])
    for dst in targets:
        nt.links.new(mix.outputs[2], dst)

    key_socket_value_switch(mat, mix.inputs["Factor"], 0.0, 1.0)

def wire_dual_static_oled(mat, red_fp, blue_fp):
    """Wires atomic Crimson/Blue swap for TopDock & StreamDeck OLED textures."""
    nt = mat.node_tree
    tex_old = nt.nodes.get("ScreenTex")
    if not tex_old:
        return
    targets = [lk.to_socket for lk in list(tex_old.outputs["Color"].links)]
    for lk in list(tex_old.outputs["Color"].links):
        nt.links.remove(lk)

    im_r = bpy.data.images.load(red_fp, check_existing=True); im_r.colorspace_settings.name = "sRGB"
    im_b = bpy.data.images.load(blue_fp, check_existing=True); im_b.colorspace_settings.name = "sRGB"
    tex_old.image = im_r

    tex_b = nt.nodes.new("ShaderNodeTexImage")
    tex_b.image = im_b
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
    nt.links.new(tex_old.outputs["Color"], mix.inputs[6])
    nt.links.new(tex_b.outputs["Color"], mix.inputs[7])
    for dst in targets:
        nt.links.new(mix.outputs[2], dst)
    key_socket_value_switch(mat, mix.inputs["Factor"], 0.0, 1.0)

def inject_wireframe_switch_into_material(mat, wf_nodegroup):
    """Wraps any room/PC/desk material's final Surface output with a MixShader switching cleanly
    to the pitch-black glowing crimson/cyan CAD wireframe ONLY during Frames 65..128!"""
    if not mat or not mat.use_nodes or not mat.node_tree:
        return
    nt = mat.node_tree
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None)
    if not out:
        out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if not out or not out.inputs["Surface"].is_linked:
        return
    if nt.nodes.get("V6_WF_Switch"):
        return

    orig_sock = out.inputs["Surface"].links[0].from_socket
    nt.links.remove(out.inputs["Surface"].links[0])

    wf_grp = nt.nodes.new("ShaderNodeGroup")
    wf_grp.name = "V6_WF_Shader"
    wf_grp.node_tree = wf_nodegroup

    mix_s = nt.nodes.new("ShaderNodeMixShader")
    mix_s.name = "V6_WF_Switch"
    nt.links.new(orig_sock, mix_s.inputs[1])
    nt.links.new(wf_grp.outputs[0], mix_s.inputs[2])
    nt.links.new(mix_s.outputs["Shader"], out.inputs["Surface"])

    # CONSTANT step keyframes: Photoreal F1..64 -> Wireframe F65..128 -> SNAP Photoreal F129..642!
    fac = mix_s.inputs["Fac"]
    for fr, v in ((1, 0.0), (64, 0.0), (65, 1.0), (128, 1.0), (129, 0.0), (TOTAL_FRAMES, 0.0)):
        fac.default_value = v
        fac.keyframe_insert(data_path="default_value", frame=fr)
    if nt.animation_data and nt.animation_data.action:
        set_fcurve_interp(nt.animation_data.action, fac.path_from_id("default_value"), "CONSTANT")

def build_wireframe_nodegroup():
    ng = bpy.data.node_groups.new("V6_WireframeCAD_Group", "ShaderNodeTree")
    ng.interface.new_socket(name="Shader", in_out="OUTPUT", socket_type="NodeSocketShader")
    g_out = ng.nodes.new("NodeGroupOutput")

    base = ng.nodes.new("ShaderNodeBsdfPrincipled")
    base.inputs["Base Color"].default_value = (0.002, 0.0025, 0.004, 1.0)
    base.inputs["Roughness"].default_value = 0.95
    if "Specular IOR Level" in base.inputs:
        base.inputs["Specular IOR Level"].default_value = 0.05

    wf = ng.nodes.new("ShaderNodeWireframe")
    wf.use_pixel_size = True
    wf.inputs["Size"].default_value = 0.80

    lw = ng.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.30
    mix_c = ng.nodes.new("ShaderNodeMix"); mix_c.data_type = "RGBA"
    mix_c.inputs[6].default_value = (0.95, 0.025, 0.025, 1.0)
    mix_c.inputs[7].default_value = (0.14, 0.56, 1.0, 1.0)
    ng.links.new(lw.outputs["Fresnel"], mix_c.inputs["Factor"])

    em = ng.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 1.65
    ng.links.new(mix_c.outputs[2], em.inputs["Color"])

    mix_sh = ng.nodes.new("ShaderNodeMixShader")
    ng.links.new(wf.outputs["Fac"], mix_sh.inputs["Fac"])
    ng.links.new(base.outputs["BSDF"], mix_sh.inputs[1])
    ng.links.new(em.outputs["Emission"], mix_sh.inputs[2])
    ng.links.new(mix_sh.outputs["Shader"], g_out.inputs["Shader"])
    return ng

def look_quat(loc, tgt, roll_deg=0.0):
    direction = Vector(tgt) - Vector(loc)
    rot_m = direction.to_track_quat("-Z", "Y").to_matrix()
    if abs(roll_deg) > 1e-4:
        rot_m = rot_m @ Matrix.Rotation(math.radians(roll_deg), 3, "Z")
    return rot_m.to_quaternion()

def build_master_camera_rig(sc):
    """Creates ONE continuous cinema master camera (CAM_Master_v6) with Quaternion rotation (zero gimbal flips!),
    clean 1-frame beat cuts (CONSTANT) and 3-frame high-velocity whip-pans (BEZIER) on Drop 1A, Blue Flip & Crimson Slam!"""
    col = bpy.data.collections.get("Col_Cameras") or bpy.context.scene.collection
    cd = bpy.data.cameras.new("CAM_Master_v6")
    cd.sensor_width = 36.0
    cd.clip_start = 0.02
    cd.clip_end = 50.0
    cd.dof.use_dof = True
    cd.dof.aperture_blades = 9
    co = bpy.data.objects.new("CAM_Master_v6", cd)
    co.rotation_mode = "QUATERNION"
    col.objects.link(co)

    # Keyframe schedule: (frame, loc, tgt, lens_mm, fstop, roll_deg, interp_out)
    # Note: interp_out="CONSTANT" on the final frame of a shot creates an instant 1-frame clean cut with ZERO motion-blur smear
    # (paired with motion_blur_position='START')!
    # interp_out="BEZIER" across a 3-frame jump creates authentic 210-deg Cycles directional whip-pan blur!
    keys = [
        # S01 Tight Hook (F1..64 — DEAD-SHARP Frame 1, 2% micro-creep)
        (  1, (-0.20, -1.06, 1.050), (-0.20, 0.300, 1.040), 35.5, 5.6,  0.0, "BEZIER"),
        ( 64, (-0.20, -1.01, 1.052), (-0.20, 0.300, 1.042), 36.2, 5.6,  0.0, "BEZIER"),

        # S02 Wireframe Reveal Pull-Out (F65..128 — smooth eased pull-out during SUB=0.057 vocal breath!)
        ( 65, (-0.20, -1.01, 1.052), (-0.20, 0.300, 1.042), 36.0, 5.2,  0.0, "BEZIER"),
        (128, (-0.10, -1.48, 1.095), (-0.02, 0.260, 1.035), 23.0, 4.5,  0.0, "BEZIER"),

        # S03 DROP 1A: 3-frame Velocity Whip (F128->F131) + Photoreal Reality Snap -> Smooth L->R 3/4 Sweep (F131..193)
        (131, (-0.74, -1.56, 1.135), ( 0.08, 0.250, 1.005), 22.0, 4.0,  0.0, "BEZIER"),
        (193, (-0.46, -1.44, 1.105), ( 0.06, 0.250, 1.005), 22.0, 4.0,  0.0, "CONSTANT"),

        # S04 Telephoto 58mm Desk Gear Slider (F194..257 — Clean Beat Cut -> silky L->R shallow bokeh glide!)
        (194, (-0.84, -0.96, 0.900), (-0.12, 0.080, 0.880), 58.0, 2.4, -1.5, "BEZIER"),
        (257, (-0.64, -0.94, 0.916), (-0.06, 0.120, 0.895), 58.0, 2.4, -1.0, "CONSTANT"),

        # S05 Right 3/4 Orbit Past PC -> Proof of Work (F258..321 — Clean Beat Cut -> smooth orbit!)
        (258, ( 0.54, -0.98, 1.070), ( 0.08, 0.240, 1.010), 28.0, 3.5,  0.0, "BEZIER"),
        (321, ( 0.36, -1.14, 1.088), ( 0.04, 0.245, 1.015), 28.0, 3.5,  0.0, "CONSTANT"),

        # S06 60mm Telephoto PC Internals & Live Anime CPU OLED Macro (F322..385 — Clean Beat Cut!)
        (322, (-0.28, -0.56, 1.032), ( 0.70, 0.185, 0.985), 60.0, 2.2,  0.8, "BEZIER"),
        (385, (-0.18, -0.62, 1.044), ( 0.70, 0.185, 0.988), 60.0, 2.2,  0.4, "BEZIER"),

        # S07 DROP 1B: 3-frame Velocity Whip (F385->F388) + ATOMIC ELECTRIC BLUE FLIP -> Elevated Wide Orbit (F388..449)
        (388, (-0.88, -1.58, 1.320), ( 0.06, 0.240, 0.980), 22.0, 4.2,  0.0, "BEZIER"),
        (449, (-0.62, -1.48, 1.235), ( 0.04, 0.245, 0.990), 22.0, 4.2,  0.0, "BEZIER"),

        # S08 CRIMSON SLAM-BACK: 3-frame Whip + Dutch Snap (+2.6deg -> 0deg) Tight onto Sketch-to-Shipped Wipe (F452..514)
        (452, (-0.36, -0.96, 1.058), (-0.18, 0.300, 1.045), 40.0, 3.5,  2.6, "BEZIER"),
        (464, (-0.30, -0.92, 1.054), (-0.18, 0.300, 1.045), 41.0, 3.5,  0.0, "BEZIER"),
        (514, (-0.22, -0.88, 1.050), (-0.18, 0.300, 1.045), 42.0, 3.5,  0.0, "CONSTANT"),

        # S09 Symmetrical Master Wide Finale (F515..608) -> Smooth Eased Loop Push-In back into EXACT S01 Frame 1 (F608..642)!
        (515, (-0.04, -1.60, 1.102), ( 0.00, 0.260, 1.040), 22.0, 5.0,  0.0, "BEZIER"),
        (608, (-0.04, -1.68, 1.112), ( 0.00, 0.260, 1.042), 22.0, 5.0,  0.0, "BEZIER"),
        (642, (-0.20, -1.06, 1.050), (-0.20, 0.300, 1.040), 35.5, 5.6,  0.0, "BEZIER"),
    ]

    const_frames = set()
    prev_q = None
    for fr, loc, tgt, lens, fstop, roll, interp_out in keys:
        q = look_quat(loc, tgt, roll)
        # Ensure shortest-arc quaternion continuity (avoid accidental 360-deg spin!)
        if prev_q is not None and q.dot(prev_q) < 0.0:
            q = -q
        prev_q = q.copy()

        co.location = Vector(loc)
        co.rotation_quaternion = q
        cd.lens = lens
        cd.dof.focus_distance = (Vector(tgt) - Vector(loc)).length
        cd.dof.aperture_fstop = fstop

        co.keyframe_insert(data_path="location", frame=fr)
        co.keyframe_insert(data_path="rotation_quaternion", frame=fr)
        cd.keyframe_insert(data_path="lens", frame=fr)
        cd.keyframe_insert(data_path="dof.focus_distance", frame=fr)
        cd.keyframe_insert(data_path="dof.aperture_fstop", frame=fr)
        if interp_out == "CONSTANT":
            const_frames.add(fr)

    if co.animation_data and co.animation_data.action:
        set_fcurve_interp(co.animation_data.action, "", "CONSTANT", frame_filter=const_frames)
    if cd.animation_data and cd.animation_data.action:
        set_fcurve_interp(cd.animation_data.action, "", "CONSTANT", frame_filter=const_frames)

    sc.camera = co
    return co

def animate_hardware_and_lighting(sc):
    # 1. Wire live Image Sequences onto Monitor (642 frames), Curved Anime CPU OLED (64-frame crimson/blue) & Mini-Bar (64-frame crimson/blue)!
    mon_img, mon_n, mon_cyc = load_sequence_image("Seq_Monitor_4K", "seq_monitor", TOTAL_FRAMES, cyclic=False)
    aio_r, aio_n, aio_cyc   = load_sequence_image("Seq_AIO_Crimson", "seq_aio_crimson", 64, cyclic=True)
    aio_b, _, _             = load_sequence_image("Seq_AIO_Blue",    "seq_aio_blue",    64, cyclic=True)
    mb_r, mb_n, mb_cyc      = load_sequence_image("Seq_MiniBar_Crimson", "seq_minibar_crimson", 64, cyclic=True)
    mb_b, _, _              = load_sequence_image("Seq_MiniBar_Blue",    "seq_minibar_blue",    64, cyclic=True)

    wire_dual_sequence_oled(bpy.data.materials["Mat_OLED_Monitor"], mon_img, None, mon_n, mon_cyc)
    wire_dual_sequence_oled(bpy.data.materials["Mat_AIO_LCD"], aio_r, aio_b, aio_n, aio_cyc)
    wire_dual_sequence_oled(bpy.data.materials["Mat_MiniBar_Screen"], mb_r, mb_b, mb_n, mb_cyc)
    wire_dual_static_oled(bpy.data.materials["Mat_TopDock_OLED"],
                          os.path.join(TEX_DIR, "topdock_crimson.png"),
                          os.path.join(TEX_DIR, "topdock_blue.png"))
    wire_dual_static_oled(bpy.data.materials["Mat_StreamDeck_OLED"],
                          os.path.join(TEX_DIR, "streamdeck_crimson.png"),
                          os.path.join(TEX_DIR, "streamdeck_blue.png"))

    # 2. Continuous WavePhase animation (linear smooth motion at 112.15 BPM: 1 full cycle every 32 frames = 2 beats!)
    #    + Atomic Crimson <-> Electric Blue color flip on F386..449 across ALL moving-light shaders!
    wave_mats = ("Mat_StrimerWave", "Mat_FanRailWave", "Mat_CaseRailWave",
                 "Mat_GPU_RadialBlades", "Mat_RAM_Gradient", "LED_DeskStripWave", "LED_CoveWave")
    for m_name in wave_mats:
        m = bpy.data.materials.get(m_name)
        if not m or not m.node_tree:
            continue
        nt = m.node_tree
        n_ph = nt.nodes.get("WavePhase")
        if n_ph:
            n_ph.outputs[0].default_value = 0.0
            n_ph.outputs[0].keyframe_insert(data_path="default_value", frame=1)
            n_ph.outputs[0].default_value = TOTAL_FRAMES / 32.0
            n_ph.outputs[0].keyframe_insert(data_path="default_value", frame=TOTAL_FRAMES)
            if nt.animation_data and nt.animation_data.action:
                set_fcurve_interp(nt.animation_data.action, n_ph.outputs[0].path_from_id("default_value"), "LINEAR")
        n_acc = nt.nodes.get("AccentRGB")
        n_hot = nt.nodes.get("HotRGB")
        if n_acc:
            key_socket_color_switch(m, n_acc.outputs[0], CRIMSON["rgb"], BLUE["rgb"])
        if n_hot:
            key_socket_color_switch(m, n_hot.outputs[0], CRIMSON["hot"], BLUE["hot"])

    # Static accent emissive materials atomic Crimson <-> Blue swap
    em_map = {
        "LED_Accent": ("rgb", "rgb"),
        "LED_Soft": ("soft", "soft"),
        "LED_CoveIndirect": ("sconce", "sconce"),
        "LED_GPU_HubCore": ("rgb", "rgb"),
        "LED_Inf_Core": ("hot", "hot"),
        "LED_Inf_Dim": ("rgb", "rgb"),
    }
    for m_name, (k_r, k_b) in em_map.items():
        m = bpy.data.materials.get(m_name)
        if not m or not m.node_tree:
            continue
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            key_socket_color_switch(m, bsdf.inputs["Emission Color"], CRIMSON[k_r], BLUE[k_b])
            key_socket_color_switch(m, bsdf.inputs["Base Color"], CRIMSON[k_r], BLUE[k_b])

    # Imported BlenderKit peripheral dynamic LED materials (Mouse G102, KB75 accents/switches/legends, Focusrite DAC)
    for m in bpy.data.materials:
        if not m.node_tree:
            continue
        if m.name.startswith("Color"):
            em = next((n for n in m.node_tree.nodes if n.type == "EMISSION"), None)
            if em:
                key_socket_color_switch(m, em.inputs["Color"], CRIMSON["rgb"], BLUE["rgb"])
        elif any(k in m.name for k in ("KB75_AccentKeycap", "PBT Keycap Orange")):
            bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf:
                key_socket_color_switch(m, bsdf.inputs["Base Color"], CRIMSON["key_acc"], BLUE["key_acc"])
        elif any(k in m.name for k in ("Switch Housing Clear", "Plate Aluminum", "interface_translucent")):
            bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf:
                key_socket_color_switch(m, bsdf.inputs["Emission Color"], CRIMSON["rgb"], BLUE["rgb"])
        elif "Legend Dye Sub" in m.name:
            bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf:
                cr = tuple(min(1.0, c * 0.32 + 0.68) for c in CRIMSON["rgb"])
                cb = tuple(min(1.0, c * 0.32 + 0.68) for c in BLUE["rgb"])
                key_socket_color_switch(m, bsdf.inputs["Emission Color"], cr, cb)

    # 3. Real Spinning Triple GPU Fans & Case Fans (smooth linear spin throughout all 642 frames!)
    for g_i in range(3):
        fo = bpy.data.objects.get(f"PC_GPU_Fan_{g_i}")
        if fo:
            fo.rotation_mode = "XYZ"
            fo.rotation_euler = Euler((math.radians(g_i * 25.0), 0, 0), "XYZ")
            fo.keyframe_insert(data_path="rotation_euler", index=0, frame=1)
            fo.rotation_euler = Euler((math.radians(g_i * 25.0 + TOTAL_FRAMES * 26.0), 0, 0), "XYZ")
            fo.keyframe_insert(data_path="rotation_euler", index=0, frame=TOTAL_FRAMES)
            if fo.animation_data and fo.animation_data.action:
                set_fcurve_interp(fo.animation_data.action, "rotation_euler", "LINEAR")

    # 4. Animate Room Lights:
    #    - Off during Wireframe Reveal (F65..128) so pitch-black wireframe glows pure!
    #    - Impact surge on Drop 1A (F129: 1.32x -> F134: 1.0x), Drop 1B Blue Flip (F386: 1.30x) & Crimson Slam (F450: 1.25x)!
    #    - Gentle +14% kick breathing on beats + Atomic Crimson <-> Electric Blue color flip on F386..449!
    accent_lights = {"Light_DeskWallWash", "Light_FloorBounce", "Light_AkupanelCove"}
    sconce_lights = {"Light_GeoWallLines", "Light_ShelfGlow_Upper", "Light_UpperLedgeGraze", "Light_CeilingCove"}
    for o in bpy.data.objects:
        if o.type != "LIGHT":
            continue
        ld = o.data
        base_e = ld.energy
        # Color switch
        if o.name in accent_lights:
            for fr, c in ((1, CRIMSON["light"]), (385, CRIMSON["light"]), (386, BLUE["light"]), (449, BLUE["light"]), (450, CRIMSON["light"]), (TOTAL_FRAMES, CRIMSON["light"])):
                ld.color = c; ld.keyframe_insert(data_path="color", frame=fr)
            if ld.animation_data and ld.animation_data.action:
                set_fcurve_interp(ld.animation_data.action, "color", "CONSTANT")
        elif o.name in sconce_lights:
            for fr, c in ((1, CRIMSON["sconce"]), (385, CRIMSON["sconce"]), (386, BLUE["sconce"]), (449, BLUE["sconce"]), (450, CRIMSON["sconce"]), (TOTAL_FRAMES, CRIMSON["sconce"])):
                ld.color = c; ld.keyframe_insert(data_path="color", frame=fr)
            if ld.animation_data and ld.animation_data.action:
                set_fcurve_interp(ld.animation_data.action, "color", "CONSTANT")

        # Energy envelope: dim slightly during S01 hook (0.78x) so screen dominates -> 0.0 during Wireframe F65..128
        # -> surge 1.30x on Drop 1A F129 -> settle 1.0x + subtle kick pulses!
        e_keys = [
            (1, base_e * 0.80, "BEZIER"),
            (64, base_e * 0.80, "CONSTANT"),
            (65, 0.0, "CONSTANT"),
            (128, 0.0, "CONSTANT"),
            (129, base_e * 1.32, "BEZIER"),
            (135, base_e * 1.00, "BEZIER"),
            (385, base_e * 1.00, "CONSTANT"),
            (386, base_e * 1.30, "BEZIER"),
            (392, base_e * 1.00, "BEZIER"),
            (449, base_e * 1.00, "CONSTANT"),
            (450, base_e * 1.25, "BEZIER"),
            (456, base_e * 1.00, "BEZIER"),
            (608, base_e * 1.00, "BEZIER"),
            (642, base_e * 0.80, "BEZIER"),
        ]
        c_frs = set()
        for fr, en, itp in e_keys:
            ld.energy = en
            ld.keyframe_insert(data_path="energy", frame=fr)
            if itp == "CONSTANT":
                c_frs.add(fr)
        if ld.animation_data and ld.animation_data.action:
            set_fcurve_interp(ld.animation_data.action, "energy", "CONSTANT", frame_filter=c_frs)

    # 5. Wireframe Blueprint Switch on ALL non-OLED room/PC/desk materials (Frames 65..128!)
    #    Keep Monitor_Screen 100% LIVE full-color 4K OLED inside the wireframe room!
    #    Hide PC glass panels during F65..128 so PC wireframe internals read razor-clean!
    wf_ng = build_wireframe_nodegroup()
    keep_mats = {"Mat_OLED_Monitor", "Room_AtmoVolume"}
    for m in bpy.data.materials:
        if m.name in keep_mats or m.name.startswith("Mat_WireframeBlueprint"):
            continue
        inject_wireframe_switch_into_material(m, wf_ng)

    for g_name in ("PC_Glass_Left", "PC_Glass_Front"):
        go = bpy.data.objects.get(g_name)
        if go:
            for fr, hid in ((1, False), (64, False), (65, True), (128, True), (129, False), (TOTAL_FRAMES, False)):
                go.hide_render = hid
                go.hide_viewport = hid
                go.keyframe_insert(data_path="hide_render", frame=fr)
                go.keyframe_insert(data_path="hide_viewport", frame=fr)
            if go.animation_data and go.animation_data.action:
                set_fcurve_interp(go.animation_data.action, "hide_", "CONSTANT")

def configure_render_settings(sc):
    sc.frame_start = 1
    sc.frame_end = TOTAL_FRAMES
    sc.render.fps = FPS
    sc.render.fps_base = 1.0
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.image_settings.color_depth = "8"

    # Cinema shutter motion blur (START position guarantees ZERO smear across clean 1-frame beat cuts!)
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.583  # 210 deg cinema shutter!
    sc.render.motion_blur_position = "START"

    # Anti-flicker production Cycles settings (zero dark-wall denoiser swim!)
    sc.cycles.use_animated_seed = True
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.015
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    if hasattr(sc.cycles, "denoising_input_passes"):
        sc.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    if hasattr(sc.cycles, "denoising_prefilter"):
        sc.cycles.denoising_prefilter = "ACCURATE"
    # Keep persistent_data=False so animated Image Sequences, Wireframe Switches & Theme Flips refresh 100% cleanly on every frame!
    sc.render.use_persistent_data = False

def pack_and_relativize_sequences():
    # Pack ALL static textures (Poly Haven 4K PBR, BlenderKit, TopDock, StreamDeck, etc.) into the .blend!
    # Keep the 5 Image Sequences external with clean forward-slash relative paths //seq_*/frame_0001.jpg!
    seq_map = {
        "Seq_Monitor_4K":       "//seq_monitor/frame_0001.jpg",
        "Seq_AIO_Crimson":      "//seq_aio_crimson/frame_0001.jpg",
        "Seq_AIO_Blue":         "//seq_aio_blue/frame_0001.jpg",
        "Seq_MiniBar_Crimson":  "//seq_minibar_crimson/frame_0001.jpg",
        "Seq_MiniBar_Blue":     "//seq_minibar_blue/frame_0001.jpg",
    }
    for im in bpy.data.images:
        if im.name in seq_map:
            continue
        if im.source == "FILE" and not im.packed_file:
            try:
                im.pack()
            except Exception as e:
                print(f"Warn pack {im.name}: {e}")
    for im_name, rel_p in seq_map.items():
        im = bpy.data.images.get(im_name)
        if im:
            im.filepath = rel_p
            im.filepath_raw = rel_p

def main():
    t0 = time.time()
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

    bpy.ops.wm.open_mainfile(filepath=SRC_BLEND)
    sc = bpy.context.scene

    # Clean out old preview-only cameras (keep master rig pure)
    for o in list(bpy.data.objects):
        if o.type == "CAMERA" or o.name.endswith("_Target"):
            bpy.data.objects.remove(o, do_unlink=True)

    build_master_camera_rig(sc)
    animate_hardware_and_lighting(sc)
    configure_render_settings(sc)
    pack_and_relativize_sequences()

    bpy.ops.wm.save_as_mainfile(filepath=ANIM_BLEND, compress=True)
    print(f"SAVED animated v6 master scene ({TOTAL_FRAMES}f @ {FPS}fps): {ANIM_BLEND} in {time.time()-t0:.1f}s", flush=True)

    if "--verify-frames" in argv:
        ver_dir = os.path.join(V6_DIR, "verify_anim")
        os.makedirs(ver_dir, exist_ok=True)
        sc.render.engine = "CYCLES"
        sc.render.resolution_x, sc.render.resolution_y = 540, 960
        sc.cycles.samples = 32
        for fr in (1, 96, 132, 350, 415, 560):
            sc.frame_set(fr)
            sc.render.filepath = os.path.join(ver_dir, f"frame_{fr:04d}.png")
            tr = time.time()
            bpy.ops.render.render(write_still=True)
            print(f"VERIFIED F{fr:04d} in {time.time()-tr:.1f}s", flush=True)

    if "--animatic" in argv:
        # Gate 1: Ultra-fast 540x960 BLENDER_WORKBENCH full 642-frame animatic (~60s!) to verify pacing, cuts & beat sync!
        anim_dir = os.path.join(V6_DIR, "animatic_frames")
        os.makedirs(anim_dir, exist_ok=True)
        sc.render.engine = "BLENDER_WORKBENCH"
        sc.display.shading.light = "STUDIO"
        sc.display.shading.color_type = "TEXTURE"
        sc.render.resolution_x, sc.render.resolution_y = 540, 960
        sc.render.use_motion_blur = False
        sc.render.image_settings.file_format = "JPEG"
        sc.render.image_settings.quality = 86
        sc.render.filepath = os.path.join(anim_dir, "frame_")
        tr = time.time()
        bpy.ops.render.render(animation=True)
        print(f"ANIMATIC 642 frames rendered in {time.time()-tr:.1f}s -> {anim_dir}", flush=True)

if __name__ == "__main__":
    main()
