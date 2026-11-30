# 用 Three.js、Blender 和浏览器制作可重放镜头

同一条产品片里，瓶身转台、盖子旋开、成分表出现，适合用三种不同的方法。转台可以在 Three.js 中复用核准网格和灯光。盖子旋开需要有独立部件、可信轴心和螺纹行程的资产，适合在 Blender 建模或绑定。成分表适合用 HTML/SVG 读取原始文字排版。三段先定交付分辨率、帧率与剪辑点，再分别渲染。下文是基于上游源码和 Studio 现状的制作建议，未运行这些上游工程的完整渲染。

| 镜头需要控制什么 | 首选路径 | 交给下一环节的东西 | 开始批量出帧前检查什么 |
|---|---|---|---|
| 同一物体的新视角、低成本改机位、动作预演 | 已审核 GLB → Three.js → Chromium | 角度参考 PNG 或镜头 MP4 | 正、侧、背轮廓，包装朝向，目标画幅裁切 |
| 精确装配、变形、阴影、复杂光照及合成 | CAD/分件资产 → Blender → 图像序列 | 原始帧、透明层或合成好的镜头 | 轴心与接触、代表帧渲染耗时、材质在交付色彩变换下的外观 |
| 准确文字、屏录式讲解、图表、界面高亮 | HTML/CSS/SVG/JS → Playwright 截帧 | 帧数确定的无声视频，旁白独立进剪辑 | 中文字体、断行、最密字幕、旁白触发点、回跳同帧一致性 |

## Seed3D 或 Blender 资产交给 Three.js

1. **先做资产交接。** 解包 Seed3D 交付的 ZIP，保留原始网格和贴图。把实际采用的 GLB 和本地依赖放在场景入口下。Khronos glTF-Validator 能给出结构问题和资产统计，建议先处理缺资源、非法索引等错误，再对照原图看瓶口、标签和隐藏面。若上游场景包含多个物体，保留统一的单位和相对尺度。Studio 单物体模板按包围球居中并缩放，逐物体套用会丢失产品间的尺寸关系。[Validator 用法与报告](https://github.com/KhronosGroup/glTF-Validator/blob/75f9f56eb5ccfba7fd2dfb4f30aea046c4ca5a6c/README.md) · [本地转台模板](../../skills/film-production/assets/three/index.html)
2. **锁定材质跨工具的表现。** Blender 用可导出的 Principled BSDF 节点连接基色和金属/粗糙度纹理。自定义程序材质可烘焙到 UV 贴图，再用拟采用的灯光试渲。Three.js 中手工加载的基色和自发光颜色图标注 sRGB，法线、粗糙度等数据图保留数据色彩空间。用同一机位把实际 GLB 的目标截图和品牌图稿对照，重点看标签、镜面高光和透明边缘。定位问题时可用 Khronos 的 WaterBottle 样例作对照，判断偏差出在导出资产还是当前场景的光照与显示设置。[Khronos 导出器材质规则](https://github.com/KhronosGroup/glTF-Blender-IO/blob/04ef1f08ad956545e6b4edd8528a378ad5031346/docs/blender_docs/scene_gltf2.rst) · [Three.js 色彩管理](https://threejs.org/manual/pages/color-management.html) · [WaterBottle 测试资产与署名](https://github.com/KhronosGroup/glTF-Sample-Assets/blob/e124e8d8d7330a5372bc2b4d00d39a4a9d7997ea/Models/WaterBottle/README.md)
3. **按资产实际扩展准备加载器。** Studio 固定 `three@0.180.0`，复制核心模块、GLTFLoader 和 BufferGeometryUtils。含 Draco 或 KTX2 的资产还需匹配版本的解码器/转码器并显式配置本地路径。一次性预演也可以导出未压缩副本。用离线渲染入口实际打开网格，确认本机能读纹理后再批量出帧。[r180 的 GLTFLoader 实现](https://github.com/mrdoob/three.js/blob/0af9729d0c143a86a1d725d6e2c3ad83301f3f34/examples/jsm/loaders/GLTFLoader.js) · [本项目依赖清单](../../skills/film-production/scripts/prepare_three.py)
4. **让镜头可跳帧。** 例如 24 fps、6 秒转台共 144 帧，角度取 `2π × frame / 144`，渲染第 0–143 帧，循环时首尾之间仍有一步正常角度差。导入 glTF 动画时先激活目标动作，再用 `mixer.setTime(frame / fps)` 定位。把镜头预演交给 Seedance 时，单独提供身份参考和已审核的动作短片。预演负责机位和动作方向，生成后的接触点仍需逐镜查看。[r180 的 AnimationMixer.setTime](https://github.com/mrdoob/three.js/blob/0af9729d0c143a86a1d725d6e2c3ad83301f3f34/src/animation/AnimationMixer.js) · [本项目三维镜头流程](../../skills/film-production/references/three.md)

## Blender 的制作与返工

BlenderProc 的基础示例用文件指定多个机位，将世界变换矩阵逐个注册，并在同一场景导出渲染结果、法线和深度。这对影片最值得借鉴的是保存坐标、镜头、灯光及通道，使材质修改后能在同样机位复查。商品转台可先固定正、侧、后及标签特写，单独修 UV、法线或标签。零件装配另保存接触前、接触和动作结束的视图。此处借用示例的方法，Studio 使用自己的 Blender 工程或脚本即可。[BlenderProc 基础示例源码](https://github.com/DLR-RM/BlenderProc/blob/76bd8b82ee19489843578ff045298642197bf883/examples/basics/basic/main.py)

长镜头先存 PNG 序列，需浮点后期或额外通道时选 EXR。下面假设已有设为 24 fps 的 `product.blend`，渲染帧 1–144。先看一张动作代表帧再渲染全段。命令行从左到右执行，帧选择放最后。图像序列允许单独补坏帧；编码时明确起始帧和 fps，防止复用上次工程遗留的尾帧。[Blender 命令行渲染](https://docs.blender.org/manual/en/3.1/advanced/command_line/render.html) · [Blender 图像序列工作流](https://docs.blender.org/manual/en/4.0/render/output/animation.html)

```bash
mkdir -p frames
blender -b product.blend -o //frames/product_#### -F PNG -f 73
blender -b product.blend -o //frames/product_#### -F PNG -s 1 -e 144 -a
ffmpeg -framerate 24 -start_number 1 -i frames/product_%04d.png \
  -frames:v 144 -c:v libx264 -pix_fmt yuv420p product.mp4
```

这里假设命令在 `product.blend` 所在目录运行，场景输出含文件扩展名，尺寸为偶数。上述 MP4 用于整幅画面，需叠到实拍上时把 RGBA 帧交给合成环节。先让半透明物体在深浅两种底色上试合，检查预乘方式和边缘。需要连续动力学时，先按整段算好并打包模拟缓存，再分段渲染。记录实际的 `blender --version`、引擎、相机、色彩变换和外部贴图。本项目环境通过 apt 请求 Blender，另有 Linux x86-64 的 3.0.1 固定包安装脚本，使用哪一种以当次二进制为准。新版节点和材质跨版本交付前做代表帧回放。[环境配置](../../config/environment.json) · [备用安装脚本](../../skills/film-production/scripts/install_blender.sh)

## HTML/CSS/SVG/JS 和 Playwright 的制作与返工

Motion Canvas 的 Renderer 把播放帧和当前场景帧传给 exporter，等待导出后继续。Studio 的入口则是 `async window.renderFrame(frame, context)`。做 7 秒讲解卡时，先把音频的句段时间换到成片帧，再让指标、光标、高亮框和字幕按相应帧取值。所有位置从当前帧计算；CSS/Web Animations 暂停后显式设置进度。这样 4 个 worker 分段渲染也能从同一时间轴取样。涉及视频时等待 seek 与解码完成后再截图。[Motion Canvas 的 Renderer](https://github.com/motion-canvas/motion-canvas/blob/7b91435c301d530351dcf5ebb91dd139c002e405/packages/core/src/app/Renderer.ts) · [Studio 帧工具](../../skills/film-production/assets/frontend/frame-utils.js)

本地化字体、SVG、图片和 JS。Playwright 截图实现会等待字体就绪，Studio 还会检查声明的字体是否失败、等待图片解码并屏蔽外网。字体加载成功后仍要看中文、数字、小字号与换行的实际效果。先核对最密的一帧，再渲染包含字幕切换和高亮动作的短段。Studio 在该段对中间帧做回跳前后 PNG 对比，收据记录输入哈希、编码尺寸、帧数和浏览器版本。单张 preview 的回跳只覆盖同一帧，要检查动画状态残留应渲染一小段。[Playwright v1.61.0 截图实现](https://github.com/microsoft/playwright/blob/1cc5a90cfa3eaa430b1a991963100f95126caa47/packages/playwright-core/src/server/screenshotter.ts) · [Studio 截帧与编码](../../skills/film-production/scripts/render_frontend.py)

以 6 秒 Three.js 镜头为例。把 `SKILL_DIR` 指向挂载的 film-production 目录，按模板准备 `scene/index.html` 和 `scene/assets/subject.glb`。以下预检、预览和短段使用同一组输出规格；纯 HTML 页面可省去 prepare_three 和 `--webgl`。建议用目标分辨率实测一段包含最重材质或最大字幕的画面，再按本次耗时决定 worker 数和分段长度。[Studio 三维渲染入口](../../skills/film-production/references/three.md) · [前端与字幕的工程约定](../../skills/film-production/references/narration-frontend.md)

```bash
python3 "$SKILL_DIR/scripts/prepare_three.py" --project scene
python3 "$SKILL_DIR/scripts/render_frontend.py" doctor --webgl --output scene/webgl.json
python3 "$SKILL_DIR/scripts/render_frontend.py" preview --webgl --html scene/index.html \
  --width 1280 --height 720 --fps 24 --frame 72 --total-frames 144 --output preview.png
python3 "$SKILL_DIR/scripts/render_frontend.py" render --webgl --html scene/index.html \
  --width 1280 --height 720 --fps 24 --start-frame 60 --frames 24 --total-frames 144 \
  --workers 2 --output shot-test.mp4
```

遇到后半段画面重复，从分段参数查起，每段都传同一 `--total-frames`。遇到品牌色偏差，保留同帧 Blender 输出、浏览器截图和编码后解码帧，依次检查贴图色彩空间、灯光与显示变换、编码合成。遇到只有局部缺陷的镜头，保留声音时间线，回到首次出现偏差的环节修正，再替换同帧数的镜头段。

## Remotion 的可编辑镜头

需要同一设计批量换数据、交付可编辑的 React 工程，或让多个信息层跟随同一条帧时间线时，可以把一个镜头建成 Composition。用同一份 props 生成审稿帧和视频，重点比较换成长文案后的换行、Sequence 交界处的时间和最后一帧。Studio 自带模板已在本地用 Node 22.16.0、Remotion 4.0.546 和 Playwright Chromium 完成锁文件安装、第 24 帧 PNG 预览及 H.264 渲染。用 ffprobe 解码计数，输出为 1280×720、24 fps、48 帧。本例覆盖参数化图卡的基础渲染；复杂实拍素材、多轨混音与线上沙箱耗时需按镜头实测。[Studio 模板与命令](../../skills/film-production/references/remotion.md) · [Remotion 渲染文档](https://www.remotion.dev/docs/cli/render)
