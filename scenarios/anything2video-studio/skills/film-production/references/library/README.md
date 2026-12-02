# 导演案头的上游原版 Skill

接到委托时，从用户的素材、观看目的和最难成立的一拍选读。下表的文件名指向作者完整的制作指引。先打开正文，再按其中涉及本镜的章节取案例、参数或反例。把读到的判断实际落实在分镜、参考图、动作、声音或剪点上。已有分镜明确了要解决的问题时，直接从对应行进入。

这套资料随 Studio 的 Skill 发布。下列命令在已有 Python 环境运行，只读取文本。以「把一段产品演示做成发布片」为例：

```sh
python "$SKILL_DIR/scripts/craft_reference.py" read witcharon/claude-reel-skills/skills/reel-taste/SKILL.md
python "$SKILL_DIR/scripts/craft_reference.py" read witcharon/claude-reel-skills/skills/reel-taste/references/case-studies.md
python "$SKILL_DIR/scripts/craft_reference.py" find --offline motion-art-direction
```

制作时只从 84 个随包入口选读。用 `find --repo owner/repo` 找入口，用 `files owner/repo/` 列出本地附带的案例和章节，再用 `read` 读取。原文提到的其他 Skill 或章节，只有列在随包目录中才可继续选读。找不到适用方法时，回到 Studio 自身的制作流程。

**制作由本项目已有能力执行。** 上游提到的生成服务、模型路由、插件安装、发布操作、资产许可和客户授权都属于它自己的环境。取它的导演判断。生成镜头用本工程已有的 Seed 入口，精确版式和受控运动用已预检的浏览器、Remotion 或既有 DCC，剪辑和混音回当前时间线。原生动作声、演员身份、数据真值、预算、锁画范围和用户要求继续以 Studio 工程为准。原文附脚本时可读方法，再依当前工具表达；此资料库不会安装或启动这些脚本。

## 每个阶段读哪一本

下表中 `仓库 / skill` 是查询线索。使用 `find --repo 仓库 skill` 取得准确路径，再用 `read` 打开。需要多个方法时，让前一个方法产出的画面、录音或分镜成为下一个方法的实际输入。

| 当前最难的问题 | 先读的原版及接续阅读 | 带回本片的决定与看片位置 |
|---|---|---|
| 只有题目或产品，开场很像通用广告 | `witcharon/claude-reel-skills / reel-taste` 的案例；接 `g0dam/video-studio-skills / video-story-lab` | 从一个真实产品动作或题材矛盾发展两种拍法。挑会改变观看顺序的一种做主镜；拿掉商标，看看还能否从动作认出主题。 |
| 有参考片或已有系列，要延续辨识度 | `g0dam/video-studio-skills / video-taste-profiler`；有可测参考，再查 `affaan-m/ECC / taste-distillation` 与 `sub-level/marketing-videos / motion-from-reference` | 分开来源事实、戏剧作用、可迁移规则。量字真正停稳了多久、长镜在转折前还是后。试片延续规则，同时让新人物或新功能改变动作。 |
| 人物戏单帧漂亮，连起来却没有戏 | `zenstory-ai/drama-skills / short-drama-breakdown` → `g0dam/video-studio-skills / video-shotboard-director` → `Emily2040/seedance-2.0 / seedance-sequence` | 将一段话分成局势改变的节拍。把决定藏在动作、视线或反应中，在分镜上注明前镜留给下一镜的状态。先跑有冲突的对手戏短段，带声判断转折是否能被读懂。 |
| 摄影运动、灯光、服装各自像不同作品 | `fal-ai-community/skills / cinematography`、`g0dam/video-studio-skills / video-asset-bible`；生成时接 `Emily2040/seedance-2.0 / seedance-camera` | 写清光从哪里来、镜头站在哪里、移动会显露什么、什么道具连续。固定参考传入生成工具，换机位时保留光源和空间关系。第一帧看剪影，中段看遮挡，末帧看动作接续。 |
| 动态排版和界面像一叠模板 | `iart-ai/motion-design-skills / motion-art-direction` → `shot-composition`；接 `witcharon/claude-reel-skills / motion-studio` 的 look、sound、critique | 为真实 UI 或中文正文定焦点和运动层次，让一次状态变化带出下一层信息。代码层用同一时间源；在手机尺寸读最后一个字，再看退出时主体有没有被抢。 |
| 一张照片、一个零件或一组材质要有空间分量 | `arjun988/blender-skills / camera-cinematography`、`lighting`、`materials`；浏览器三维读 `iart-ai/webgl-animation-skills / threejs-animation` | 以目标观察角度区分轮廓、反光、粗糙度和接触阴影。只有单视图时沿可证实的面运动；要展示背面或结构，先补参考或用现有三维资产。微距要给出全景读不到的细节。 |
| 图表或科普解释了很多，却记不住结论 | `iart-ai/data-animation-skills / chart-animation` 与其 data-pipeline；讲解层读 `nateherkai/hyperframes-student-kit / video-storytelling` | 先用真实数值或事件决定观众何时应发现关系。前后段保留同一空间锚点和实体颜色，重音落在解释变化的瞬间。检查排名交换帧与读数，而后听旁白能否带观众走完。 |
| 有大量采访、直播或纪录原声 | `kmilo93sd/agent-video-editor / editing-videos` 的 podcast、vlog 配方 → `nateherkai/hyperframes-student-kit / cut-mistakes`；并读 `ArtCog/chatcut/skills/hook-editing.md` | 以原话和沉默搭粗剪，先辨认重复表达和有意义的迟疑。需要视觉证据时才插 B-roll。播放上句、反应、下句，确保没有把剪短造成的新含义归给受访者。 |
| 电商开箱或功能证明缺乏可信度 | `xianyu110/ecommerce-video-skills / unboxing-comparison-review` → `selling-point-storyboard`；生成风格补镜参考 `fal-ai-community/skills / commercial` | 保持两种状态同尺度、同机位及可核实条件。实物或实录承载证据，生成只承担可区分的表现镜头。在第一次看清差异时再给文案。 |
| 音乐片能卡点但没有张力 | `iart-ai/motion-design-skills / beat-sync-editing`、`ArtCog/chatcut/skills/sound.md`；表演镜头读 `Emily2040/seedance-2.0 / seedance-audio` | 从原曲找到乐句的蓄势、落点、余韵，再定镜头长短和镜内动作。把一次真正的大运动留给变化最大的乐句。用实际音轨和编码画面检查接触、口型与静默。 |
| 风格还没有具体到媒介 | `LearnPrompt/awesome-seedance` 里的食物 ASMR、旅行、时装、复古 DV 等原版；代码技法再查 `heygen-com/hyperframes / cut-the-curve` | 在题材允许的媒介特性上投入：食物片的破壳声，时装片的布料惯性，旅行片里进入空间的人。试一次只有此题能成立的材质或手势。旧录像的缺陷、通用转场与噪点均需在本片有理由。 |
| 粗剪“太平”“太满”，或要局部返修 | `rsmed31/video-director-skill / video-director` 的 taste、directions；接 `kmilo93sd/agent-video-editor / editing-videos` 与 `zenstory-ai/drama-skills / short-drama-review` | 分开切点、镜内运动和同屏密度，只动最影响观看的一层。带上前后镜对比版本，片尾在真实播放尺寸复读。锁画时只调整允许的声音或字幕层。 |

## 片型落在表外时

例如委托讲的是“祖父留下的一盘录音”。先听哪一次换气或停顿让讲述改变，再用 `find audio`、`find montage` 分别找声音组织和蒙太奇方法。按原文的适用条件检查输入：若方法依赖逐字稿而手头只有环境声，换另一个原本；若要求第三方服务，只带回能用当前时间线实现的剪辑决定。选定后，制作笔记在已有分镜或时间线上记下原文件路径、最想保留的声音和进入下一镜的时间。拿实际录音剪一段，与保留整段沉默的版本连听，按人物情绪选版。任何新题材都可以这样在随包索引中选读。

## 三个容易用反的取舍

**保留一个机位，还是不断给新刺激？** 证词里听者迟疑时，可以让画面等人。软件教学应该让操作后果留在同一位置。短发布片里反复出现的动作已经建立期待时，可以在最后一次打破它。剪点由新信息的到来决定。

**真实资产，还是重建成主视觉？** 商品结构、采访与数据优先保留事实证据。可以给真实表面选一个新角度或光向；证据之外的隐喻空间才适合大胆造型。做出来的代表镜头若只有“很精致”，还看不出它在表达哪个事实或情绪，回到选材或拍法再试。

**观众先听见，还是先看见？** 用原声引下一镜能制造期待；同步出现适合证明操作；画面先给反应、声音稍后进入能让人先读情绪。选定之后找第一处需要观众重新理解前面画面的瞬间，把最贵的镜头、最清晰的证据或最干净的一次静默留在那里。

## 按镜头需要继续选读

- **人物的决定藏在镜头里。** 从 `cajias/agentic-video-skills` 的 `cinematic-director` 打开导演手册，先定人物知道什么、观众何时才知道，再把走位和视线交给分镜。已有真实素材时，同一个问题也能用来选入点。
- **产品宣传片里缺一个能认出产品的动作。** 打开 `JohnChow90/video-shotcraft/references/aesthetic-rules.md` 看返工判例，再从同仓 `references/shots/` 选一张卡看动作如何开始、发生、停住。需要处理系列镜头裁切时，接读 `Liamrjohnston/remotion-motion-graphics-skill/docs/prompt-threads.md` 的真实退回记录。用本片资产重拍最容易遮住主体的那一段。
- **发布片一动，字和产品就开始抢焦点。** 读 `iart-ai/motion-design-skills / shot-composition`，决定哪一层先退、哪一层后入，再审最快的连续帧。
- **图表动画要让观众看懂因果。** 读 `iart-ai/data-animation-skills / chart-animation` 的 data-pipeline 章节。按实体固定颜色，在两条线交换位置时逐帧确认观众还能追踪同一个对象。
- **纸媒解说如何推进阅读。** 读 `Liamrjohnston/remotion-motion-graphics-skill / article-highlights`，为每次标记选择具体的文字或数字，保留上一条事实到下一条出现的空间关系。
