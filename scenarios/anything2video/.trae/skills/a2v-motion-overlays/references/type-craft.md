# 真实字形与多样强调字

`render_overlays.py render`的同版`a2v.overlay-job/1`新增kind=typography。准确原文、字体和坐标仍在lines；typography描述字效。不是人物字幕，不改任何台词。画面主题字负责命名，声音进入原因/例子；字幕另保全句。

本节是内置typography入口的技术参数说明，不是创作菜单。字体与字形、字重、字距、布局、字面和运动可由内容自由设计，多个字族可有目的地搭配。入口未覆盖的工艺可用本次实际可用renderer制作完整工程并交相同RGBA/帧合同，不向内置入口塞未知参数。

内置entrance允许fade、mask_reveal、tracking_settle、outline_fill、stamp、sheen。它们分别是淡入、逐行遮罩揭示、展开字距收拢、空心转实心、短压印和一次字内高光。enter_frames/exit_frames为非负整数，min_hold_frames为正整数，三者之和不得超过effects.frames长度；默认12/8/12，正式规格须按本次fps与阅读量显式填写。文字在入场后稳定，sheen单次扫过并在落稳阅读前结束。

surface允许solid、outline、gradient、highlight、badge。可选stroke_px=0–12、stroke_color、pad_px=0–80、tracking_px=0–80、background_color、background_stroke_color、gradient_colors（两个颜色）。surface与颜色可逐行覆盖，其他尺寸与运动在effect.typography统一给。墨迹/描边/衬底和初始展开字距均须容于max_width_px；阅读原文不自动换行、压缩或替字。

highlight托住完整墨迹高度与padding，深色字不能露出衬底而落到深色底片上；需要仅下划线时另用marker/rule设计并给文字自身足够对比。badge默认带1.5px独立边界，background_stroke_color可适配实际底片，不能只看字清晰就宣称标签形态也清楚。tracking_settle落稳后绘整行真实字形，避免逐字衬底相互盖字；入场可分字，最后必须按完整原文落稳。

字体使用本次真实path：当前公开Regular/Bold只是可用资源示例，不是指定字族。其他字体或定制字形使用本次真实可用且有来源的资产，不把CSS名字当字体文件。入口缓存真实栅格字形，以正式两倍像素密度绘制后下采样；渐变和高光被真实glyph mask裁切，背景托底是RGBA设计，不冒称实片玻璃模糊或三维折射。

完整正式规格示例（方法例，未执行）：

```json
{
  "contract_version":"a2v.overlay-job/1",
  "layer_id":"cause_label",
  "purpose":"因果箭头出现后，短概念从留白区揭示，声音继续解释",
  "canvas":{"width":1920,"height":1080,"fps":"30/1","count":120},
  "target_frames":{"start":300,"end":420},
  "effects":[{
    "kind":"typography",
    "frames":{"start":0,"end":120},
    "anchor":{"mode":"screen","xy":[120,160]},
    "opacity":1,
    "render_scale":2,
    "typography":{"entrance":"mask_reveal","surface":"highlight","enter_frames":12,"exit_frames":8,"min_hold_frames":60,"stroke_px":0,"pad_px":10,"background_color":"#E9B542"},
    "lines":[{"text":"空气流动","font_path":"/workspace/anything2video/fonts/NotoSansCJKsc-Bold.otf","size_px":76,"max_width_px":600,"color":"#1E2D36","offset_px":[0,0],"align":"left"}]
  }],
  "protected_regions":[{"rect_px":[120,900,1800,1060],"frames":{"start":0,"end":120}}]
}
```

知识图解宜遮罩/标记，材料产品宜克制渐变/高光，结果可短压印；outline_fill只给短概念，描边长句难读。tracking_settle要留展开字距的边界；不要同时把一行塞满宽度再要求每字外扩。落稳期的字不再持续漂移。完成结果design_metrics实际记录每行字体hash输入、墨迹宽度、展开边界、表面和入场，不把技术数据称为美学通过。
