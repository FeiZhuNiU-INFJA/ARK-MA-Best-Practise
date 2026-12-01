# 怎样用 16 个仓库改进 Studio 的美术与剪辑

与[仓库速查](video-aesthetic-skills.md)配套。逐项核查指定 owner 的固定提交，穿过集合再读三个上游实现。每项依次记录上游实际做法、从源码或案例看到的适用边界，以及在 Studio 中怎样制作和复看。案例中的数值属于原项目。

## 先看一段 Studio 仓内的影片

下图来自[仓库样片](../cut_v12-8539cd42.mp4)，1280 × 720，24 fps，全长 47 秒。按从左到右、从上到下，依次为 20、22、23、24、25、26 秒的源帧。本次用 FFmpeg 从实际 MP4 解码抽取，未改色或重排。

![地图与走廊段落的六帧缩略图，上排从塔楼入口切到警报地图，下排为人物穿越走廊](video-aesthetic-review.jpg)

**已经成立的调性。** 塔楼从人物所在的实景转为黑底白模，红色人形让危险在地图上变得可数；回到走廊，透视线和人物朝向重新把注意力带回行动。地图和实景承担不同叙事任务，两种画面质感可以共存。简单地给全片套同一 LUT 会绕开这里真正的选择。

**最值得试改的是警报的阅读顺序。** 22、23 秒的缩略图里，左上警报、红色目标和右下四格监控同时争夺注意。若导演要观众先知道“警报触发”，可以保留色彩与原切点，把监控内容的出现延后到目标被辨认之后；若要表现失控，则可以保留并发，转回走廊时尽快收掉辅助信息。两版优劣取决于这一拍究竟想让人读懂威胁，还是先感到混乱。检验时在目标尺寸正常速度看这一小段，问“最先注意到哪一项？下一镜的人在回应什么？”

**实际试改。** [播放 1.5 秒并排对照](video-aesthetic-monitor-ab.mp4)。取原片 22.0–23.5 秒共 36 帧，左边是原版，右边在合成画面上局部压暗四个监控窗口，再渐亮恢复。两边共用同一段声音、镜头运动与剪点。开头右侧可先读红色目标，等监控恢复后又回到原有密度；代价是失去四路监控同时报警的即时感。这是从成片模拟层级时序的局部试验，窗口后方没有可恢复的独立背景。

## 源码、制作方法与接入判断

### 1. ECC｜把参考变成可测的量

`grade.py` 把亮度和色度分开。亮度记录 L* 的累计分布，保留压黑或抬黑的曲线形状；色度按亮度区间统计 a*/b* 的中位数及绝对中位差，减少少数高饱和像素的支配。文件区分针对中性输入烘焙的 LUT 和可针对新素材重算的统计数据。

`cadence.py` 保留单镜长度、四分位数和中位数。`plan_shots` 用固定随机种子从镜长池抽样，保留长短差异，同时打散先后；末段过短时还能提前结束。测试中的离线风格描述与测量数据也有分别。 [grade.py](https://github.com/affaan-m/ECC/blob/4adeee6732a12d1540f49a4d50a38ce8c97f9a53/skills/taste-distillation/scripts/taste/grade.py) · [cadence.py](https://github.com/affaan-m/ECC/blob/4adeee6732a12d1540f49a4d50a38ce8c97f9a53/skills/taste-distillation/scripts/taste/cadence.py) · [test_distill.py](https://github.com/affaan-m/ECC/blob/4adeee6732a12d1540f49a4d50a38ce8c97f9a53/skills/taste-application/tests/test_distill.py)

**Studio 取舍。** Studio 已能绑定参考和最终时间线。续作可按开场、转折、结尾分别比较镜长与明暗，先匹配同场曝光，再选调色强度。肤色、商品色、黑位细节要在实物镜头检查。若同长镜头全部落在铺垫、高潮仍均匀切，说明统计相似但叙事节奏没有建立。

### 2. witcharon｜让产品决定一个动作，并知道何时收手

作者记录了一版由单张图延展的跳伞短片，画面堆满元素，产品对动作没有影响；后续版本让跳伞动作承担实拍感，又暴露出伞绳挡住标志的问题。赛车方案则让发车灯分别对应产品状态，一个题材内的物件同时承担品牌信息与时间。

审片指引比较同品牌已定稿作品与当前版，检查静音开场、手机尺寸可读性、接缝运动方向和接触音。案例库还列出这个系列已反复用过的手法，区分系列标志与重复创意。 [case-studies.md](https://github.com/witcharon/claude-reel-skills/blob/69edd7dd6b717bdd8a389e07ea6625deabd65e24/skills/reel-taste/references/case-studies.md) · [critique.md](https://github.com/witcharon/claude-reel-skills/blob/69edd7dd6b717bdd8a389e07ea6625deabd65e24/skills/motion-studio/references/critique.md)

**Studio 取舍。** 写广告分镜时把产品的动词落在一个可被拍见的因果上。例如“撤销”可以让刚排序好的项目回到原位；若换任意产品标志仍成立，就换动作。审片先看功能能否被读懂，再看签名动作是否压住真实 UI。极限运动、固定更新频率均属原作者的片型偏好。

### 3. g0dam｜分清观察、解释和待验证的风格假设

“爽剧动漫”示例的来源记录只有用户一句描述，明确没有视频和实测镜长。风格稿却已给出反转前短静默、反转后中心构图等细节。这些细节可以试拍，不能作为观察到的账号风格引用。

分镜指南要求动作切继承人物运动方向和道具状态；时间省略需要观众能从前后状态补全被跳过的过程。把掌控权的转移写成位置、手势或构图的变化，比连续几张好看的关键帧更能约束生成。 [source-log.md](https://github.com/g0dam/video-studio-skills/blob/a99151bc42f8de7a73a6ca3caa2ab10a6a653a46/examples/taste/high-payoff-anime-short-drama/source-log.md) · [taste.md](https://github.com/g0dam/video-studio-skills/blob/a99151bc42f8de7a73a6ca3caa2ab10a6a653a46/examples/taste/high-payoff-anime-short-drama/taste.md) · [shotboard-system.md](https://github.com/g0dam/video-studio-skills/blob/a99151bc42f8de7a73a6ca3caa2ab10a6a653a46/video-shotboard-director/references/shotboard-system.md)

**Studio 取舍。** Studio 的参考观察里可分别写“见到手停在门把上”和“推测角色在犹豫”。在镜头 purpose 里只选一种可验证的表现，如下一镜从门内听见手离开把手。只有文字 brief 时，写清是本片创作选择；取得新样片后再校准。

### 4. JohnChow90｜镜头卡最值得借的是动作分段

对比滑杆卡先静置旧状态，快速揭示新状态，回弹后停一下，再慢扫差异。遮罩边界和手柄位置要一致。作者特意写明用占位图调过的参数需要在真实素材复看。

整片能量弧给各段安排不同任务。仓内 Dolly Zoom demo 则把前后景分别变换，用平面合成构造纵深错觉。适用前提是层能分开且有可辨的空间参照；文字页面大幅缩放时，观众也可能只看到变形。 [before-after-slider-scrub.md](https://github.com/JohnChow90/video-shotcraft/blob/f0849ba478826cffc8f107b8054a6e08c0b943e3/references/shots/data/before-after-slider-scrub.md) · [promo-energy-arc.md](https://github.com/JohnChow90/video-shotcraft/blob/f0849ba478826cffc8f107b8054a6e08c0b943e3/references/sequences/promo-energy-arc.md) · [DollyZoomReal.tsx](https://github.com/JohnChow90/video-shotcraft/blob/f0849ba478826cffc8f107b8054a6e08c0b943e3/demos/camera/depth-layer-moves/DollyZoomReal.tsx)

**Studio 取舍。** 试用“快动作交代发生了什么，慢动作让人检验结果”。把同一真实对象放在前后两个状态的同一位置，停住时能指出改变之处再收镜。角色剧情可用手势与反应实现同一节奏，无须出现滑杆。

### 5. rsmed31｜把模糊反馈拆成可独立修改的变量

`rank` 先按节拍用途筛候选，依运动强度距离与方向偏好排序，扣除已用动作、同族动作和最近两次重复的分数。它读的是编辑计划，尚未看见画面。方向库给纪录式平静等方向配有合适的表现手法。

计划检查可发现版面或时间重叠一类问题。动作排序天然鼓励变化，但刻意反复同一机位恰能显出人物的一次变化；把扣分当作提醒即可。 [motion_pick.py](https://github.com/rsmed31/video-director-skill/blob/a0fac6bb8026ba74b1e78462998d952120e8ac30/skills/video-director/scripts/motion_pick.py) · [plan_lint.py](https://github.com/rsmed31/video-director-skill/blob/a0fac6bb8026ba74b1e78462998d952120e8ac30/skills/video-director/scripts/plan_lint.py) · [directions.yaml](https://github.com/rsmed31/video-director-skill/blob/a0fac6bb8026ba74b1e78462998d952120e8ac30/skills/video-director/references/directions.yaml)

**Studio 取舍。** “太忙”至少有切点频率、镜内运动、同时可读元素三个成因。先挑一项试改：保留人物语气和原切点，只延后图表标签。正常速度复看信息是否按顺序抵达；客户说的是“拖”时还应区分动作拖尾和字卡停太久。

### 6. fal-ai-community｜把摄影词放回可拍的空间

镜头语言表把推近关联到注意或领悟，把横移关联到空间发现。光线指南列出实际光源、光向、焦深和纹理对画面的作用；叙事 skill 另行组织多镜与连续性。一个提示里堆叠长焦压缩、广角贴脸和多次运镜，会失去可验证的对象。

同一场景可用固定侧机位等人物进入窗光，或跟随人物离开亮区。两案都可压低情绪，但前者让观众看清迟疑的时间，后者把发现延后。这里的解读是 Studio 的分镜示例。 [shot-language.md](https://github.com/fal-ai-community/skills/blob/ca79376d624d244e601f9182fa80b5bf66efec9c/skills/cinematography/references/shot-language.md) · [lighting-lens-color.md](https://github.com/fal-ai-community/skills/blob/ca79376d624d244e601f9182fa80b5bf66efec9c/skills/cinematography/references/lighting-lens-color.md) · [storytelling](https://github.com/fal-ai-community/skills/blob/ca79376d624d244e601f9182fa80b5bf66efec9c/skills/storytelling/SKILL.md)

**Studio 取舍。** 把谁在移动、何时显露什么、主光从哪里来写进 Seed 镜头，结尾约定一个可继承的姿态。判断候选时检查视线、轮廓和亮暗关系是否保住。只吸收摄影方法，模型路由继续走本项目实际可用工具。

### 7. cajias｜剧本的潜台词怎样变成一组镜头

`cinematic-director` 先拆表面事件、潜台词、情绪转折和视觉命题，再为每个戏剧节拍标人物状态及它需要的镜头。它允许一个段落停在反应或余波上。`ai-video-storyboard` 则面向跨多次生成的短片，用统一外观和分镜提示保持身份。

两者解决的问题不同：如果两个人的相互施压看不出来，统一服装和色调也救不了场面；如果权力关系清楚但道具换手，优先修连续性。导演风格库只在特定创作意图下选择。 [cinematic-director](https://github.com/cajias/agentic-video-skills/blob/204cefd08bbb87fd4681f1f2b0dccbc444a978c1/plugins/cinematic-director/skills/cinematic-director/SKILL.md) · [ai-video-storyboard](https://github.com/cajias/agentic-video-skills/blob/204cefd08bbb87fd4681f1f2b0dccbc444a978c1/plugins/ai-video-storyboard/skills/ai-video-storyboard/SKILL.md)

**Studio 取舍。** 在 Studio 已有 `purpose` 写清“观众在这一下理解谁改变了决定”；用前后景、视线或站位让这个决定可见，再约束下镜入画状态。对谈可把结尾留给听者，短产品演示则可以直接拍状态变化。

### 8. kmilo93sd｜按素材的可读时刻落刀

播客配方强调说话者与有意义的反应镜头，宽景能重建人物关系。屏幕教程配方把节奏交给实际操作。两种片都带人声，同一句末尾却可能要切到听者，或继续留在等待结果的屏幕。

调色章节给出另一条实际顺序：多机位先统一曝光和白平衡、匹配镜头，再叠创意风格。某机位脸色跳变时，统一加深一层风格 LUT 可能放大差别。 [podcast-to-youtube.md](https://github.com/kmilo93sd/agent-video-editor/blob/8e32c0aff64c445ef1e2b87bc04408a34d68c973/skills/editing-videos/recipes/podcast-to-youtube.md) · [narrated-screen-tutorial.md](https://github.com/kmilo93sd/agent-video-editor/blob/8e32c0aff64c445ef1e2b87bc04408a34d68c973/skills/editing-videos/recipes/narrated-screen-tutorial.md) · [color.md](https://github.com/kmilo93sd/agent-video-editor/blob/8e32c0aff64c445ef1e2b87bc04408a34d68c973/skills/editing-videos/references/color.md)

**Studio 取舍。** 把最难的剪口与它的前后句一起听。试一次声音先入，让观众先听到提问再看到对方；另试留在听者，判断反应是否提供新信息。教程先让最终数值可读再切。锁画译配时只在授权范围内改声音。

### 9. sub-level｜把“字卡没质感”定位到几帧

测量笔记从连续帧提取字形明暗边界，量可见字高占画幅的比例、每个字符到达时刻、边缘扫出的方向、完全就位到开始退出的帧数。字号相同的两种字体，实际墨迹高度可以不同。

`TypedLine.tsx` 把部分字形的遮罩退场与整行下移拆开，`WordsScene.tsx` 决定这些动作属于哪一拍。亮底和暗底要选不同阈值，复杂底图要圈出文字区域；背景运动也会改变整个画面的边界。 [measure-reference.md](https://github.com/sub-level/marketing-videos/blob/696073f596079c137cb8dffa00c4bb56dc508308/.claude/skills/motion-from-reference/references/measure-reference.md) · [TypedLine.tsx](https://github.com/sub-level/marketing-videos/blob/696073f596079c137cb8dffa00c4bb56dc508308/src/lib/TypedLine.tsx) · [WordsScene.tsx](https://github.com/sub-level/marketing-videos/blob/696073f596079c137cb8dffa00c4bb56dc508308/src/grammar/scenes/WordsScene.tsx)

**Studio 取舍。** 到手机预览上读实际中文文案。若末字来不及读完，先延长就位后的停留；若退场显拖沓，保留阅读时长只改退出曲线。对照英文字高的经验不能直接充当汉字阈值，实际字面、断行和行距都要复看。

### 10. iart-ai/motion-design-skills｜全片统一运动，但允许一处破例

艺术指导给出缓动、基本时间单位、转场族、错峰和强度；构图指南用主体、次要动作、环境层分配动势与景深。观众正读关键数字时，让背景层的位移更小，能直接改变注意力分配。

节拍剪辑指南区分音乐乐句与单拍，强调动作切两侧的运动方向和速度。副歌进来时可以让唯一一次大幅运动落在段首，其他拍点留给镜内动作或声音，不必逐拍换镜。 [motion-art-direction](https://github.com/iart-ai/motion-design-skills/blob/b85e50c4cef5ff17aa2187a10d49d2dae9226c74/skills/motion-art-direction/SKILL.md) · [shot-composition](https://github.com/iart-ai/motion-design-skills/blob/b85e50c4cef5ff17aa2187a10d49d2dae9226c74/skills/shot-composition/SKILL.md) · [beat-sync-editing](https://github.com/iart-ai/motion-design-skills/blob/b85e50c4cef5ff17aa2187a10d49d2dae9226c74/skills/beat-sync-editing/SKILL.md)

**Studio 取舍。** 系列片可共用一套进入与停稳的习惯，在关键状态改变时打破一次。安全区依实际平台叠层复查；原文给出的网格、时长和弹性参数是这个包的起点。验证时看连续运动与阅读时间，两张单帧截图无法判断缓动。

### 11. iart-ai/motion-skills｜从合集追到图表的真实实现

总仓把用途分到外部包，动态设计基础包与上一项重叠。沿数据动画包查看 `data-pipeline.md`，同一主题对象贯穿批量渲染，数字滚动用等宽数字并控制行高，折线时间轴上的关键事件另作标注。

值得细看一处实现差距：说明要求同一类别长期同色，示例 `colorFor(name, i)` 实际按下标取色。若排序改变，直接复制会让观众把颜色变化误认成类别变化。 [README.md](https://github.com/iart-ai/motion-skills/blob/e8ba1f4eb2bcca3d1639d7545b9cd2bcfe4a3c6f/README.md) · [iart-ai/data-animation-skills 上游方法](https://github.com/iart-ai/data-animation-skills/blob/6570c0c4fbc9daa8d7ac1f1163a890352344206b/skills/chart-animation/references/data-pipeline.md)

**Studio 取舍。** 数据片应以实体身份固定配色，标注只在解释变化原因的时刻出现。验收取排名互换前后两帧追同一对象，检查名称、色彩与数值是否仍能对应。进入剧情、口播或商品质感镜头时，没有理由加载整个集合。

### 12. Liamrjohnston｜从已批准和被退回的镜头学系列调性

生产对话记录了一个直接可查的退回理由：开场遮住吉祥物，作者修正相机起点和头像裁切。另一个例子把真实录屏的入点、状态切换和点击节奏分成可调参数。它说明“延续品牌”还涉及镜头运动中真实物件何时完整可辨。

`cinematic-camera` 在同一空间里从局部动作拉开交代环境；`article-highlights` 用分层的纸面、标记和文字引导阅读。两类片共用注意力原则，各有不同材质。仓内暖白默认与霓虹禁令体现该作者的片单。 [prompt-threads.md](https://github.com/Liamrjohnston/remotion-motion-graphics-skill/blob/b860c7921f2220b9e2a84e815ba0ae7b10858f08/docs/prompt-threads.md) · [article-highlights](https://github.com/Liamrjohnston/remotion-motion-graphics-skill/blob/b860c7921f2220b9e2a84e815ba0ae7b10858f08/skills/article-highlights/SKILL.md) · [cinematic-camera](https://github.com/Liamrjohnston/remotion-motion-graphics-skill/blob/b860c7921f2220b9e2a84e815ba0ae7b10858f08/skills/cinematic-camera/SKILL.md)

**Studio 取舍。** 续作先读已定稿的相邻段。对代码相机检查入场首帧、行进中遮挡最重处、停稳帧。修开场裁切就改起始机位或遮罩，保留已经成立的镜头运动；社交软件与夜间剧情都可另选调性。

### 13. ella-wang-opus｜沿样片找到某种调性究竟是怎样做出来的

这里的预览适合把片型并排：同为解说，可以是纸片拼贴、口播配图或录屏教程。目录把 Vox Director 列在解说类。追到它的 `beat-layer.md` 才看清该风格如何同时控制叙事段落、画面标题、景别和运动。

Vox 的纸片解说让镜头运动和画内剪纸运动独立；机位稳定时，飞行的纸片可以把目光从一组事实引向下一组。它给竖屏短片的开场时间、镜头变化频率和审批设计都很具体，适用的是这一类作品。 [README.md](https://github.com/ella-wang-opus/awesome-video-skills/blob/866838defd0e1c7586b0ca0dff60e4d8385ed1d0/README.md) · [Alisa0808/vox-director 上游方法](https://github.com/Alisa0808/vox-director/blob/6a85a7c341610442a6a5b1885e6e0217ab82a11f/references/beat-layer.md)

**Studio 取舍。** 选参考时记下“让同一物体穿过画面，带观众进入新信息”之类的关系，再用本片真实对象重建。解释路线变化可以让路标接力；讲述人物告别时可以留住静止。预览和作者的留存率说法不能充当 Studio 的观众实测。

### 14. charetterat｜识别合集验证了什么，再追原作者的参考分析

`verify_sources.py` 访问登记页面，去掉 HTML 后搜索预期文字，将内容已变、网络失败等结果分开。这能校验引用，无法判断动画节奏。它指向的 onetake 仓提供了一篇真正针对成片的拆解。

onetake 对一支 26 秒参考标出 7 个剪点、两次集中运动，以及爆发之前较长的慢推，并对画面中真实在动的 UI 元素逐项辨认。这是作者对特定样片的测量，说明连续运镜也能靠一段安静建立后续冲击。 [verify_sources.py](https://github.com/charetterat/awesome-agent-motion-skills/blob/643c07d28b0e372caa1b5602901739747fcd233e/scripts/verify_sources.py) · [skills.json](https://github.com/charetterat/awesome-agent-motion-skills/blob/643c07d28b0e372caa1b5602901739747fcd233e/data/skills.json) · [feitangyuan/onetake 上游方法](https://github.com/feitangyuan/onetake/blob/4e024be4c6c696b260f39a35aee6bd56d303b679/references/reference-deconstruction.md)

**Studio 取舍。** 遇到“要更有张力”，先在原曲或现剪时间线上找最忙和最静的段落，观察二者是否相邻、静段里是否仍有值得看的事。若只增加转场，峰值会失去反差。只有需求确实是交互网页时才沿目录选网页转场工具。

### 15. VisualxIntelligence｜把设计方法追到可复现的运动和审片工具

其 `product-launch-motion` 用形状接续维持空间，用先退旧内容、再入新内容的方式完成换字。集合自带的 `motion-kit.mjs` 用阻尼响应直接计算指定时刻的值；文字和相机可无回弹，控件边缘可有轻微、不同步的响应。

本轮在同一固定提交运行配套 Node 测试，10 项通过。另读审片 rubric：总览帧表用于查构图，最快动作要看连续帧，字体与边缘要看全分辨率。模板内给出的十秒片长、响度和审美分数都来自特定任务。 [NOTES.md](https://github.com/VisualxIntelligence/motion-tools-and-skills/blob/e26528da4d284965c3033740e5d544ac8e61ea1b/skills/product-launch-motion/NOTES.md) · [motion-kit.mjs](https://github.com/VisualxIntelligence/motion-tools-and-skills/blob/e26528da4d284965c3033740e5d544ac8e61ea1b/skills/product-launch-motion/scripts/motion-kit.mjs) · [rubric.md](https://github.com/VisualxIntelligence/motion-tools-and-skills/blob/e26528da4d284965c3033740e5d544ac8e61ea1b/starters/mg-styles-15/rubric.md) · [motion-kit.test.mjs](https://github.com/VisualxIntelligence/motion-tools-and-skills/blob/e26528da4d284965c3033740e5d544ac8e61ea1b/skills/product-launch-motion/scripts/motion-kit.test.mjs)

**Studio 取舍。** 接入现有试片和定稿审片即可。焦点漂移时先分清相机尚未停稳，还是文字与主体同时进入，再改对应曲线。测试通过说明运动函数符合断言；能否读清和是否符合品牌仍需看实际成片。

### 16. clonn｜把成片案例、工具能力、剪辑判断分开使用

方法文档披露分类、安装命令和判断的来源，自动分类读 README 文本，留出样本也没有覆盖音乐视频。音乐导览把两部有源码的作品明确列为 showcase，并另列可用的渲染基础。一个作品只证明这种表现做得出来。

其 `cut-video` 示例给出可见的取舍：从转录与对齐生成删剪计划，有不同压缩倾向，且涉及平台和语言依赖。保留停顿、压缩口头赘词对人物形象的影响，需要回到原声判断。 [methodology.md](https://github.com/clonn/awesome-agent-video-skills/blob/5747288335fffc2f599cde0d41f0dd54d700f51d/docs/methodology.md) · [music-video.md](https://github.com/clonn/awesome-agent-video-skills/blob/5747288335fffc2f599cde0d41f0dd54d700f51d/tour/music-video.md) · [cut-video.md](https://github.com/clonn/awesome-agent-video-skills/blob/5747288335fffc2f599cde0d41f0dd54d700f51d/examples/cut-video.md)

**Studio 取舍。** 拿目录定位作品、实现路径和约束。做 MV 可研究某支片的画音关系；剪人物访谈则定位一句话和听者反应，试听剪前剪后是否改变意思。不要用仓库类别、星数、默认压缩率替代选片判断。

## 对现有制作流程的改动

| 制作节点 | 原有基础 | 本轮补充的方法 | 成片上的复核位置 |
|---|---|---|---|
| [分镜前的美术方向](../skills/film-production/references/art-direction.md) | 题材细节、观看意图、参考与试片 | 区分观察与假设，把参考里的事实转成适合新题材的拍摄选择 | 开场建立的规律和全片一次有意义的变化 |
| [镜头选型及代码预览](../skills/film-production/references/routes.md) | 有目标帧，核对焦点、光向与遮挡 | 对动效再看入场、停稳、退场，给摄影变化一个显露信息的理由 | 字卡最后一个字到位、相机停稳、关键动作中点 |
| [剪辑与声音](../skills/film-production/references/timeline-audio.md) | 共用时间源、按帧映射 | 分开改镜长、镜内运动与同屏密度，按反应或操作结果选剪点 | 疑点剪口连同前后句、接触声或下一镜开场 |
| [定稿审片](../skills/film-production/references/rendering.md) | 技术测量与人工复看 | 按具体疑点选择手机尺寸、全分辨率、连续帧或带声连播 | 以成片时间、看到的偏差和修正动作说明是否成立 |

整合复用现有 brief、镜头 purpose 与候选观察。目录检索、上游评分、特定模板、付费供应商和算法参数只在相关片型作为参考。生产验收仍由 Studio 自身契约负责。可用同一素材、音轨和画幅分别导出基线与单项改版，让评看片段的人先说看到了什么、感受何时变化，再揭示版本；本次局部对照用于讨论剪辑选择，尚未做整片盲评或新旧 skill 的同题生成比较。
