# Three.js 三维渲染

凡需编写或修改画面代码，先完成[代码画面的参考流程](routes.md#代码画面的参考流程)，再实现对应镜头或图层。

同一物体需要稳定的新视角、转台、遮挡、可控灯光或镜头时，用 GLB 加 Three.js。用 Seed3D 从清晰的单主体图重建允许推断的外形，按 [Seed 工具参数](seed-media.md) 固定提交 GLB。解包并核对 GLB，保留供应商 ZIP 和收据。用真实图稿贴准确文字。需要真实尺寸、装配、内部结构或形变时，用真实 CAD 转得的 GLB、已授权模型或在 Three.js 中按资料分别构建部件，设置轴心、父子层级、相位及接触约束。Seed3D 单图重建的静态网格可用作外观或占位。

## 让材质和运动在镜头里可辨

产品转台选一处观众能借光辨认的特征。拉丝金属可让长条反光掠过弧面，磨砂握柄用侧光显出颗粒，背景亮度与轮廓拉开。先看标志朝前与转到侧面的两帧；轮廓清楚但表面像塑料时，对照实物的高光宽度、纹理尺度和粗糙度，再决定是否改灯。

拆装镜头先决定观众需要看清哪两个部件的关系。托盘上升到刚好承托电池时，保留车身作为静止参照；挡板遮住锁销，可以用剖视或局部框交代位置。沿关键行程看片，确认松脱顺序、实体间隙和重量转移都成立。接触最清楚的机位可以贯穿整段。

## 从代表帧到 MP4

预览和正式渲染均使用默认 1920×1080。其他交付画幅通过 `--width` 和 `--height` 指定。

挂载 Skill 后设置 `SKILL_DIR` 为其绝对路径。将确认采用的 GLB 复制到场景目录内。首次准备依赖通过 npm 安装固定版本，后续以本地副本渲染。模板展示单物体转台，其他镜头可修改相机、布光和按帧计算的部件变换。模板会按展示尺度统一摆放单个主体。需要多个模型维持实物比例时统一使用场景单位和已知尺寸。

```bash
fps=$(python3 -c 'import json; print(json.load(open("manifest.json"))["fps"])')
frames=$(python3 -c 'import sys; print(round(6 * float(sys.argv[1])))' "$fps")
mkdir -p scene/assets
cp "$SKILL_DIR/assets/three/index.html" scene/index.html
cp "$SUBJECT_GLB" scene/assets/subject.glb
python3 "$SKILL_DIR/scripts/prepare_three.py" --project scene
python3 "$SKILL_DIR/scripts/render_frontend.py" doctor --webgl --output scene/webgl.json
python3 "$SKILL_DIR/scripts/render_frontend.py" preview --webgl --html scene/index.html --fps "$fps" --frame "$((frames / 4))" --total-frames "$frames" --output scene/preview.png
python3 "$SKILL_DIR/scripts/render_frontend.py" render --webgl --html scene/index.html --frames "$frames" --fps "$fps" --workers 2 --output scene/shot.mp4
```

使用 HDR 环境光时，将选中的 Radiance `.hdr` 复制到 `scene/assets/studio.hdr`，在场景 HTML 中设置 `<body data-environment="./assets/studio.hdr">`。路径相对于 HTML。运行上面的准备命令会打包 HDRLoader，逐帧入口会等到模型和环境贴图都就绪。环境光作用于 PBR 材质，背景沿用场景设定。可用 `scene.environmentRotation.y` 调整反射方向，用 `scene.environmentIntensity` 调节强度；属性为空时使用模板原有灯光。

`SUBJECT_GLB` 指向实测的 GLB。材质、贴图及模型若引用外部文件，保持其本地相对路径。压缩 GLB 需要对应的本地解码器，先用代表帧确认能导入并核对材质。手工添加的基色和自发光贴图使用 sRGB；法线、粗糙度保留数据色彩空间。若出现色偏，用同一机位比较原稿、浏览器截图和编码后解码帧，定位材质、灯光或编码差异。镜头与动画从整数帧和最终帧率求状态。已有 glTF 动画可以用 `AnimationMixer.setTime(frame / fps)` 定位。先看正侧后、动作峰值和结束帧，核对主体、材质、轮廓、相机和接触，再进入完整渲染。

无显示沙箱用 Chromium 的软件 WebGL2。先按目标规格实测短段，观察网格密度、分辨率和进程数对耗时的影响，低档 Seed3D 足以预演时优先用低档。高成本布光和阴影按视觉需要开启。长镜头可用 `--start-frame`、`--frames` 和统一的 `--total-frames` 分段，以便只重跑失败段。

计划中 Three.js 设置 `base.producer="code"`，浏览器渲染用 `presentation.renderer.backend="html_browser"`，MP4 素材标记 `source="html_browser"`。登记 WebGL 预检、HTML 入口和渲染收据。工程留存实际 GLB、图稿、贴图、Three.js 本地依赖、版本与渲染命令。输出 MP4 可直接上剪辑轴，已审核的静帧或短段也可作为 Seedance 参考。

需要续作已有三维源工程、编辑网格或烘焙模拟缓存时，见[离线场景渲染](offline-scene.md)。
