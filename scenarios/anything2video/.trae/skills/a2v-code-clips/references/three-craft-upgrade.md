# Three.js画面质量由具体工艺产生

先看剪影与结构，再做材质、反射、相机和运动。原始Box/Cylinder只是起点；近景需要曲率连续的轮廓、倒角、真实连接、分开的软硬表面与材料尺度。准确纹理、接缝和字形是真实资产或确定性源码，不能只有roughness数值而声称纹理已完成。

Three.js也可用于真人底片上的有体积边框、金属轮廓、状态物件和可控三维过渡，不强制重做产品主片。[完整透明金属框](../examples/three-sculpted-frame.html)落实厚度、圆角倒角、拉丝微法线、PBR和反射环境；它不替代人物表演或产品资料。造型、纹理、颜色、镜头与有效窗口按本次job改写，实际画面美感需真实观察，收录教材不等于MA已通过。

材质按物质区别：塑料是介电表面，金属需要环境反射和细微拉丝，玻璃有厚度、透射与体积吸收，织物有纤维尺度、法线与粗糙变化。颜色图标sRGB，normal/roughness/metalness/alpha保数据空间。UV、重复尺度和各向异性过滤按实际面与画面像素组织；GLTFLoader已设置的色彩不重复改。

反射环境不等于可见背景。PMREM用于实际场景环境，宽亮卡解释曲面，窄亮卡解释棱边；RoomEnvironment只是可调整的起点，不能每件都套同样棚光。RectAreaLight提供面积照明，使用已部署的RectAreaLightUniformsLib，不声称它投shadow-map；需接地时另设计相容阴影灯与地面。曝光只调整显示，不用它掩盖几何、纹理或黑金属问题。透明叠层没有地面时不造一个漂浮黑圆当接触影。

相机写明确焦点与占幅；需要辨认连接的视点给足空间，特写不要把盖、铭牌或亮卡横穿主体。运动由绝对frame求姿态与事件，先起势、迅速到达、再留读懂的时间；不在renderFrame累加rotation或mixer.update。骨骼/物理需从固定初态预计算并保缓存，不能任意seek后遗留上一帧状态。

后处理在清楚的形体、材质与光之后使用：bloom只增强有限发光件，AO补近接触，DOF只引导视线，outline只解释选择。composer缓冲采用正式尺寸与明确采样，renderer.antialias不会自动替composer抗锯齿。线性色效果后通常由OutputPass做一次显示转换；FXAA按实际输入颜色约定排。capture只取最终composer，不随后render覆盖。透明链的bloom可能改alpha，未经当前入口验证不承诺透明辉光正确；独立透明光层更容易保明确合同。

当前固定环境预装three@0.187.0及R3F/drei等；研读技能针对r186，这不是本次运行版本。采用稳定接口，不把新版HDRLoader、PCFShadowMap或WebGPU RenderPipeline假定在所有环境存在，不为制作安装依赖或读挂载源码探针。正常捕获记录真实模块字节、WebGL和完整帧才证明执行支持。

方法来源为CloudAI-X/threejs-skills中的materials、lighting、textures、animation、shaders、postprocessing专题，以及Three.js官方公开接口。研读范围、固定commit和许可另登记，本技能不引用、加载或调用第三方SKILL.md。可用OGL/R3F/Babylon/PlayCanvas或物理库只代表可选实现，当前任务仍按控制需求选择和实际验证。
