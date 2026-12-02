# 数学动画、品牌动效和程序化二维镜头

按[镜头选型](routes.md#代码画面的参考流程)登记本镜参考。以下命令在影片工程根目录执行，`SKILL_DIR` 指向挂载的 film-production。三个示例镜头均为 2 秒。先在工程根目录读取计划帧率。

```bash
fps=$(python3 -c 'import json; print(json.load(open("manifest.json"))["fps"])')
frames=$(python3 -c 'import sys; print(round(2 * float(sys.argv[1])))' "$fps")
```

## Manim

公式变形、几何证明和参数联动使用 Manim Community 的 Cairo 渲染器。工程模板包含可直接渲染的 Orbit 场景；制作时替换为实际推导。用 MathTex 写公式时，沙箱环境配置提供 LaTeX 与 dvisvgm。中文标签使用 Text 和工程字体。用 run_time 和 wait 对齐实测旁白。

```bash
mkdir -p shots/geometry
cp "$SKILL_DIR/assets/manim/scene.py" shots/geometry/
python3 -m manim render --renderer cairo --format mp4 -r 1920,1080 --fps "$fps" \
  --media_dir "$PWD/shots/geometry/media" --output_file "$PWD/shots/geometry/shot.mp4" \
  shots/geometry/scene.py Orbit
ffprobe -v error -select_streams v:0 -count_frames \
  -show_entries stream=width,height,avg_frame_rate,nb_read_frames -of json shots/geometry/shot.mp4
```

核对实际帧数与计划并查看公式变化前后及关键几何状态。镜头的 base.producer 填 code，base.backend 填 manim，保留 Scene 源文件、实际采用的字体或其他输入和渲染命令。已有 Manim Community 工程沿用其 Scene 类名和依赖。

## Lottie Web

用户提供 Bodymovin/Lottie JSON 时，在工程内准备模板。把实际 JSON 放到 public/animation.json，随附图片按 JSON 中的相对路径放入 public，字体也随工程提供。SVG 播放器按输出帧号和源帧率定位。超出源动画时模板停在末帧，循环、裁切和片头留白按镜头要求显式编排。

```bash
mkdir -p shots/logo
cp -R "$SKILL_DIR/assets/lottie-web/." shots/logo/
(cd shots/logo && npm ci --no-audit --no-fund && npm run build)
```

## Motion Canvas

按 TypeScript 场景编排节点、运动和切换时，编辑 src/scene.ts，在 src/project.ts 登记场景顺序。已有工程可将原场景、元数据和依赖带入模板，保留原时间线。模板使用实际场景的播放管理器按帧 seek，再用 Stage 输出画布；渲染区间须落在场景时长内。

```bash
mkdir -p shots/diagram
cp -R "$SKILL_DIR/assets/motion-canvas/." shots/diagram/
(cd shots/diagram && npm ci --no-audit --no-fund && npm run build)
```

## 浏览器预检、预览和成片

以上两个 Web 模板在 Node 22 上构建。首次安装依赖需要 npm 源；构建后用本地 dist/index.html 渲染。下例取 Lottie 镜头，渲染 Motion Canvas 时将 shot 指向 shots/diagram。

```bash
shot=shots/logo
python3 "$SKILL_DIR/scripts/render_frontend.py" doctor --output "$shot/preflight.json"
python3 "$SKILL_DIR/scripts/render_frontend.py" preview --html "$shot/dist/index.html" \
  --width 1920 --height 1080 --fps "$fps" --frame "$((frames / 2))" --total-frames "$frames" --output "$shot/preview.png"
python3 "$SKILL_DIR/scripts/render_frontend.py" render --html "$shot/dist/index.html" \
  --width 1920 --height 1080 --fps "$fps" --frames "$frames" --total-frames 48 --output "$shot/shot.mp4"
```

两者的 base.backend 均填 html_browser，在镜头中写明所用工具。以浏览器为主渲染器时，按[前端契约](narration-frontend.md)登记 HTML 入口、预检、采用视频和 .render.json 收据。检查代表帧和短段的字形、动效、辅助图片；旁白和音效进入影片时间线。交付可编辑工程时保留源场景或原始 JSON、字体图片、依赖锁文件、构建命令和可离线渲染的 dist 目录。
