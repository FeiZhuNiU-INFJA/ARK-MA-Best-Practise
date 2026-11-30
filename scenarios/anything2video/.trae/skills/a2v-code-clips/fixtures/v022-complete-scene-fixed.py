"""历史回归夹具，不用于当前新实体生产。原创矿泉水产品镜头 Blender 4.5 工程（v001）。
瓶子、液体、标签、冷凝水、玻璃杯与倒水均为程序化建模；不含品牌真实SKU资料。
"""
import argparse
import json
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

FONT_SERIF = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc"
FONT_SANS = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"


def linear_hex(value):
    rgb = [int(value.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + .055) / 1.055) ** 2.4
                 for v in rgb) + (1,)


def material(name, color, roughness, transmission=0.0, ior=1.45, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    node = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    node.inputs["Base Color"].default_value = linear_hex(color)
    node.inputs["Roughness"].default_value = roughness
    node.inputs["Metallic"].default_value = metallic
    node.inputs["IOR"].default_value = ior
    node.inputs["Transmission Weight"].default_value = transmission
    return mat


def water_material(name):
    mat = material(name, "#E9FBFF", 0.035, 0.97, 1.333)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    out = next(n for n in nodes if n.type == "OUTPUT_MATERIAL")
    vol = nodes.new("ShaderNodeVolumeAbsorption")
    vol.inputs["Color"].default_value = linear_hex("#9FD8E2")
    vol.inputs["Density"].default_value = 0.25
    links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


def stream_material(name):
    return material(name, "#EFFDFF", 0.025, 0.97, 1.333)


def meniscus_material(name):
    mat = material(name, "#DDF6FA", 0.030, 0.0, 1.45)
    node = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    node.inputs["Emission Color"].default_value = linear_hex("#CFF4FA")
    node.inputs["Emission Strength"].default_value = 0.0
    return mat


def foam_material(name):
    return material(name, "#F4FEFF", 0.15, 0.0, 1.45)


def stone_material(name, color, roughness=0.30):
    mat = material(name, color, roughness)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 24.0
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.62
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.10
    bump.inputs["Distance"].default_value = 0.0020
    bsdf.inputs["Specular IOR Level"].default_value = 0.05
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def gradient_backdrop_material(name, center, scale=2.6):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    for node in list(nodes):
        if node.type != "OUTPUT_MATERIAL":
            nodes.remove(node)
    out = next(n for n in nodes if n.type == "OUTPUT_MATERIAL")
    emission = nodes.new("ShaderNodeEmission")
    emission.inputs["Strength"].default_value = 1.15
    tex = nodes.new("ShaderNodeTexGradient")
    tex.gradient_type = "SPHERICAL"
    mapping = nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (scale, scale, scale)
    coord = nodes.new("ShaderNodeTexCoord")
    empty = bpy.data.objects.new("CTRL_BackdropCenter", None)
    bpy.context.scene.collection.objects.link(empty)
    empty.location = center
    coord.object = empty
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = linear_hex("#02070B")
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = linear_hex("#2C4B57")
    mid = ramp.color_ramp.elements.new(0.55)
    mid.color = linear_hex("#0A1B24")
    links.new(coord.outputs["Object"], mapping.inputs["Vector"])
    links.new(mapping.outputs["Vector"], tex.inputs["Vector"])
    links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], emission.inputs["Color"])
    links.new(emission.outputs["Emission"], out.inputs["Surface"])
    return mat


def plinth_material(name, color, roughness=0.16):
    mat = material(name, color, roughness)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Specular IOR Level"].default_value = 0.55
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 9.0
    noise.inputs["Detail"].default_value = 3.0
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.035
    bump.inputs["Distance"].default_value = 0.0008
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def lathe(name, profile, mat, segments=128):
    vertices, rings, faces = [], [], []
    for radius, z in profile:
        ring = []
        count = segments if radius > 0 else 1
        for i in range(count):
            theta = 2 * math.pi * i / segments
            ring.append(len(vertices))
            vertices.append((radius * math.cos(theta), radius * math.sin(theta), z))
        rings.append(ring)
    for a, b in zip(rings[:-1], rings[1:]):
        for i in range(segments):
            j = (i + 1) % segments
            if len(a) == 1 and len(b) > 1:
                faces.append((a[0], b[j], b[i]))
            elif len(b) == 1 and len(a) > 1:
                faces.append((a[i], a[j], b[0]))
            elif len(a) > 1 and len(b) > 1:
                faces.append((a[i], a[j], b[j], b[i]))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(mat)
    for face in mesh.polygons:
        face.use_smooth = True
    return ob


def area(name, position, target, size_x, size_y, energy, color):
    data = bpy.data.lights.new(name, "AREA")
    data.shape = "RECTANGLE"
    data.size, data.size_y, data.energy = size_x, size_y, energy
    data.color = linear_hex(color)[:3]
    ob = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = position
    ob.rotation_euler = (Vector(target) - ob.location).to_track_quat("-Z", "Y").to_euler()
    return ob


def add_text(name, body, size, location, font_path, mat, extrude=0.00012, scale=1.0):
    bpy.ops.object.text_add(location=(0, 0, 0))
    ob = bpy.context.object
    ob.name = name
    ob.data.body = body
    ob.data.font = bpy.data.fonts.load(font_path)
    ob.data.size = size
    ob.data.align_x = "CENTER"
    ob.data.align_y = "CENTER"
    ob.data.extrude = extrude
    ob.data.resolution_u = 2
    ob.rotation_euler = (math.pi / 2, 0, 0)
    ob.location = location
    bpy.ops.object.convert(target="MESH")
    ob = bpy.context.object
    ob.scale = (scale, scale, scale)
    ob.data.materials.append(mat)
    return ob


def build_bottle(mats):
    outer = [(0.0000, 0.0020), (0.0220, 0.0020), (0.0290, 0.0045),
             (0.0318, 0.0100), (0.0328, 0.0180), (0.0330, 0.0600),
             (0.0330, 0.1450), (0.0326, 0.1550), (0.0305, 0.1650),
             (0.0260, 0.1740), (0.0205, 0.1820), (0.0160, 0.1880),
             (0.0138, 0.1920), (0.0136, 0.2000), (0.0136, 0.2070),
             (0.0128, 0.2080), (0.0128, 0.2105)]
    inner = [(0.0108, 0.2105), (0.0108, 0.1990), (0.0118, 0.1910),
             (0.0150, 0.1860), (0.0195, 0.1790), (0.0250, 0.1690),
             (0.0295, 0.1580), (0.0306, 0.1480), (0.0308, 0.0600),
             (0.0308, 0.0180), (0.0290, 0.0100), (0.0260, 0.0070),
             (0.0000, 0.0070)]
    bottle = lathe("SM_BottleShell", outer + inner, mats["glass"], 160)
    liquid = lathe("SM_Liquid", [(0.0000, 0.0075), (0.0285, 0.0075),
                                 (0.0300, 0.0100), (0.0302, 0.0180),
                                 (0.0302, 0.1450), (0.0298, 0.1530),
                                 (0.0275, 0.1620), (0.0230, 0.1710),
                                 (0.0185, 0.1770), (0.0000, 0.1770)],
                   mats["water"], 128)
    cap = lathe("SM_Cap", [(0.0000, 0.2070), (0.0142, 0.2070),
                           (0.0146, 0.2080), (0.0146, 0.2290),
                           (0.0140, 0.2310), (0.0000, 0.2310)],
                mats["cap"], 96)
    band = lathe("SM_CapBand", [(0.0146, 0.2070), (0.0150, 0.2070),
                                (0.0150, 0.2100), (0.0146, 0.2100),
                                (0.0146, 0.2070)], mats["cap_band"], 96)
    label = lathe("SM_Label", [(0.0332, 0.0640), (0.0336, 0.0640),
                               (0.0336, 0.1360), (0.0332, 0.1360),
                               (0.0332, 0.0640)], mats["label"], 160)
    text = add_text("SM_LabelText", "澈", 0.0205, (0.0, -0.0343, 0.1095),
                    FONT_SERIF, mats["ink"], 0.00016, 2.65)
    sub = add_text("SM_LabelSub", "饮 用 矿 泉 水", 0.0042, (0.0, -0.0343, 0.0830),
                   FONT_SANS, mats["ink"], 0.00008, 2.95)
    line = lathe("SM_LabelLine", [(0.0336, 0.0960), (0.0337, 0.0960),
                                  (0.0337, 0.0975), (0.0336, 0.0975),
                                  (0.0336, 0.0960)], mats["cap_band"], 128)
    return [bottle, liquid, cap, band, label, text, sub, line], outer, inner


def radius_on_bottle(z, outer):
    for (r0, z0), (r1, z1) in zip(outer[:-1], outer[1:]):
        if z0 <= z <= z1 and z1 > z0:
            return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return outer[-1][0]


def surface_point(outer, theta, z):
    for (r0, z0), (r1, z1) in zip(outer[:-1], outer[1:]):
        if z0 <= z <= z1 and z1 > z0:
            slope = (r1 - r0) / (z1 - z0)
            radius = r0 + slope * (z - z0)
            normal = Vector((math.cos(theta), math.sin(theta), -slope)).normalized()
            point = Vector((radius * math.cos(theta), radius * math.sin(theta), z))
            return point, normal
    raise ValueError(f"surface z out of profile: {z}")


def place_surface_drop(drop, outer, theta, z, radius, label=False):
    point, normal = surface_point(outer, theta, z)
    if label and 0.0640 <= z <= 0.1360:
        radius_here = 0.0337
        point = Vector((radius_here * math.cos(theta), radius_here * math.sin(theta), z))
        normal = Vector((math.cos(theta), math.sin(theta), 0.0)).normalized()
    drop.location = point + normal * radius * 0.18
    drop.rotation_mode = "QUATERNION"
    drop.rotation_quaternion = normal.to_track_quat("X", "Z")


def surface_drop(name, outer, theta, z, radius, mat, parent, label=False):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=radius)
    drop = bpy.context.object
    drop.name = name
    drop.scale = (0.62, 1.0, 1.45)
    place_surface_drop(drop, outer, theta, z, radius, label)
    drop.data.materials.append(mat)
    drop.parent = parent
    for face in drop.data.polygons:
        face.use_smooth = True
    return drop


def animate_runner(drop, outer, theta, z0, z1, radius, count):
    for frame in range(1, count + 1):
        u = (frame - 1) / max(1, count - 1)
        eased = u * u * (3 - 2 * u)
        z = z0 + (z1 - z0) * eased
        place_surface_drop(drop, outer, theta, z, radius)
        drop.keyframe_insert(data_path="location", frame=frame)
        drop.keyframe_insert(data_path="rotation_quaternion", frame=frame)
    for fc in drop.animation_data.action.fcurves:
        for key in fc.keyframe_points:
            key.interpolation = "LINEAR"


def look_at(ob, target):
    ob.rotation_euler = (Vector(target) - ob.location).to_track_quat("-Z", "Y").to_euler()


def add_camera(name, location, target, lens, fstop=8.0):
    camera = bpy.data.cameras.new(name)
    camera.lens = lens
    camera.clip_start, camera.clip_end = 0.01, 250
    ob = bpy.data.objects.new(name, camera)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = location
    look_at(ob, target)
    ob.data.dof.use_dof = True
    ob.data.dof.focus_distance = (Vector(target) - Vector(location)).length
    ob.data.dof.aperture_fstop = fstop
    return ob


def key_camera(ob, locations, target, count):
    for frame, loc in locations:
        ob.location = loc
        look_at(ob, target)
        ob.keyframe_insert(data_path="location", frame=frame)
        ob.keyframe_insert(data_path="rotation_euler", frame=frame)
    if ob.animation_data and ob.animation_data.action:
        for fc in ob.animation_data.action.fcurves:
            for key in fc.keyframe_points:
                key.interpolation = "BEZIER"


def build_glass(mats, location, water_level=1.0):
    outer = [(0.0000, 0.0020), (0.0280, 0.0020), (0.0330, 0.0060),
             (0.0350, 0.0140), (0.0355, 0.0950), (0.0350, 0.1000),
             (0.0330, 0.1020)]
    inner = [(0.0315, 0.1015), (0.0315, 0.0140), (0.0300, 0.0080),
             (0.0000, 0.0080)]
    glass = lathe("SM_Glass", outer + inner, mats["glass"], 128)
    glass.location = (location[0], location[1], location[2])
    water = lathe("SM_GlassWater", [(0.0000, 0.0000), (0.0305, 0.0000),
                                    (0.0305, 0.0670), (0.0000, 0.0670)],
                  mats["water"], 96)
    water.location = (location[0], location[1], location[2] + 0.0080)
    water.scale = (1.0, 1.0, water_level)
    for face in water.data.polygons:
        face.use_smooth = True
    return glass, water


def add_bubbles(mats, glass_loc, count):
    rng = random.Random(20261123)
    bubbles = []
    for i in range(12):
        base_x = glass_loc[0] + rng.uniform(-0.020, 0.020)
        base_y = glass_loc[1] + rng.uniform(-0.020, 0.020)
        r = rng.uniform(0.0006, 0.0018)
        start = rng.randint(1, max(2, count - 45))
        dur = rng.randint(26, 46)
        phase = rng.uniform(0, 2 * math.pi)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=1.0)
        ob = bpy.context.object
        ob.name = f"SM_Bubble_{i:02d}"
        ob.data.materials.append(mats["water"])
        for face in ob.data.polygons:
            face.use_smooth = True
        for frame in range(start, min(start + dur, count + 1)):
            u = (frame - start) / max(1, dur - 1)
            z = glass_loc[2] + 0.010 + (0.066 - 0.010) * u
            wobble = 0.0018 * math.sin(phase + u * 14)
            s = min(1.0, u * 6.0, (1.0 - u) * 6.0)
            ob.location = (base_x + wobble, base_y + wobble * 0.6, z)
            ob.scale = (r * s, r * s, r * s * 0.82)
            ob.keyframe_insert(data_path="location", frame=frame)
            ob.keyframe_insert(data_path="scale", frame=frame)
        if ob.animation_data and ob.animation_data.action:
            for fc in ob.animation_data.action.fcurves:
                for key in fc.keyframe_points:
                    key.interpolation = "LINEAR"
        bubbles.append(ob)
    return bubbles


def add_stream(mats, glass_loc):
    curve = bpy.data.curves.new("SM_StreamCurve", "CURVE")
    curve.dimensions = "3D"
    curve.resolution_u = 16
    curve.bevel_depth = 0.0028
    curve.bevel_resolution = 6
    curve.fill_mode = "FULL"
    spline = curve.splines.new("BEZIER")
    spline.bezier_points.add(3)
    points = [(-0.045, -0.010, 0.300), (-0.010, -0.004, 0.235),
              (0.027, 0.002, 0.120), (glass_loc[0], glass_loc[1], 0.006)]
    for bp, co in zip(spline.bezier_points, points):
        bp.co = co
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"
    ob = bpy.data.objects.new("SM_Stream", curve)
    bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(mats["stream"])
    return ob


def build_plinth(mats, radius=0.16, wet=False):
    plinth = lathe("SM_Plinth", [(0.0000, -0.0200), (radius * 0.94, -0.0200),
                                 (radius, -0.0180), (radius, 0.0000),
                                 (radius * 0.985, 0.0020), (0.0000, 0.0020)],
                   mats["stone"], 160)
    if wet:
        rng = random.Random(11)
        for i in range(10):
            theta = rng.uniform(-math.pi, math.pi)
            rr = rng.uniform(0.032, radius * 0.92)
            bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8,
                                                 radius=rng.uniform(0.0008, 0.0028))
            ob = bpy.context.object
            ob.name = f"SM_PlinthDrop_{i:02d}"
            ob.location = (rr * math.cos(theta), rr * math.sin(theta), 0.0022)
            ob.scale = (1.0, 1.0, 0.28)
            ob.data.materials.append(mats["water"])
            for face in ob.data.polygons:
                face.use_smooth = True
    return plinth


def setup_render(scene, width, height, count, samples):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.020
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 12
    scene.cycles.transmission_bounces = 10
    scene.cycles.glossy_bounces = 6
    scene.cycles.sample_clamp_indirect = 8
    scene.render.use_persistent_data = True
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 16
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.resolution_percentage = 100
    scene.render.fps, scene.render.fps_base = 24, 1
    scene.frame_start, scene.frame_end = 1, count
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = 0.0
    scene.render.film_transparent = False


def setup_world(scene, color, strength):
    scene.world = bpy.data.worlds.new("World")
    scene.world.use_nodes = True
    background = next(n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND")
    background.inputs["Color"].default_value = linear_hex(color)
    background.inputs["Strength"].default_value = strength


def make_scene(args):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1
    setup_render(scene, args.width, args.height, args.count, args.samples)

    mats = {
        "glass": material("M_ClearGlass", "#F7FDFF", 0.020, 1.0, 1.50),
        "water": water_material("M_Water"),
        "stream": stream_material("M_Stream"),
        "meniscus": meniscus_material("M_Meniscus"),
        "foam": foam_material("M_Foam"),
        "cap": material("M_CapAlu", "#C7D2D6", 0.28, 0.0, 1.45, 1.0),
        "cap_band": material("M_CapBand", "#6FA8B8", 0.34, 0.0, 1.45, 0.15),
        "label": material("M_Label", "#E7E2D6", 0.62),
        "ink": material("M_Ink", "#101A20", 0.48),
        "stone": plinth_material("M_Stone", "#010305", 0.16),
        "backdrop": material("M_Backdrop", "#03080C", 0.90),
        "floor": stone_material("M_Floor", "#010406", 0.95),
    }

    bottle_parts, outer, inner = build_bottle(mats)
    pivot = bpy.data.objects.new("CTRL_Bottle", None)
    scene.collection.objects.link(pivot)
    for ob in bottle_parts:
        ob.parent = pivot

    # bottle condensation
    rng = random.Random(742)
    for i in range(58):
        theta = rng.uniform(-math.pi, math.pi)
        radius = rng.uniform(0.00045, 0.00110)
        z = rng.uniform(0.020, 0.200)
        if 0.072 < z < 0.136 and -2.35 < theta < -0.75:
            continue
        if 0.064 < z < 0.136 and abs(((theta + math.pi) % (2 * math.pi)) - math.pi) < 0.5:
            continue
        surface_drop(f"SM_Condensation_{i:02d}", outer, theta, z, radius,
                     mats["water"], pivot, label=0.0640 <= z <= 0.1360)
    theta_front = math.radians(-72)
    runner = surface_drop("SM_Runner", outer, theta_front, 0.190, 0.00115,
                          mats["water"], pivot)
    animate_runner(runner, outer, theta_front, 0.190, 0.147, 0.00115, args.count)

    plinth = build_plinth(mats, 0.17 if args.shot == "pack" else 0.16, wet=args.shot in ("pour", "pack"))

    # backdrop
    bpy.ops.mesh.primitive_plane_add(size=4.0, location=(0, 0.46, 0.40),
                                     rotation=(math.pi / 2, 0, 0))
    backdrop = bpy.context.object
    backdrop.name = "SM_Backdrop"
    bpy.ops.mesh.primitive_plane_add(size=4.0, location=(0, 0, -0.0201))
    floor = bpy.context.object
    floor.name = "SM_Floor"
    floor.data.materials.append(mats["floor"])

    if args.shot == "pour":
        glass, water = build_glass(mats, (0.050, 0.0, 0.002), 0.15)
        for fr in range(1, args.count + 1):
            u = min(1.0, fr / max(1, args.count * 0.86))
            water.scale.z = 0.15 + 0.85 * (u * u * (3 - 2 * u))
            water.keyframe_insert(data_path="scale", index=2, frame=fr)
        plinth.data.materials.clear()
        plinth.data.materials.append(plinth_material("M_PourStone", "#010305", 0.20))
        add_stream(mats, (0.050, 0.0, 0.002))
        add_bubbles(mats, (0.050, 0.0, 0.002), args.count)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.0302, minor_radius=0.0008,
                                         major_segments=64, minor_segments=8,
                                         location=(0.050, 0.0, 0.018))
        ring = bpy.context.object
        ring.name = "SM_Meniscus"
        ring.data.materials.append(mats["meniscus"])
        for face in ring.data.polygons:
            face.use_smooth = True
        for fr in range(1, args.count + 1):
            u = min(1.0, fr / max(1, args.count * 0.86))
            scaled = 0.42 + 0.50 * (u * u * (3 - 2 * u))
            ring.location.z = 0.008 + 0.067 * scaled
            ring.keyframe_insert(data_path="location", index=2, frame=fr)
        for ob in pivot.children:
            ob.hide_render = True
            ob.hide_viewport = True
        backdrop.data.materials.append(gradient_backdrop_material("M_PourBackdrop", (0.0, 0.46, 0.12)))
        target = (0.050, 0.0, 0.062)
        camera = add_camera("CAM_Pour", (0.170, -0.600, 0.200), target, 62, 8.0)
        key_camera(camera, [(1, (0.170, -0.600, 0.200)),
                            (args.count, (0.158, -0.570, 0.194))], target, args.count)
        setup_world(scene, "#050E15", 0.012)
        area("L_PourRear", (0.02, 0.24, 0.26), (0.05, 0, 0.09), 0.20, 0.18, 20, "#CFEFF5")
        area("L_PourLeft", (-0.22, -0.10, 0.18), (0.05, 0, 0.06), 0.05, 0.32, 14, "#BFE6EE")
        area("L_PourWarm", (0.30, -0.14, 0.14), (0.05, 0, 0.06), 0.06, 0.38, 24, "#F2C89A")
        area("L_PourTop", (0.02, -0.10, 0.50), (0.05, 0, 0.06), 0.35, 0.35, 6, "#E8F4F6")
        area("L_PourFront", (-0.06, -0.52, 0.22), (0.05, 0, 0.06), 0.40, 0.30, 4, "#A8C3C9")
    elif args.shot == "pack":
        pivot.location = (-0.030, 0.0, 0.0)
        glass, water = build_glass(mats, (0.060, -0.006, 0.002), 1.0)
        water.scale.z = 1.0
        backdrop.data.materials.append(gradient_backdrop_material("M_PackBackdrop", (0.0, 0.46, 0.12)))
        target = (0.016, 0.0, 0.105)
        camera = add_camera("CAM_Pack", (0.075, -0.900, 0.150), target, 62, 8.0)
        key_camera(camera, [(1, (0.075, -0.900, 0.150)),
                            (args.count, (0.055, -0.800, 0.138))], target, args.count)
        setup_world(scene, "#06111A", 0.014)
        area("L_PackRear", (0.02, 0.30, 0.30), (0.02, 0, 0.11), 0.34, 0.30, 70, "#CFEFF5")
        area("L_PackLeft", (-0.30, -0.10, 0.20), (0.02, 0, 0.10), 0.06, 0.38, 24, "#BFE6EE")
        area("L_PackWarm", (0.34, -0.20, 0.17), (0.02, 0, 0.09), 0.07, 0.46, 72, "#F2C89A")
        area("L_PackTop", (0.02, -0.10, 0.56), (0.02, 0, 0.11), 0.45, 0.45, 14, "#E8F4F6")
        area("L_PackFront", (-0.04, -0.62, 0.24), (0.02, 0, 0.10), 0.45, 0.35, 8, "#A8C3C9")
    elif args.shot == "ref":
        # neutral product reference, whole bottle readable
        target = (0.0, 0.0, 0.112)
        camera = add_camera("CAM_Ref", (0.075, -0.780, 0.130), target, 58, 11.0)
        setup_world(scene, "#9AA3A7", 0.12)
        backdrop.data.materials.append(material("M_RefBackdrop", "#B9C0C3", 0.75))
        mats["stone"] = material("M_RefFloor", "#C3C9CC", 0.45)
        area("L_RefKey", (-0.42, -0.52, 0.42), (0.0, 0, 0.11), 0.55, 0.55, 90, "#FFFFFF")
        area("L_RefFill", (0.45, -0.42, 0.28), (0.0, 0, 0.10), 0.55, 0.55, 45, "#F2F5F6")
        area("L_RefRim", (0.0, 0.34, 0.34), (0.0, 0, 0.12), 0.45, 0.35, 35, "#FFFFFF")
    else:
        backdrop.data.materials.append(gradient_backdrop_material("M_HeroBackdrop", (0.0, 0.46, 0.12)))
        target = (0.0, 0.0, 0.112)
        camera = add_camera("CAM_Hero", (-0.160, -0.990, 0.160), target, 58, 8.0)
        key_camera(camera, [(1, (-0.160, -0.990, 0.160)),
                            (args.count, (-0.110, -0.970, 0.158))], target, args.count)
        setup_world(scene, "#030A10", 0.008)
        area("L_HeroRear", (0.0, 0.080, 0.300), (0.0, 0, 0.11), 0.070, 0.36, 16, "#D6F1F6")
        area("L_HeroLeft", (-0.30, -0.12, 0.20), (0.0, 0, 0.10), 0.05, 0.36, 17, "#BFE6EE")
        area("L_HeroRight", (0.28, -0.06, 0.18), (0.0, 0, 0.10), 0.04, 0.32, 26, "#FFFFFF")
        area("L_HeroTop", (0.0, -0.10, 0.60), (0.0, 0, 0.11), 0.45, 0.45, 3, "#E8F4F6")
        area("L_HeroFront", (-0.08, -0.62, 0.24), (0.0, 0, 0.10), 0.42, 0.32, 5, "#A8C3C9")

    scene.camera = camera
    scene.frame_set(1)
    out = Path(args.blend)
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out))
    print(json.dumps({
        "blend": str(out), "shot": args.shot, "count": args.count,
        "width": args.width, "height": args.height, "samples": args.samples,
        "camera": camera.name, "camera_location": list(camera.location),
        "target": list(target), "engine": scene.render.engine,
        "design_basis": "原创通用矿泉水包装；无真实SKU、容量或水源资料",
    }, ensure_ascii=False))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--shot", choices=["hero", "pour", "pack", "ref"], required=True)
    p.add_argument("--blend", required=True)
    p.add_argument("--count", type=int, default=120)
    p.add_argument("--width", type=int, default=1920)
    p.add_argument("--height", type=int, default=1080)
    p.add_argument("--samples", type=int, default=32)
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1:])
    make_scene(args)


if __name__ == "__main__":
    main()
