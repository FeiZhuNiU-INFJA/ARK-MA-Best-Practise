# 用 Remotion 制作参数化动效镜头

凡需编写或修改画面代码，先完成[代码画面的参考流程](routes.md#代码画面的参考流程)，再实现对应镜头或图层。

用户给了 React/Remotion 工程、同一设计需要替换多组数据，或字幕、图卡和实拍层需要逐帧编排时，选择 Remotion。产品片可让 Seedance 提供运动底片，Remotion 按已确认的文案叠加型号与数字。若只是给现有片段加一行定时文字，已有剪辑时间线即可完成。

## 准备镜头工程

已有工程沿用其入口、composition ID、锁文件和包管理器。新镜头把随 Skill 附带的模板复制到独立工作目录。模板直接依赖使用相同版本的 Remotion 包。首次安装需要 npm 网络连接，商业使用按 Remotion 的许可条件执行。[官方许可](https://www.remotion.dev/docs/license)

用 `node -v` 检查运行时。模板在 Node 22.16.0 上验证；若沙箱的 Node 较旧，可运行 `npm install --prefix "$PWD/.node-runtime" node@22.16.0`，再执行 `export PATH="$PWD/.node-runtime/node_modules/.bin:$PATH"`。

在工程根目录运行下列命令，其中 SKILL_DIR 为挂载的制作 Skill 路径。示例生成 1920×1080、计划帧率、2 秒的镜头。浏览器路径取自沙箱现有 Playwright Chromium。

```bash
mkdir -p shots/title
cp "$SKILL_DIR/assets/remotion/"{package.json,package-lock.json,index.jsx} shots/title/
python3 -c 'import json; print(json.dumps({"fps":json.load(open("manifest.json"))["fps"]}))' > shots/title/shot.json
cd shots/title
npm ci --no-audit --no-fund
browser=$(python3 -c 'from playwright.sync_api import sync_playwright; p=sync_playwright().start(); print(p.chromium.executable_path); p.stop()')
npm run still -- preview.png --props=./shot.json --frame=0 --browser-executable="$browser"
npm run render -- shot.mp4 --props=./shot.json --codec=h264 --concurrency=2 --browser-executable="$browser"
ffprobe -v error -select_streams v:0 -count_frames -show_entries stream=width,height,avg_frame_rate,nb_read_frames -of json shot.mp4
```

## 按真实时间编排与交付

用 Composition 确定画幅、fps 和帧数。文字、色彩和数据作为 props；需要多版本时给 still 和 render 传同一份 `--props=./shot.json`。按 `useCurrentFrame()` 计算动画，Sequence 内的帧号从该段起点算起。配音字幕使用实际音轨的词时间，按项目 fps 换算。把媒体和字体放在工程内，检查最长文案、图层交接与最后一帧。[帧驱动原理](https://www.remotion.dev/docs/idea) · [官方渲染命令](https://www.remotion.dev/docs/cli/render)

把通过检查的 MP4 登记为镜头资产，记录源工程、锁文件和实际使用的 props。有独立旁白轨时，在最终混音中只采用一次。整个成片以 Remotion 为主渲染器时填写 `presentation.renderer.backend="remotion"` 和采用理由；仅用它制作片段时，按实际主后端登记。将实际采用区间放入原有剪辑时间线，按[合成与交付](rendering.md)复核编码后的画面与声音。
