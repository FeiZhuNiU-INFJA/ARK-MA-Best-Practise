"""Blender完整实体导入模板；主模型消费真实来源，规格按当前job绑定。"""
import argparse
import hashlib
from fractions import Fraction
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fps", default="60/1")
    parser.add_argument("--count", type=int, default=360)
    parser.add_argument("--width", type=int, default=1920)
    parser.add_argument("--height", type=int, default=1080)
    parser.add_argument("--samples", type=int, default=256)
    parser.add_argument("--blend", type=Path)
    parser.add_argument("--mesh-result", type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    fps = Fraction(args.fps)
    if min(args.count, args.width, args.height, args.samples) <= 0 or fps <= 0:
        raise ValueError("场景规格须为正数")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = True
    scene.render.resolution_x = args.width
    scene.render.resolution_y = args.height
    scene.render.resolution_percentage = 100
    scene.render.fps = fps.numerator
    scene.render.fps_base = fps.denominator
    scene.frame_start, scene.frame_end = 1, args.count
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "AgX"
    scene.world = bpy.data.worlds.new("World")
    scene.world.use_nodes = True
    background = next(node for node in scene.world.node_tree.nodes if node.type == "BACKGROUND")
    background.inputs["Color"].default_value = (0.025, 0.045, 0.07, 1)
    background.inputs["Strength"].default_value = 0.5
    mesh_result = json.loads(args.mesh_result.read_text())
    if mesh_result["contract_version"] != "a2v.mesh-asset/1" or mesh_result["model_id"] != "doubao-seed3d-2-0-260328":
        raise ValueError("需真实Seed3D实体资产结果")
    source = mesh_result["glbs"][0]
    model = Path(source["path"]).resolve(strict=True)
    if hashlib.sha256(model.read_bytes()).hexdigest() != source["sha256"]:
        raise ValueError("当前GLB来源字节不符")
    before = set(bpy.data.objects)
    imported = bpy.ops.import_scene.gltf(filepath=str(model))
    if imported != {"FINISHED"}:
        raise RuntimeError(f"真实GLB导入未完成：{imported}")
    objects = set(bpy.data.objects) - before
    meshes = [ob for ob in objects if ob.type == "MESH"]
    if not meshes or not any(ob.data.materials for ob in meshes):
        raise ValueError("导入缺mesh或实际材质")
    root = bpy.data.objects.new("CTRL_ModelPresentation", None)
    scene.collection.objects.link(root)
    for ob in objects:
        if ob.parent not in objects:
            matrix = ob.matrix_world.copy()
            ob.parent = root
            ob.matrix_world = matrix
    for frame in range(1, args.count + 1):
        t = (frame - 1) / float(fps)
        root.rotation_euler.z = 0.15 * min(1, t / 1.5)
        root.keyframe_insert(data_path="rotation_euler", frame=frame)
    light = bpy.data.lights.new("L_Key", "AREA")
    light.energy, light.size = 350, 5
    light_ob = bpy.data.objects.new("L_Key", light)
    scene.collection.objects.link(light_ob)
    light_ob.location = (1, -3, 5)
    light_ob.rotation_euler = (Vector((0, 0, 0.8)) - light_ob.location).to_track_quat("-Z", "Y").to_euler()
    camera = bpy.data.cameras.new("CAM_Main")
    camera.type, camera.ortho_scale = "ORTHO", 7
    camera_ob = bpy.data.objects.new("CAM_Main", camera)
    scene.collection.objects.link(camera_ob)
    camera_ob.location = (0, -7, 3)
    camera_ob.rotation_euler = (Vector((0, 0, 0.8)) - camera_ob.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = camera_ob
    scene.frame_set(1)
    print(json.dumps({"prepared": True, "count": args.count, "fps": str(fps),
                      "width": args.width, "height": args.height,
                      "argv_contract": "after_first_separator_only",
                      "samples": args.samples,
                      "model_path": str(model), "model_sha256": source["sha256"],
                      "model_task_id": mesh_result["task_id"],
                      "imported_meshes": len(meshes),
                      "scope": "实体导入接口教材；正式画面按本次对象尺度和目的完整设计，MA实测另登记"}))


if __name__ == "__main__":
    main()
