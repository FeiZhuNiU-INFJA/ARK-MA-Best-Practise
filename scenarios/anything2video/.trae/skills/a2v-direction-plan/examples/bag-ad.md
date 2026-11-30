# 手腾出来了：15秒有声卖货设计

开场不是入场：外套已经滑落，双手已被占满。第一句让通勤者认出处境，后段将同一批东西装包、肩背、空手开门兑现。只表达背包传统用途，不编品牌性能。自足文学源为[本目录的完整剧本](bag-ad-script.md)，同版机器计划为[本目录的计划](bag-ad.json)，均未生产媒体。链接相对本文件所在examples目录；本导演示例的剧本文件名是bag-ad-script.md。

| 镜头/目标帧 | 观众所得 | 行动/摄影 | 制作与参考 | 声音/字/切点 |
|---|---|---|---|---|
| s01 [0,120)，0–2秒 | 手已占满，眼前东西快拿不住 | 左臂夹本/外套，右手手机；外套滑下，手机放回台面后接外套；近景可见两手与台面 | video_home｜video_generation / seedance_genvideo（Seedance真人视频）；真人接物需连续表演；身份/包/动作板/晨光色卡 | [0,120)“出门，手又不够用了？”；布料摩擦意图；120切至装包 |
| s02 [120,360)，2–6秒 | 背包装物是同一问题的办法 | 放稳物品、开包、装本/折外套/手机、拉链合；同侧手部近景 | video_home｜video_generation / seedance_genvideo；同一内部镜头保手和物品归属；包/动作板/色卡 | 拉链声意图；[240,480)“装好，背上。手就腾出来了。”跨后镜延续；360切肩背 |
| s03 [360,600)，6–10秒 | 手已经空出，可以开门 | 双臂穿肩带，右手取钥匙开门；包在背上；中近景 | video_home｜video_generation / seedance_genvideo；接肩背与开门，保真实接触；共享前镜参考 | 上句自然延续，不重新起声；钥匙/门把接触；600跨空间切 |
| s04 [600,900)，10–15秒 | 三件物品归包，收束腾手用途 | 全幅二维同款包轮廓，物件短促归包，包轻抬落稳，转侧角显肩带，再归位接CTA；暖白底深蓝主体 | video_out｜code_render / browser_canvas：300帧代码主画面，共享包/色卡；text｜code_render / browser_canvas：另有准确中文180帧透明层 | [720,900)“通勤带上它，出门利落点。”；字幕按真实声音对齐 |

所有镜头用morning look：暖白#F5F4EF 50%用于背景，棉灰#9AA0A4 25%用于服装，深蓝#24364B 20%用于包，木色#B89170 5%用于点缀。真人段右侧晨光和左侧柔填，中低反差、肤色自然；图形段直接消费同版hex。色卡未来路径references/morning-palette.png；先由ref_palette实际画PNG，人物图、包图、真人与代码段共享，仅借色彩/明暗，不把色块/标签放进画面。

| job | method / implementation与选择原因 | 输入/依赖→输出 |
|---|---|---|
| ref_palette | asset_derivation / palette_png：精确hex由Pillow绘图 | 色彩spec、真实字体→morning_palette |
| ref_a / ref_bag | image_generation / current_genimage：摄影感人物与通用品类图 | 色卡，依ref_palette→a_ref / bag_ref |
| ref_motion | code_render / browser_canvas：简笔箭头与物品编号 | 确定性面板spec、字体→motion_ref真实PNG |
| video_home | video_generation / seedance_genvideo：连续真人收纳肩背 | 身份/包/动作板/色卡，依各producer→home |
| video_out | code_render / browser_canvas：五秒全幅物件归包与产品收束 | 包轮廓/色卡/确定性帧规格→out |
| voice | tts / doubao_tts2_http：自然逐字旁白与真实时戳 | 原文、内置小何声线、Vault→vo |
| text | code_render / browser_canvas：180帧准确中文alpha | 文案与实际字体→cta_alpha |
| compose | composition / ffmpeg：真实声音与画面按时钟混合 | home/out/vo/cta_alpha，依各producer→final |

真人段与代码段仅依必要参考，不互相等待；肩背完成后切全幅同款包图形收束，未要求严格首尾帧。旁白与文字可并行；合成等真实视频/声/字。代码主片与透明CTA层分别登记，色卡或叠字不计代码主片。

控制清单覆盖真人身份、包外形、装包动作、玄关方向、摄影风格及准确文字。人物图用于真人段，包图供真人与代码段共用，简笔板供室内手部动作；室内空间由文字控制，末段由确定性坐标/帧控制，风格由色卡与光/肤色方向控制，字体由代码规格控制。

TTS选豆包2.0内置小何，同声线按一段表达，三句分锚点；第一句轻疑问，操作句明快，CTA自然收尾。声线是设计选择，声长、句界、内容与自然表达尚未核，不能填写已拟人通过。无音乐，实际原生声点与真实旁白仍必需。

真人请求时长和参考字段以实际接口确认；本计划目标60fps、900帧，真人使用600个目标帧并按真实源时钟映射，代码主片原生渲染300帧。转场/字幕/文字层修改后须重新合成final并核当前音轨、非静音、主声与总帧。

可见根在实际末处理、当前技术核验与发布门槛通过后交script.md、director-breakdown.md、final.mp4。需要可下载源包时显式导出已核source.zip及存在的源帧包。未完成或缺末处理证据只能交draft。delivery.md和字幕在内部任务根；计划、请求、结果、映射、检查及工程在source各自目录。当前计划阶段只实际交剧本与导演文件，不伪造未来媒体。
