请执行 anything2video 第一轮端到端集成验证，直接产出，不停在计划。

主题：虚构无标识跑鞋「PULSE」，黑色织物鞋面、荧光青绿色中底，暗色摄影棚。
成片 10 秒，1280×720，24fps，16:9；快速有力，开头立刻见鞋与冲击动作。
这是流程验证样片，不是对参考 ZIP 的复刻。

先读取已挂载的五个 anything2video skills，生成简笔画分镜（箭头表示动作）。
然后实际执行以下四个必需分支：

1. 用已配置的 Seedream 5.5 生成一张真实产品摄影参考图；不要在图中生字。
2. 把该图交给 Seedance 2.5 生成 5 秒左右的产品镜头。鞋快速下落、压缩中底后
   弹起并稳定，低机位迅速小幅绕拍，产品材质真实，避免慢动作。保留生成原片。
3. Blender 创建约 2 秒的极简缓震层剖面示意动画：三层圆角结构快速压缩回弹，
   摄影灯光，青绿与黑色，CPU Cycles，16 samples 以下，640×360 原生即可。
   这是材质/机械示意，不要求复杂跑鞋建模。先记录环境，再渲染并检查几何。
4. 用 Python/Pillow 或可用的代码渲染工具制作动态标题、速度线、压缩回弹箭头
   和收尾。将真实 Seedance 镜头、Blender 插入段、代码动效合为 10 秒成片。
   建议：0–5 秒生成镜头；5–7 秒 Blender 示意；7–10 秒代码收尾，使用真实生成
   图片作为背景，并呈现动效。只加精确文字「PULSE」「即刻回弹」。

先以技术跑通为目标，单个生成镜头最多两次尝试。允许审美瑕疵但必须明确标注。
可用程序生成简短节拍/冲击声音轨，不需要旁白；不要使用未经授权的音乐。
不要输出商业参数或声称产品经过真实性能测试。

工作目录 /mnt/session/work/anything2video，交付目录 /mnt/session/outputs。
请最终交付 final.mp4、seedream-reference.jpg、seedance-source.mp4、
blender-insert.mp4、storyboard.png、contact-sheet.jpg、manifest.json、
verification.json、source.zip。核对视频解码、10秒时长、画幅、fps、音轨和全部
必需分支，再通过 ViewMedia 检查最终视频或联系表。打包脚本和 .blend。
若某分支失败，请修复具体错误并继续；不可用假素材冒充通过。
