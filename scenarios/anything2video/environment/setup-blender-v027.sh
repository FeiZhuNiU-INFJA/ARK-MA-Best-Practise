# 在已有统一Python/浏览器设置后配置本轮官方Blender。
"$A2V_PYTHON" <<'A2V_BLENDER_INSTALL'
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tarfile
import requests

tools = Path(os.environ["A2V_WORK_DIR"]) / "tools"
tools.mkdir(parents=True, exist_ok=True)
archive = tools / "blender-4.5.16-linux-x64.tar.xz"
url = "https://download.blender.org/release/Blender4.5/" + archive.name
with requests.get(url, stream=True, timeout=(20, 300)) as response:
    response.raise_for_status()
    with archive.open("wb") as stream:
        for block in response.iter_content(4 * 1024 * 1024):
            stream.write(block)
with archive.open("rb") as stream:
    digest = hashlib.file_digest(stream, "sha256").hexdigest()
if digest != "23432b064977908beb1ab4b7f32f024e7331105c875c187dce002aff84b10c11":
    raise ValueError("Blender官方下载SHA256不符")
with tarfile.open(archive) as package:
    package.extractall(tools, filter="data")
evidence = Path(os.environ["A2V_BLENDER_CAPABILITIES"]).parent
(evidence / "blender-installation.json").write_text(json.dumps({
    "observed_at": datetime.now(timezone.utc).isoformat(), "source": url,
    "sha256": digest, "bytes": archive.stat().st_size,
    "binary": os.environ["A2V_BLENDER"]}, indent=2) + "\n")
probe = tools / "blender-capability-probe.py"
probe.write_text(r'''
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import time
import bpy
from mathutils import Vector

evidence = Path(os.environ["A2V_BLENDER_CAPABILITIES"]).parent
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
cycles_rna = scene.cycles.bl_rna
denoiser_ids = [item.identifier for item in cycles_rna.properties["denoiser"].enum_items]
scene.cycles.denoiser = "OPENIMAGEDENOISE"
scene.cycles.samples = 16
scene.cycles.use_denoising = True
scene.render.resolution_x = 96
scene.render.resolution_y = 96
scene.render.resolution_percentage = 100
scene.render.threads_mode = "FIXED"
scene.render.threads = 16
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"
material = bpy.data.materials.new("ProbeGlass")
material.use_nodes = True
node = next(n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
inputs = [i.name for i in node.inputs]
node.inputs["Transmission Weight"].default_value = 1
node.inputs["IOR"].default_value = 1.333
node.inputs["Roughness"].default_value = 0.08
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.3, location=(0,0,0.4))
obj = bpy.context.object
obj.data.materials.append(material)
for face in obj.data.polygons:
    face.use_smooth = True
bpy.ops.mesh.primitive_plane_add(size=4)
floor = bpy.context.object
floor_mat = bpy.data.materials.new("ProbeFloor")
floor_mat.use_nodes = True
floor.data.materials.append(floor_mat)
light = bpy.data.lights.new("ProbeArea", "AREA")
light.energy = 250
light.shape = "RECTANGLE"
light.size = 2
light.size_y = 2
light_obj = bpy.data.objects.new("ProbeArea", light)
scene.collection.objects.link(light_obj)
light_obj.location = (0,-1,2)
light_obj.rotation_euler = (Vector((0,0,0.3))-light_obj.location).to_track_quat("-Z","Y").to_euler()
camera = bpy.data.cameras.new("ProbeCamera")
camera_obj = bpy.data.objects.new("ProbeCamera", camera)
scene.collection.objects.link(camera_obj)
camera_obj.location = (0,-2,1.2)
camera_obj.rotation_euler = (Vector((0,0,0.35))-camera_obj.location).to_track_quat("-Z","Y").to_euler()
camera.lens = 50
scene.camera = camera_obj
scene.world = bpy.data.worlds.new("ProbeWorld")
scene.world.use_nodes = True
scene.world.node_tree.nodes.get("Background").inputs["Strength"].default_value = 0.2
png = evidence / "blender-probe.png"
scene.render.filepath = str(png)
started = time.perf_counter()
bpy.ops.render.render(write_still=True)
elapsed = time.perf_counter() - started
record = {
    "observed_at": datetime.now(timezone.utc).isoformat(),
    "blender_version": bpy.app.version_string, "version_tuple": list(bpy.app.version),
    "binary": bpy.app.binary_path, "engine": scene.render.engine,
    "cycles_device": scene.cycles.device, "render_threads": scene.render.threads,
    "host_cpu_count": os.cpu_count(), "gpu_claim": "not_claimed_CPU_configured",
    "principled_inputs": inputs, "view_transform": scene.view_settings.view_transform,
    "denoiser": scene.cycles.denoiser, "use_denoising": scene.cycles.use_denoising,
    "cycles_rna": {
        "owner": "bpy.context.scene.cycles", "identifier": cycles_rna.identifier,
        "denoiser_property": "denoiser", "denoiser_ids": denoiser_ids,
        "selected_denoiser": scene.cycles.denoiser,
        "device_ids": [item.identifier for item in cycles_rna.properties["device"].enum_items],
        "selected_device": scene.cycles.device,
        "source": "actual_scene_instance_bl_rna_not_bpy_types_class_lookup",
        "enum_collection_scope": "RNA_enum_items_may_underreport_dynamic_values_not_capability_gate",
        "capability_basis": "exact_setting_assignment_and_completed_CPU_render"
    },
    "color_management": {
        "view_transform": scene.view_settings.view_transform,
        "look": scene.view_settings.look, "exposure": scene.view_settings.exposure,
        "gamma": scene.view_settings.gamma,
        "scope": "actual_rendered_values_not_exhaustive_dynamic_enum_catalog"
    },
    "validated_render_settings": {
        "engine": scene.render.engine, "device": scene.cycles.device,
        "denoiser": scene.cycles.denoiser, "use_denoising": scene.cycles.use_denoising,
        "view_transform": scene.view_settings.view_transform,
        "look": scene.view_settings.look,
        "threads_mode": scene.render.threads_mode, "threads": scene.render.threads,
        "scope": "settings_used_in_successful_setup_render_not_commercial_quality_preset"
    },
    "samples": scene.cycles.samples, "probe_png": str(png),
    "probe_sha256": hashlib.sha256(png.read_bytes()).hexdigest(),
    "probe_seconds": elapsed, "probe_dimensions": [96,96],
    "note": "真实CPU透射样帧；不作为商业画质验收"}
Path(os.environ["A2V_BLENDER_CAPABILITIES"]).write_text(json.dumps(record, indent=2) + "\n")
print(json.dumps(record))
''')
probe_source_sha256 = hashlib.sha256(probe.read_bytes()).hexdigest()
with (evidence / "blender-probe.log").open("w") as log:
    command = [os.environ["A2V_BLENDER"], "--background", "--factory-startup",
               "--python-exit-code", "1", "--python", str(probe)]
    result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True)
capability = json.loads(Path(os.environ["A2V_BLENDER_CAPABILITIES"]).read_text())
if capability["version_tuple"] != [4, 5, 16] or capability["engine"] != "CYCLES":
    raise ValueError("真实Blender版本或引擎不符")
capability["probe_execution"] = {
    "command": command, "exit_code": result.returncode,
    "combined_log": str(evidence / "blender-probe.log"),
    "combined_log_sha256": hashlib.sha256((evidence / "blender-probe.log").read_bytes()).hexdigest(),
    "script": str(probe), "script_sha256": probe_source_sha256,
    "filtered": False,
    "scope": "host_subprocess_exit_with_python_exit_code_and_complete_log"
}
Path(os.environ["A2V_BLENDER_CAPABILITIES"]).write_text(
    json.dumps(capability, indent=2, allow_nan=False) + "\n")
A2V_BLENDER_INSTALL
