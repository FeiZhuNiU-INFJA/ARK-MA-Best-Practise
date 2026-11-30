# GIS预装与确定性地图捕获

MapLibre GL JS用于地图投影、GeoJSON、瓦片与路线表现；CesiumJS用于真实地理坐标的椭球、相机和空间路径；Turf用于地理数据运算。库预装只说明可执行包已就绪，不证明某个地图服务、地形、影像或Ion token可用。优先用用户给定/授权数据；自有示意数据标明图解身份，不伪称真实测绘边界。

## 固定运行合同

候选Environment预装`maplibre-gl@5.24.1`、`cesium@1.147.0`、`@turf/turf@7.4.0`。MapLibre固定这个发行版以同时提供由Node导入的入口及本地浏览器UMD、CSS和独立CSP worker。模块根为`/workspace/anything2video/node-runtime/node_modules`，正常浏览器捕获入口映射同源`/_a2v_modules/`，无需CDN或每任务npm安装。

Node解析使用明确模块锚点，任意任务cwd下的bare import不保证可用：

```javascript
import {createRequire} from 'node:module';
const require = createRequire('/workspace/anything2video/node-runtime/package.json');
const turf = require('@turf/turf');
const cesium = require('cesium');
// 需要ESM时先require.resolve，再import(pathToFileURL(实际入口).href)。
```

MapLibre浏览器页面加载：

```html
<link rel="stylesheet" href="/_a2v_modules/maplibre-gl/dist/maplibre-gl.css">
<script src="/_a2v_modules/maplibre-gl/dist/maplibre-gl.js"></script>
```

常规UMD包含worker；明确使用CSP构建时才按官方独立worker合同设workerUrl。GeoJSON样式版本8，数据、字体、样式与纹理加载完成后设a2vReady；不依赖renderFrame外的自由运行相机动画。

Cesium页面在加载库之前声明静态资源基址：

```html
<link rel="stylesheet" href="/_a2v_modules/cesium/Build/Cesium/Widgets/widgets.css">
<script>window.CESIUM_BASE_URL='/_a2v_modules/cesium/Build/Cesium/';</script>
<script src="/_a2v_modules/cesium/Build/Cesium/Cesium.js"></script>
```

Workers、Assets、ThirdParty、Widgets走同源。无外部影像时Viewer明确`baseLayer:false`，可用椭球和已声明图解颜色；不可让默认Ion请求把无影像图解误判为缺依赖。

## 帧捕获

工程显式声明本次`window.a2vSpec={width,height,fps:'60',count}`，数值与正常入口参数一致。每帧绝对从frame/fps计算相机、路径推进、标注与透明层状态，`renderFrame(frame)`可以返回Promise，正常捕获会等待它。MapLibre在更新相机/数据后等待对应实际render完成；Cesium绑定绝对clock/currentTime并实际scene.render，不能只改变对象后立刻截前一帧。实际地图/地球canvas尺寸与设计区域一致；完整页面按正式画幅捕获，不以测试身份降规格。

正常入口：

```bash
"$A2V_PYTHON" /mnt/skills/a2v-code-clips/scripts/capture_browser.py \
  --html <实际工程HTML> --project-root <实际工程资源根> \
  --frames <新版本连续帧目录> --movie <新版本片段mp4> \
  --evidence <新版本捕获证据目录> --output-mode h264 \
  --width <本次宽> --height <本次高> --count <本次完整帧数> \
  --fps <本次fps> --implementation browser_webgl
```

browser-events/capture-result分别给真实资源、错误、就绪与输出规格。Node解析、浏览器可见像素、地理坐标正确、时间线与最终消费是不同证据；不以包存在代替制作完成。

## 用户明确要求安装

原文明确要求安装且目标版本未预装时，保存原文和具体版本后在本任务`source/runtime/node`安装：

```bash
npm install --prefix <实际任务source/runtime/node> --save-exact <包@版本> \
  --cache <实际任务缓存目录>
```

宿主保存完整stdout/stderr和退出码；不以末尾echo掩盖失败。消费者从该独立package.json创建createRequire；浏览器任务依赖放显式project-root内并用工程相对URL加载。正常HTTP入口不会将任意外部目录挂为预装根。预装目标版本直接复用，只有用户指定不同版本或明确要求重装才再次安装。这里不允许系统级安装、改共享预装根或安装替代声音模型。
