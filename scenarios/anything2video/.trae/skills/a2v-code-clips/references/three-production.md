# Three.js实体导入、图形与可寻帧输出

本文以`three_webgl`方法为主。WebGPU、TSL与R3F有不同接口，不能把它们的组件或后处理当原生Three.js类。普通制作直接按公开模块映射与捕获入口组织完整工程，不先查安装包、exports、版本或源码；Git来源中的r186不是MA执行版本。运行中实际加载的模块、资源和浏览器信息由正常捕获回执记录，安装与接口兼容性由部署者验证。

## 1. 建立世界与层级

声明单位、Y-up、地面、物体尺寸、相机up和观察目标。转Blender Z-up时保存轴转换，不通过随手转90度猜地面。

层级按运动关系：`productRoot`控制整件，`capRoot`控制盖，标签挂在自己的部件。Geometry局部原点与Group pivot分开；整件转动不应把标签留在世界空间。

实体轮廓来自真实参考图→Seed3D GLB，已有授权模型保来源复用；包括瓶身、外壳、道具与复杂实体管线，不再由Lathe/Extrude/Cylinder造主体或部件。按[模型导入合同](mesh-import-and-explanation.md)核实际资产、hash、尺寸、材质贴图和层级，再在外层Group中装配与运动。曲线/Tube用于已声明的数学示意或运动轨迹时，保剖面、细分、法线与尺度，不把示意叫实体工程模型。

实例适合大量重复对象；每实例稳定ID、颜色、transform与seed。实例边界要涵盖全部运动范围，更新矩阵后按实际API更新属性/边界。不要把不同产品结构都实例成同一基本球。

## 2. 相机

正交适合关系、尺寸比较和技术图；透视适合空间和棚拍。保存fov/aspect/near/far或正交范围；裁剪值依场景尺度，不将near设极小far设极大浪费深度精度。

相机路径为可编辑曲线或直接函数，观察点也可编辑；用轨迹位置与目标求朝向。不要每帧围绕“上次位置”累加误差。相机靠近物体时DOF与裁剪需同时考虑。

## 3. PBR与贴图

`MeshStandardMaterial`适合通用PBR；`MeshPhysicalMaterial`用于需要的透射、涂层等；unlit适合准确颜色技术图。玻璃使用当前真实支持的transmission/thickness/ior与背景，单纯`transparent + opacity`只做alpha混合。

透明水珠、清冰和有色液体按自有[商业光学制作](three-commercial-quality.md#水珠清冰与透射体)落实接触几何、透射、体积和实际背景。不能用白色实心球冒称冷凝水，不能用低透射、高粗糙的浅色方块冒称清冰；数值是设计起点，真实成像另观察。

颜色贴图按sRGB，normal/roughness/metalness/AO按数据空间。GLTF加载器处理的材质别无依据重复改色空间。贴图资源真实存在并ready，远程临时CDN不是完整源包。

基色、粗糙和金属以材质含义配置；环境反射负责金属可见，不用提高曝光救黑金属。半透明物体排序、depthWrite和双面行为按用途处理；将所有材质设transparent会引出排序和边缘问题。

软垫、织物、塑料与点缀金属分别建材质；耳垫不能靠亮银高光表现柔软。真实或确定性制作的normal/roughness纹理保源与尺度，低强度微结构在近景仍可读，UV沿实际曲面。缝线顺着曲面弧长与切向排布，不用一圈黑方块代替。头梁、耳罩与铰链有完整连接和父子轴，动作极值仍相接。

## 4. 光、环境与接地

有背景不代表有环境照明；有environment不必须把HDR画成背景。用授权环境或程序化场景环境，按实际版本预过滤路线准备粗糙表面反射。

面光可以形成宽软条反射，实际WebGL辅助库和支持材质须确认；原生RectAreaLight通常不提供shadow-map投影，接地可另用相容的阴影灯。Point/Spot强度和衰减随真实版本与尺度，Directional与环境强度不是同一功率单位。

阴影需renderer、light与cast/receive对象共同开启。收紧shadow camera范围和near/far以集中分辨率；bias/normalBias按尺度从小调整，太大造成物体浮离。不要为阴影一律全场开多盏点光，点光可能带六面深度成本。

移动投影物时更新阴影，静态阴影可按实际接口缓存。简单技术图可使用明确登记的软阴影贴片，位置与物体高度同步；它是风格化近似，不冒称物理正确或真实几何接触证明。

AO只补邻近接触，不替代主光与投影。地面位置在几何上与物体接触，不能用黑圆遮住浮空。

## 5. 后处理顺序与目的

先不加效果把形体、材质与光设清楚，再按目的加：

| 效果 | 用途 | 控制重点 |
|---|---|---|
| bloom | 发光件和有限亮边 | 阈值/强度、HDR范围；不让标签和所有白面发光 |
| AO | 近接缝/接地信息 | 半径随尺度，避免脏黑边与屏幕漂移 |
| DOF | 引导视线 | 焦深与主题，不能虚掉接口与文字 |
| outline | 技术选择/明确轮廓 | 可见/遮挡边、宽度和对象集合 |
| 抗锯齿 | 细线、轮廓与文字边缘 | 实际composer缓冲、方法与目标像素 |

常规WebGL composer以场景渲染→线性空间效果→合适抗锯齿→显示输出转换组织；某些FXAA实现需sRGB输入应放转换后。每个pass的输入约定按版本确认，不能套死排序。

显示转换/tone mapping只发生在既定位置一次；自定义shader和OutputPass职责对齐。不要将线性数据直接当sRGB图，也不要反复gamma修“变灰”。

采用composer时只捕获最终composer输出；随后再`renderer.render()`会覆盖效果。buffer的像素数、MSAA和alpha须实际确认，renderer的antialias不自动覆盖composer。

选择性bloom保对象选择集合和恢复逻辑；临时暗材质/背景修改须在finally恢复。依赖历史的TAA、运动模糊和film随机不能直接随机seek；预计算或从固定起点暖机，记录通路。

## 6. shader：稳定而有意图

uniform从当前frame求值。法线、位置、相机方向必须同一坐标空间；非均匀缩放时法线用正确逆转置，不直接`mat3(modelMatrix)`。displacement需要足够几何细分，位移后阴影/法线与边界同步处理。

Fresnel可增强风格边缘，不能替代金属/玻璃光学。toon量化N·L，dissolve用固定噪声与阈值随帧变化；其视觉效果是选择，不是“精确模型生成”。

下面是**未执行GLSL教材函数**，采用同一view space的输入：

```glsl
float rimTerm(vec3 viewNormal, vec3 viewDirection, float exponent) {
  float nv = clamp(dot(normalize(viewNormal), normalize(viewDirection)), 0.0, 1.0);
  return pow(1.0 - nv, exponent);
}
float threeBand(float ndotl) {
  float lit = clamp(ndotl, 0.0, 1.0);
  return lit < 0.25 ? 0.25 : (lit < 0.65 ? 0.60 : 1.0);
}
```

把这些函数接入完整shader时核当前声明、normal变换、颜色/显示转换与透明输出。几何颜色值与线性色不混用；GLSL/WebGL shader不能当WebGPU node material。

## 7. 从frame求状态

动画输入`frame`与有理fps，`t=frame*fps_den/fps_num`。位置、旋转、scale、相机、光、材质uniform、粒子都从t或frame直接设置。

下面是**未执行教学接口**，对象和渲染器由工程提供：

```javascript
const clamp01 = (x) => Math.max(0, Math.min(1, x));
const smooth = (u) => u * u * (3 - 2 * u);
function renderFrame(frame, cfg) {
  // 以本次明确运动窗求状态；总帧、事件密度和末态保持由计划指定。
  const u = smooth(clamp01(frame / Math.max(1, cfg.turnEndFrame)));
  product.rotation.set(0, cfg.turnRadians * u, 0);
  product.position.set(cfg.x, cfg.baseY, cfg.z);
  camera.position.set(...cfg.cameraPosition);
  camera.lookAt(...cfg.cameraTarget);
  scene.updateMatrixWorld(true);
  renderer.render(scene, camera);
  // 捕获紧接该render；如用composer，在此改为完整composer最终输出。
}
```

接正常浏览器捕获入口时，工程启动先设`window.a2vReady=false`；await实际纹理、字体与完整场景绑定，暴露`window.renderFrame(frame)`后才设true。帧函数不承担首次异步加载，顶层函数声明已存在不代表场景资源已就绪。

工程资源由capture_browser的显式`--project-root`提供，HTML在其job子目录时保相对URL；多job公共字体/贴图放共同根内。默认HTML父目录根只适合自足子目录资产，不能用`../`访问相邻字体。Three模块仍用固定`/_a2v_modules/`导入映射，资源根不会扩大模块或平台路径授权。

整圈转动用数值轴角；一般姿态用Quaternion slerp，注意最短路径。AnimationMixer的动作、权重、fade与loop有状态；随机seek须显式重建基态/权重或从固定起点求值，不能只设mixer时间却遗留上一帧fade。

模拟使用固定步长/缓存。粒子由seed、出生帧、寿命、速度等求解，不每次截图`Math.random()`重新排列。

## 8. 资源ready与捕获

准备Promise等候模型、所有贴图、字体和shader编译；失败可观察并取消，不能永远pending。使用部署合同已确认的公开API，在完整工程的ready流程中完成资源准备；不为选择compileAsync另查签名、源码或运行探针。shader编译失败、404、pageerror、上下文丢失进入正常捕获日志。

固定pixelRatio=1、drawing buffer与目标像素相同，CSS尺寸不代替buffer尺寸。完成帧设置、矩阵/动画更新与render后立即捕获；readPixels处理左下原点翻转、类型和色彩。显式render target或保留buffer按实际路径选择。

输出有alpha时沿整链确认：WebGL clear alpha、材质混合、composer buffer、后处理、读取、PNG/容器。黑背景不是透明，canvas截图有通道不证明中间效果保留alpha。

保依赖锁、本地资源、源码、配置、捕获入口和真实浏览器/Three/设备信息；SwiftShader按软件渲染器记录。确定性只声明同一受控环境可求帧，不承诺跨GPU/版本逐比特一致。

## 9. 用同一个实际 GLB 制作多个商品机位

本次用户提供的授权模型可复用；所有需新建实体统一参考图→Seed3D。从实际模型合同取得GLB路径/hash和精确task/model，保原包、响应与参考，不程序造主实体替代。按实际网格结构、包围盒、坐标、比例、纹理和材质设计完整工程，正常捕获后消费技术报告；本次要求效果观察时保关键机位与连续动作。精确工程结构仍需资料或CAD依据，生成不可见表面按未知登记。详见[模型与解释画面](mesh-import-and-explanation.md)。

用 [GLB 转台模板](../examples/glb-turntable.html) 复制成当前工程的 `index.html`，将选用的网格放入工程的 `assets/subject.glb`。模板从 MA 的本地 Node 模块读取 Three.js 和 GLTFLoader，运行现有 `capture_browser.py --implementation three_webgl`，模板 `turnFrames` 对应捕获 `--count`。模板归一化只用于镜头展示，原始网格与子部件变换仍保留；要还原实测尺度时在正式工程独立定标。

要给 Seedance 提供机位或运动参考，先用同一工程渲染出实际 PNG 或视频，单列为参考资产。让衔接 job 消费实际媒体；GLB、纹理和渲染入口留在代码工程，商品身份图仍独立绑定。主片、参考或两者的用途写在各自 job 和输出角色上。
