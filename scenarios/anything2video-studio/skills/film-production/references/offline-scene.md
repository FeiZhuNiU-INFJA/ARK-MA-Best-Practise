# Blender 离线工程与镜头渲染

凡需编写或修改画面代码，先完成[代码画面的参考流程](routes.md#代码画面的参考流程)，再实现对应镜头或图层。

需要编辑几何、绑定部件、烘焙模拟或续作 .blend 时，可在 Blender 中完成相应镜头。先找当前工程的相机、帧率、外部贴图、模拟缓存与原用版本。Studio 沙箱首次使用 Blender 3.0.1 时，运行下列命令取得带有 Filmic 色彩配置的完整发行版。同一工作区会复用已校验的安装。用返回的绝对路径执行 bpy 脚本和渲染，并记录实际版本。

```bash
BLENDER_BIN=$(bash "$SKILL_DIR/scripts/install_blender.sh") || exit 1
"$BLENDER_BIN" --version
```

需要新版节点的工程使用兼容版本。

**单图网格与精确结构。** Seed3D 的 ZIP 解包后导入实际 GLB，保留纹理，以目标近景检查轮廓、法线、标签 UV 和隐藏面。装配、旋盖或关节运动使用分件资产和实际尺寸，校准单位、父子关系、枢轴、转轴及行程。先在接触前、接触时、分离后的机位查看穿插和遮挡。装配图可给可见部件记录固定件、运动件、连接对象及接触帧，从成片机位验证遮挡和行程；多件独立道具应各自判断浮空、间隙和尺度。若几何无依据，可限制拍摄角度或换真实演示。

**参考机位复核。** 固定相机焦距、距离和构图，依次输出轮廓、白模和材质帧，与参考图叠看。轮廓偏差先查机位；白模可见而材质帧消失的细节再查材质或灯光。对照结果只覆盖这个机位可见的表面。

**离线出帧。** 保存实际相机、灯光、色彩变换和渲染引擎。固定 FPS，在最重材质或动作峰值先出代表帧，按短段实测估算全段时长。以下示例从含相机的 product.blend 所在目录运行，示例为按计划帧率编排的 6 秒镜头，关键帧按实际时间定位，输出开启文件扩展名。按交付画幅设置渲染宽高。默认横屏用 1920×1080，指定竖屏或其他尺寸时替换下面的宽高。正式出帧使用 100% 渲染比例。

```bash
fps=$(python3 -c 'import json; print(json.load(open("manifest.json"))["fps"])')
frames=$(python3 -c 'import sys; print(round(6 * float(sys.argv[1])))' "$fps")
export STUDIO_SHOT_FPS="$fps"
canvas='import bpy, os; fps = float(os.environ["STUDIO_SHOT_FPS"]); r = bpy.context.scene.render; r.fps = round(fps); r.fps_base = r.fps / fps; r.resolution_x = 1920; r.resolution_y = 1080; r.resolution_percentage = 100'
"$BLENDER_BIN" -b product.blend --python-expr "$canvas" -o //frames/product_#### -F PNG -f "$((frames / 2 + 1))"
"$BLENDER_BIN" -b product.blend --python-expr "$canvas" -o //frames/product_#### -F PNG -s 1 -e "$frames" -a
ffmpeg -framerate "$fps" -start_number 1 -i frames/product_%04d.png \
  -frames:v "$frames" -c:v libx264 -pix_fmt yuv420p product.mp4
```

需要透明合成时保存 RGBA 序列；需要浮点或深度等通道时保留相应 EXR。带物理模拟的镜头先烘焙并保存缓存，再分段出帧。补坏帧可用同一工程、相机与帧号重渲。用深浅底色和最终图像尺寸检查半透明边缘。交给 Three.js 时把复杂程序材质烘焙成 UV 贴图，用导出的 GLB 在目标灯光下复查标签、透明度与高光。

将实际采用的渲染片段登记为媒体资产。主渲染后端确为 Blender 时填写 `presentation.renderer.backend="blender"` 和选择理由；`receipt_asset_ids` 仅登记真实 JSON 收据，本地路线可留空。完整工程保留 .blend、贴图、已用缓存、版本、帧范围及重放命令。
