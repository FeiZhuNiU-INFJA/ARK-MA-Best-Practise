# 叠层合同

`a2v.overlay-job/1`是制作规格：

```json
{
  "contract_version": "a2v.overlay-job/1",
  "layer_id": "fui",
  "purpose": "全片保持技术界面边缘，中心动作保持可读",
  "canvas": {"width": 1920, "height": 1080, "fps": "60/1", "count": 360},
  "target_frames": {"start": 0, "end": 360},
  "effects": [
    {"kind": "fui", "frames": {"start": 0, "end": 360}, "anchor": {"mode": "screen", "xy": [960, 540]}, "color": "#56dfff", "radius": 435, "opacity": 0.6}
  ],
  "protected_regions": [{"rect_px": [120, 876, 1800, 1062], "frames": {"start": 0, "end": 360}}]
}
```

protected_regions[].frames始终为start/end对象，使用本层局部帧；rect_px才用四元素坐标数组。导演的全局保护窗交接时减所属层target_frames.start，例如全局`{"start":2100,"end":2400}`、层起点2100，得到局部`{"start":0,"end":300}`。区间记号[a,b)不是JSON数组，不能保存成[a,b]。

canvas.count必须等于target_frames长度，fps同目标视频；effects和保护窗用局部帧。`anchor.mode`支持screen固定xy；planned_path的keyframes为`{"frame":0,"xy":[x,y]}`且覆盖效果窗口；tracked_point给`track_path`、`track_sha256`和`source_use`（start_frame、rate），按source_fps/target_fps映射实片源帧，轨迹坐标按源尺寸缩放。一个轨迹仅覆盖一个连续源segment。每个结果登记使用区间；不允许窗外延长或轨迹源hash变化。

effects可配置radius、opacity、color、fade_frames；particles另有seed/count/life_frames/spread；trail有tail_frames；image需image_path，可有width_px、rotation_deg；fui准确文字需label/font_path/font_size。图像与字体写真实路径，入口记录hash。保护区是局部窗口内左上/右下[x0,y0,x1,y1]，x1/y1不包含。须0≤x0<x1≤width、0≤y0<y1≤height；从位置及宽高设计时先计算右下坐标。1920×1080中左上(240,900)、宽1440高170应写[240,900,1680,1070]。

## 精细版式原语（同一/1的可选扩展）

kind=typography使用本目录[完整字效合同](type-craft.md)，与同版canvas/target_frames/lines/保护区/清单兼容。新增实际字形的遮罩、字距、描边转实心、压印、单次高光及字内渐变/标记/托底；设计参数保在effect.typography，逐行只覆盖surface与颜色，不填任意未知效果名。真实测量包含入场展开边界与落稳窗，仍用正常render入口，不生成对白字幕。

同一render入口还支持`kinetic_text/marker/burst/arrow/progress/light_leak`。kinetic_text沿用lines与motion，新增非负整数stagger_frames（缺省2）及glyph_offset_px（缺省18），enter_frames是每字到达时间；最后一字入场与全句退场须落在效果帧窗内。marker/arrow给至少两个相对anchor的points_px，stroke_px正数，reveal_frames非负整数，arrow可给head_px；路径需非零长度。burst给seed、count≥2、inner_radius_px、radius、stroke_px，单次释放无循环。progress给正width_px和stroke_px，按完整局部窗口推进。light_leak给radius、travel_px、color、opacity，首尾为零，按正式画幅计算；`travel_px`必须是两个有限数字的像素数组`[dx,dy]`，例如`[-100,70]`表示全窗口内向左100px、向下70px，缺省`[0,0]`不移动，不能写成单个数。入口在源帧渲染前检查这一形状，错误须订正新规格版本，不静默转成另一种运动。各原语仍用同版canvas、target_frames、protected_regions及完整RGBA清单。

新增kind=`text/callout/panel/rule`，入口及旧字段不变。每个原语可给`render_scale=1/2`（缺省2）、`stroke_px/color/opacity`和`motion`。motion含非负整数enter_frames/exit_frames及入場偏移offset_px=[dx,dy]；入场按三次缓出到达，落稳后不漂移，退场独立淡出。它们与帧窗都采用本层局部时钟。

text/callout必有非空`lines[]`。每行必填`text`（非空单行原文）、`font_path`、`size_px`（正整数）、`max_width_px`；可填offset_px（相对anchor的墨迹顶边，缺省[0,0]）、align（left/center/right）、color。行不自动换行或缩字，入口核真实字体宽度并在result.design_metrics留测量。多行分别给偏移，保持原意与锁定字。

callout另必填leader_points_px，至少两个相对anchor的[x,y]，顺序从所指部件到标签；dot_radius_px缺省3。panel必填width_px/height_px，以anchor为中心，可给corner_px/fill_color；stroke_px=0不画边，不承诺底片模糊。rule必填至少两个points_px。所有图形仍是屏幕前景，不自带跟踪或遮挡。

下面是完整未执行的1920×1080/60fps短标签规格。实际工作字体使用本次真实路径；此处是当前部署的公开路径，不是占位字体。文字只解释原创设计的部件，不声明SKU性能。先按本次底片实际位置设计anchor与保护区，再保存新版本调用正常render入口。

```json
{
  "contract_version": "a2v.overlay-job/1",
  "layer_id": "cup_annotation",
  "purpose": "右侧留白区说明耳罩软垫，避让底部字幕",
  "canvas": {"width": 1920, "height": 1080, "fps": "60/1", "count": 120},
  "target_frames": {"start": 300, "end": 420},
  "effects": [{
    "kind": "callout",
    "frames": {"start": 0, "end": 120},
    "anchor": {"mode": "screen", "xy": [1260, 440]},
    "color": "#DFB08A", "opacity": 1, "stroke_px": 1.5,
    "leader_points_px": [[-90, 190], [60, 190], [60, 30], [310, 30]],
    "dot_radius_px": 4, "render_scale": 2,
    "motion": {"enter_frames": 12, "exit_frames": 8, "offset_px": [0, 12]},
    "lines": [
      {"text": "软垫开口", "font_path": "/workspace/anything2video/fonts/NotoSansCJKsc-Bold.otf", "size_px": 40, "max_width_px": 280, "offset_px": [60, -42], "color": "#F3F0E9"},
      {"text": "贴近耳侧的结构", "font_path": "/workspace/anything2video/fonts/NotoSansCJKsc-Regular.otf", "size_px": 28, "max_width_px": 300, "offset_px": [60, 48], "color": "#B4BAB7"}
    ]
  }],
  "protected_regions": [{"rect_px": [132, 910, 1788, 1060], "frames": {"start": 0, "end": 120}}]
}
```

制作使用当前环境公开的`$A2V_FONT_DIR/NotoSansCJKsc-Regular.otf`和Bold.otf或本次已复制源字体。上例准确路径对应当前绑定环境；环境或字体来源变化时使用调用者给出的新实际路径，不探查字体目录。

`a2v.motion-track/1`登记source_video（path、sha256、fps、width、height、count）、source_segment（start、end）、method、frames。逐项source_frame连续，xy为源像素，forward_backward_error为实际技术误差。当前入口只提供点平移，不承诺物体旋转、缩放、遮挡或身份识别。

`a2v.overlay-result/1`保spec_path/hash、layer_id、target_frames、result_path、frame_manifest、frame_manifest_sha256、inputs、protection、alpha_mode。入口正常写本次output_dir/result.json，再在stdout回执给该实际result_path与文件result_sha256；文件不包含自身hash，避免循环。合同标识不作为文件名。frame_manifest复用`a2v.source-frames/1`：count/fps/width/height/pixel_mode/alpha_mode/frames，frames每项local_frame从0连续并保path/bytes/sha256/alpha_min/alpha_max。

track入口正常写本次output_dir/track.json，在stdout回执返回真实track_path、track_sha256和count。制作与合成消费回执中的文件路径及hash，不根据合同名、layer_id或method拼结果名。新增回执字段保持现有/1输入输出兼容。

measure入口一次测量全片并输出同版`a2v.motion-track/1`，额外返回source_segment、measurement_path与measurement_sha256；测量文件为`a2v.motion-measurement/1`，保实际source_video、decoded_frames、seed_samples、seeded_points、qualified_windows、rejected、parameters、selection、候选窗口和语义边界。它只选技术运动点；不核实商品身份或分离相机运动。跟随层target_frames须由回执中的实际源segment及底片在成片中的起点映射，source_use.start_frame为该轨迹起点。不可将设计中的局部窗口直接假定为底片已发生动作。

合成输入`a2v.overlay-stack/1`：base_video与其sha256、canvas、layers。每层给layer_id、frame_manifest、manifest_sha256、source_local_frames、target_frames、z_order。所有帧与范围必须真实匹配；当前入口只做straight alpha、正常over、整画布同尺寸同fps，其他模式须独立实现与证据。层音轨弃用，原底片音轨copy；声音增改另走明确音源合同。

## 实际源画面处理（独立/1合同）

`render_surface.py --spec <实际规格> --output-dir <新版本目录>`消费`a2v.surface-job/1`。source_frames是实际输入视频局部帧，target_frames是最终全局窗，canvas.count等于两者长度；尺寸/fps与源CFR完全相同。effects与protected_regions使用本层局部帧。下例展示一个完整字段形状，source_video/source_sha256在正式调用时直接用本次回执，不沿用示意值。

```json
{
  "contract_version": "a2v.surface-job/1",
  "layer_id": "contact_wave",
  "purpose": "明确接触后的短波纹，保护人物与字幕区域",
  "source_video": "/本次真实底片路径",
  "source_sha256": "本次真实hash",
  "source_frames": {"start": 90, "end": 120},
  "target_frames": {"start": 90, "end": 120},
  "canvas": {"width": 1920, "height": 1080, "fps": "30/1", "count": 30},
  "effects": [
    {"kind": "shockwave", "frames": {"start": 0, "end": 30}, "center_px": [800, 620], "radius_px": 850, "band_px": 55, "strength_px": 14},
    {"kind": "chromatic", "frames": {"start": 5, "end": 24}, "strength_px": 3, "direction_deg": 0}
  ],
  "protected_regions": [{"rect_px": [120, 900, 1800, 1060], "frames": {"start": 0, "end": 30}}]
}
```

strength_px为0–64，效果窗至少3帧，首尾强度为零；波纹band_px为正。入口回执`a2v.surface-result/1`保源hash、spec hash、源与目标帧窗、逐帧RGB/opaque清单、changed_frames、保护区域实际像素相等、输出视频及完整日志。result_path/result_sha256、frame_manifest/frame_manifest_sha256、video_path/video_sha256均从回执消费。下游使用`a2v.overlay-stack/2`的video层及完整画幅rect，按原目标窗叠上底片；source_local_frames写{"start":0,"end":count}。结果不含声音，合成保原底片音轨，不另混同一原声。

保护需求来自导演全片目标时钟，正式编译已与每层target_frames相交。生产本层局部RGBA时将保护frames.start/end减target.start，范围须在本层[0,count)；不将全片帧号直接写局部窗。普通视频插入无透明mask，不由本入口伪造抠像。叠层选足够可见面积、对比与用途，不以微小环线证明叠化能力。
