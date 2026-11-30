# Seed 视觉工具如何进入一条制作时间线

核查日期为 2026-11-24。下文采用本场景的方舟模型 ID。开源项目提供了调用、素材流转和检查的源码证据。三种模型的输出质量仍取决于具体素材，本次调研没有调用付费推理。

| 镜头需求 | 工具和中间产物 | 交给下游之前看什么 |
|---|---|---|
| 同一主体的主视觉、分层场景、可动前景 | Seedream 5.5，参考主图、透明 PNG、底图和图层坐标 | 产品轮廓与数量、文字、透明边缘、移动前景后露出的背景 |
| 人物表演、物体运动、已有视频的定点修改或续写 | Seedance 2.5，候选视频、原声、实际末帧、任务收据 | 身份、接触前后、内部切镜、接点运动方向和声音 |
| 同一物体反复转台、遮挡、多个精确机位 | Seed3D 2.0，带纹理与 PBR 材质的静态网格 | 文件完整性、正侧背轮廓、尺度、轴心、材质和背面依据 |

## Seedream 5.5 · 先得到可反复使用的画面部件

**先定主图，再改一个有镜头意义的变量。** 将用户提供的产品照或已通过美术审核的主图保留为身份依据。为各参考图写明职责，如“图一决定壳体、把手和按钮位置，图二仅提供晨光方向”。每次编辑保留上一轮被采用的输入和结果。收片时把新图与原始主图并排，以最终裁切比例检查突出部件、边角、道具和文案留白。若偏差从某轮开始，回到最后通过的图继续。型号为 `doubao-seedream-5-5-261028`。[官方教程](https://docs.volcengine.com/docs/ark/seedream-5-5?lang=zh) · [版本资料快照](../../../../common/docs/seedream/seedream-5-5.md)

**先按动画需求决定拆几层。** 例如将产品海报拆为底图、产品、前景叶片三部分，背景做慢推，叶片做小幅视差，价格和字幕在后期按原稿排版。请求中限制输出数量并说明每层用途。保留层级、包围盒、画布尺寸、原始透明图和底图。先按原坐标重组一帧，再把前景移至计划中的最大位移，检查被遮挡处是否需要补画。OCR 可为规整文字给出初始内容、位置和近似样式，品牌名、数字与单位应逐字对照原稿。[官方分层与 OCR](https://docs.volcengine.com/docs/ark/seedream-5-5?lang=zh) · [本场景请求约定](../../skills/film-production/references/seed-media.md)

**透明边缘要在运动中检查。** 单个前景使用透明 PNG；把细发丝、玻璃和软阴影分别叠到深浅底色上，按成片尺寸做一次缩放。出现暗边时先核查缩放阶段的 alpha 处理。ComfyUI 的 5.5 拆层节点以原始底图尺寸解释包围盒，标记缺失或退化坐标，并在调整图层尺寸前预乘 alpha。使用其他渲染器时要核对其输入约定，避免重复预乘。[ComfyUI 固定提交，坐标检查与重采样](https://github.com/Comfy-Org/ComfyUI/blob/da8bd08e48deee74d9f6c3bc00aed365b00ec209/comfy_api_nodes/nodes_bytedance.py#L1530-L1605)

## Seedance 2.5 · 按剪辑意图选择控制方法

本场景配置的是常规版 `doubao-seedance-2-5-260628`。提交参考图、动作预演和声音时，按数组中的顺序给素材编号并写明各自控制什么。建议把提示词写成可观察的动作，例如“固定侧近景。开头指尖和按键之间有空隙，随后指尖落在左键中央，按键下沉，手离开，机器留在原位。使用图一的按钮排列，只沿用视频一的动作节奏”。验收时从视频中找出接触前、接触和分离三帧，再连贯观看该区间。时间戳表达创作意图，采用点以真实输出为准。[官方 2.5 教程](https://docs.volcengine.com/docs/ark/seedance-2-5?lang=zh) · [官方提示词指南快照](../../../../common/docs/seedance/seedance-2-5-prompt-guide.md)

| 任务 | 本场景选择 | 审核与返工 |
|---|---|---|
| 剪接两个机位，需共享画面端点 | `frames`，用已审核的上一段实际末帧作下一段首帧，保持自适应画幅 | 检查接点前后速度、视线和运动方向。位置吻合但速度突变时，可调整采用区间或另选动作匹配点 |
| 主体、运镜、节奏有不同来源 | `reference`，传实际参考图、视频和适用的音频，分别声明身份、动作与节奏依据 | 看运动峰值和遮挡后再出现的主体。若辅助视角与实物冲突，替换参考后仅重做相关镜头 |
| 已有镜头有局部缺陷 | `edit`，说明区间、变更目标和保留项，本场景使用 `duration=-1`、`ratio=adaptive` | 对比修改区间两端之外的画面与音轨，确认人物、时长、节拍和产品外形 |
| 需要延续同一动作与空间 | `extend`，显式给出续写方向、下一动作及结束姿态 | 先按实际输出核对接缝是否有重复动作、跳帧或残留原声，再裁切 |
| 相机和调度昂贵，想先挑候选 | 常规版 480p Draft，接受后用 `promote` 引用同一已完成样片 | 保留样片任务 ID 和收据，再验收高清输出。若需要更换参考或动作，先做新样片 |

这些 `mode` 名称属于制片脚本。方舟依据输入角色与提示词意图识别任务。开源 ComfyUI 用独立的升级节点接收 `draft_task_id`；BytePlus 的可读工作流把一次文生视频和两次延长接入同一拼接节点，另一份工作流把商品参考、镜头指令和独立 TTS 分开。可借鉴素材依赖关系。本场景沿用自己的任务 ID、路径、失败恢复和音频时间线。[本地请求构造](../../scripts/seed_media_request.py) · [ComfyUI 样片升级](https://github.com/Comfy-Org/ComfyUI/blob/da8bd08e48deee74d9f6c3bc00aed365b00ec209/comfy_api_nodes/nodes_bytedance.py#L3310-L3350) · [BytePlus 延长工程](https://github.com/byteplus-sa/ComfyUI-BytePlus-ModelArk/blob/e6a386831c80434ae3b91e75b79a9049b78ee85b/docs-site/public/workflows/seedance-video-extension.json) · [商品视频工程](https://github.com/byteplus-sa/ComfyUI-BytePlus-ModelArk/blob/e6a386831c80434ae3b91e75b79a9049b78ee85b/docs-site/public/workflows/image-to-ugc-video.json)

**把返工交给出错的环节。** 场景已有的咖啡机验收中，推镜造成片尾裁切，制作方直接改用同一素材中更早的完整帧定帧。蒸汽棒的入缸动作则涉及空间关系，制作方调整了首帧中奶缸的位置。后者仍缺乏足够证据证明入缸后的完整几何关系，最终保留未通过结论。由此得到的制片建议是先判断缺陷能否靠选段解决；必须展示机械动作时，机位要能看见接触过程，必要时换用实拍或准确建模。此案例记录原项目生产结果，具体模型版本须按对应历史记录判断。[咖啡机镜头与返工记录](../../acceptance/complex-espresso.md)

## Seed3D 2.0 · 让静态网格成为可复用的镜头资产

1. **先定镜头是否需要网格。** 仅横移的平面海报用分层即可。反复绕拍同一件商品、让它被其他物体遮挡，或在多个机位复用固定灯光时，再考虑重建。选一张主体清晰、可见主要形状、背景易分离的源图。记录照片能证明的细节和需要其他视图验证的细节；机械内部或精确开合应从实物资料、CAD 或可控部件取得依据。[方舟 Seed3D 2.0 接口](https://docs.volcengine.com/docs/ark/create-3d-generation-task-api?lang=zh) · [本地三维制作约定](../../skills/film-production/references/seed-media.md)
2. **先验证低档网格。** 本场景对 `doubao-seed3d-2-0-260328` 接受一张参考图，新任务请求 GLB，结果按 ZIP 落盘。保留原始 ZIP、解包的 GLB、贴图、源图和收据。可在具有 Khronos 校验器的环境运行 `gltf_validator -r model.glb`，查看同目录的 `model.glb.report.json`；校验器可以识别 GLB 结构和资源问题。随后导入实际播放端，看包围盒、朝向、枢轴及材质在灯光下是否正常。[模型输入与输出](../../../../common/docs/seed3D/create-3d-generation-task-api.md) · [Khronos 固定提交与 CLI 用法](https://github.com/KhronosGroup/glTF-Validator/blob/75f9f56eb5ccfba7fd2dfb4f30aea046c4ca5a6c/README.md#command-line-tool-usage)
3. **用成片机位判断细节是否值得重建。** 以实际镜头的距离、光线和分辨率输出正、侧、背及最接近相机的一帧，核对把手孔洞、边线、重复部件和贴图接缝。模糊纹理可改用授权图稿贴图；隐藏面的形状与实物冲突时，补实拍侧背参考、手工修网格或限制相机角度。仅在轮廓确实会从更多多边形受益时升档。[Three.js 导入与预演流程](../../skills/film-production/references/three.md)
4. **给下游它能读取的素材。** 三维转台可直接出片。需要 Seedance 生成光效、写实环境或动作时，导出审过的静帧或预演视频，分别作为身份或摄影机运动参考，把时码、机位和源网格 ID 留在工程。由同一网格生成的多个视角可以保持几何自洽；若背面来自单图推断，这些渲染不能独立证明真实背面。[本场景视觉工具交接](../../skills/film-production/references/seed-media.md)

## 开源样例的适用范围

ComfyUI 的节点源码和 BytePlus 的工作流均调用远端生成服务。前者按版本映射模型 ID，后者能直接检查工作流 JSON 中每个节点到底选了哪个版本。例如 BytePlus 的拆层模板在本次固定提交中选的是 Seedream **5.0 Pro**；验证 5.5 的层数、坐标和透明度处理，应查 5.5 官方文档及 ComfyUI 的 V2 拆层节点。Khronos 校验器检查下游资产格式，真实背面形状和镜头观感仍需用参考图、实物或渲染验证。本次核读上述三个固定提交的源码或工作流，没有运行上游工程或重新评测模型。[拆层模板](https://github.com/byteplus-sa/ComfyUI-BytePlus-ModelArk/blob/e6a386831c80434ae3b91e75b79a9049b78ee85b/docs-site/public/workflows/seedream-layer-separation.json) · [5.5 拆层节点](https://github.com/Comfy-Org/ComfyUI/blob/da8bd08e48deee74d9f6c3bc00aed365b00ec209/comfy_api_nodes/nodes_bytedance.py#L1343-L1383)
