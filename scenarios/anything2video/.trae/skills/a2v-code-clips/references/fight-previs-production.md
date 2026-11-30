# 白模攻防预演

本页Blender制作方法仅用于用户明确要求Blender的任务，相关job保renderer_request用户原文。未明确要求时，运动参考与预演同样默认用本次可执行非Blender宿主，不能因白模或QA用途豁免选择规则。

本技能独立制作运动参考工程与真实视频，不调用其他技能，也不生成最终真人片段。白模用于看清重心、支撑、空间接触、道具刚性、动作弧线和相机；简洁外观由参考用途决定，全部身体部件、全部动作及正式尺寸/fps/源帧仍完整。

人物、身体部件和刚性道具同样属于实体建模，先导入真实Seed3D资产或有来源的既有模型。白模是导入后的参考材质选择，不豁免实体来源；不能再用球体/胶囊/柱体拼人物和武器。模型没有可动节点或骨架时，先根据已观察的形体与关节设计绑定并保真实权重、接点和可达域；单mesh不能假称已有独立肢体。IK控制骨、目标、坐标轴和轨迹是控制设施，不新建实体网格。

定向Git研读与采用边界见[源码方法记录](combat-source-methods.md)；教材和完整工程独立实现，外部旧接口不直接移植。

## 1. Blocking → breakdown → 连续运动

先定起势、攻防接触、卸力、转势和结束姿态，再补接触前后与迈步的breakdown，最后形成弧线和加减速。不是先做连续随机挥舞再找接触点。两人用稳定ID，地面Z=0，左右/前后轴明确；支撑脚锁在地面，移动脚卸重、抬起、落下后成为支点。髋带动肩、手和武器，反馈沿受力方向发生。

手部目标绑定真实握点，武器是独立刚体，固定长宽和握持关系。接触帧从两刃实际世界几何定义公共点，不能让手到位而武器穿身。两骨肢体用末端目标和弯曲方向求解，关节限位及可达域明确；IK/FK切换先姿态对齐再烘焙，不把旋转曲线切换误当世界位置不变。

工程按已部署Blender版本实现。`keyframe_insert`可保存逐帧的对象变换；需要操作Actions时使用实际slot/layer/channelbag，不移植旧`action.fcurves`。约束、NLA、物理和root motion若实际使用，保权重、层级与缓存；随机seek必须得到同一状态。运动预演不能靠降fps、插几张静帧或缩短计划时间窗。

## 2. 完整可编辑工程例

当前完整工程由本次真实导入模型、骨架或独立部件、动作数据、地面、灯光与相机组成；保分析式两骨求解、逐帧烘焙和真实坐标轨迹。原程序化双人白模工程已归历史经验，不能直接用于新实体生产。源码只构建场景，不调用render/save_as_mainfile，不另做捕获驱动；未在MA执行时记runtime_pending，不能声称动画、美感或接触已验收。

按照本次动作设计组织step/contact数据与完整美術规格，并显式接入已完成的模型/绑定结果。下面以本次源码声明了`--mesh-result --fps --count --width --height --samples --trajectory`为前提说明正常入口连接；必须读取当前源码真实参数，不能照抄未实现的选项：

```bash
"$A2V_PYTHON" /mnt/skills/a2v-code-clips/scripts/build_blender.py \
  --script <本次完整场景.v001.py> --blend <内部工程.v001.blend> \
  --evidence <本次构建证据目录> -- \
  --mesh-result <本次实际模型结果JSON> \
  --fps 60/1 --count 480 --width 1920 --height 1080 --samples 256 \
  --trajectory <内部source/mapping/previs-motion.v001.json>
```

Read实际build-result后，将其返回的同版blend交正常捕获；不猜结果路径，不先跑小窗或预览：

```bash
"$A2V_PYTHON" /mnt/skills/a2v-code-clips/scripts/capture_blender.py \
  --blend <真实回执的同版blend> --frames <本次完整源帧目录> \
  --output <内部参考视频.v001.mp4> --evidence <本次全帧证据目录> \
  --start 1 --count 480 --width 1920 --height 1080 --fps 60/1
```

用户明确要求Blender时，本页示例工程选`blender_cycles`、256 samples、完整尺寸与帧窗；不能把示例引擎当默认路线。本次实际选择其他已部署非Blender引擎时完整保存其同等用途的引擎设置，不静默降规格。接口参数来自本技能公开合同，场景参数来自当前完整源码；不能直接裸调Blender或另写预览/渲染脚本。保存资源和.blend由正常构建入口统一完成。

## 3. 交运动职责，保最终美感

producer可为`kind=reference, method=code_render, implementation=blender_cycles`，不是成片primary。其`spec.purpose=motion_previs`并保存本次`a2v.action-design/1`的clock/spatial/actors/exchanges/camera/reference_strategy。输出绑定实际MP4、源帧manifest、.blend、源码、轨迹及hash，源到目标时间映射明确。

轨迹结果`a2v.motion-previs-data/1`中的frames是本次工程的局部0基时钟，scene_frame为Blender真实场景帧；actors给root、feet、hands、blade端点和关节位置。设计contact_events与实际渲染解码分开记录。不能把预演坐标叫Seedance实测轨迹，不能由关节数值断言真人视频接触正确。

视频消费者只借声明的动作、机位和局部时钟，身份、服装、最终皮肤/衣料/金属响应与场景光另有明确来源。当前接口支持视频参考才绑定MP4；只有图片槽时按依赖派生实际姿态PNG或用简笔板，直接绑定真实PNG消费者。未附入的预演不能称服务已收到，静图不是连续速度约束。参考视频是否需要原声由用途决定，运动预演无对白并不免除完整广告的真实语音。

工程、源帧、轨迹、请求映射全留source；最终画面保持精美真人摄影。生成后审片仅在用户明确要求时执行，不以“预演”“精美”或正式制作名义追加多角度抽帧审核。
