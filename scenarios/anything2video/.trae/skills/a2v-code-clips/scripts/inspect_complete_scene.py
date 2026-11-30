"""MA Blender中读取本次转录场景实际镜头依赖；不修改或渲染。"""
import bpy
import hashlib
import json
from pathlib import Path
import sys

output = Path(sys.argv[sys.argv.index("--") + 1])
scene = bpy.context.scene
pivot = bpy.data.objects["CTRL_Bottle"]
children = list(pivot.children)
background = bpy.data.objects["SM_Backdrop"]
materials = [m.name for m in background.data.materials]
if not children or not all(ob.hide_render for ob in children):
    raise ValueError("倒水镜头仍有本应隐藏的瓶体对象")
if "M_PourBackdrop" not in materials:
    raise ValueError("倒水镜头专用背景材质未恢复")
if scene.camera.name != "CAM_Pour":
    raise ValueError("倒水镜头相机不符")
report = {
    "status": "pass", "blend": bpy.data.filepath,
    "blend_sha256": hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),
    "camera": scene.camera.name, "backdrop_materials": materials,
    "bottle_children": [{"name": ob.name, "hide_render": bool(ob.hide_render),
                         "hide_viewport": bool(ob.hide_viewport)} for ob in children],
    "scope": "实际blend中的镜头相机、隐藏对象与背景依赖；不作画质通过",
}
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
print(json.dumps(report, ensure_ascii=False))
