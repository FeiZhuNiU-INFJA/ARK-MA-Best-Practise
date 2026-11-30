# 把审美变成可派工的设计

广告先选一个与产品、人物处境有关的视觉世界，再设计主画面、文字和运动。世界可以是夜间桌面的纸张与台灯、通勤的灰绿金属与织物、约会前的暖白墙与琥珀玻璃；“科技蓝紫渐变＋漂浮粒子＋居中瓶子”不是所有品类的默认答案。已有用户风格优先。

## 先决定一件最值得看的事

每个视觉段有一个主焦点、一个辅助信息、一个产品特有的变化。主焦点可以是拉环接触、耳罩转到佩戴角、拉链合拢或人物收到回答。决定景别、留白和切点后，再决定光扫、文字或FUI是否有用。装饰继续运动不代表观众得到新信息。

开头用最大可辨的动作与立即反馈建立内容。中段每次切换都让观众看到新关系：从整体到部件、从操作到结果、从人物困境到产品选择。结尾兑现人物的选择，识别产品和行动句可在这段有效动作上完成，不额外加一段缓慢转台。

## 用现有字段交接，不另造平行总表

`visual_design.looks[]`仍只使用当前schema已有的`palette/lighting/contrast/skin_treatment`等字段。颜色的role写清背景、主体、表面反射、主文字、辅助文字或强调；weight表达场景相对用量，不要求每幅摄影图像素精确占比。具体版式、材质和动作进本job的`spec.art_direction`，不加到封闭的look或job外层。

下面是一个玻璃器皿代码job的可选spec片段，属于设计意图、未渲染：

```json
{
  "art_direction": {
    "world": "暖白石面、琥珀液体、细哑光金属；安静而清楚的近距离观察",
    "hero": "瓶肩到喷头的装配关系",
    "composition": {
      "hero_rect_px": [740, 150, 1410, 875],
      "text_rect_px": [132, 245, 690, 640],
      "quiet_regions_px": [[110, 890, 1810, 1060]]
    },
    "materials": [
      {"object_id": "shell", "visible_result": "厚底与薄壁分开，肩线反射不断成白块"},
      {"object_id": "liquid", "visible_result": "琥珀颜色与液面可辨，不和瓶壁合成同色实体"},
      {"object_id": "nozzle", "visible_result": "喷口与连接环明确，窄反射读金属曲面"}
    ],
    "type": {
      "family": "Noto Sans CJK SC",
      "headline_px": 88,
      "label_px": 30,
      "alignment": "左对齐，标题与引线标签共享边界",
      "copy_source": "已锁定display_text；不新增功效数字"
    },
    "light": "左侧大面积软反射解释瓶壁，右后窄亮带分离轮廓，正面标签保中间调",
    "handover": "真人手放稳后同屏方向切到模型落稳，再从整体快速切喷头特写",
    "avoid": ["全身白亮玻璃", "无意义扫描环", "字幕遮住瓶底", "材料都设为金属"]
  }
}
```

这是1920×1080的一次布局设计，不是通用模板；quiet_regions是生产留白意图，实际保护仍写正式`protected_regions[].rect_px/frames`，不能靠意图字段清alpha。演员脸、商品接触、字幕窗口要依镜头实际位置规划，不让固定文字盖住主动作。

## 主片与层用同一视觉语法

代码主片落实形体、材料、反射、接地和相机；真人主片落实生活空间、实际光源、衣料与肤色。共用的是光向、背景关系、强调色和观看顺序，不要求真人变成渲染人物。

FUI是可读的状态或部件说明。生活广告可只用一条短标签、一根引线或真实使用视频；没有信息用途时选none。主标题和语音字幕分工，不能同一句全程占两处。没有真实参数就不用仪表数字、百分比和虚构声波测量。

画中画先给足够可辨面积与干净背景，正文让位；要转全屏，明确从哪一个动作或形状交接。长时间两个无关画面半透明叠在一起会失去主体。短叠化的时长由双方有效动作与读图决定，不按所有广告固定同一个比例。

## 依据与边界

方法参考：[Impeccable](https://github.com/pbakaus/impeccable/tree/b49177d32788f2dc585c42831d845dacf1ebed2c/skill/reference)的视觉世界、层级、颜色与排版；[Hyperframes](https://github.com/heygen-com/hyperframes/tree/34c7e64bb1997103474dbd0ab155767ff84f8543/skills/hyperframes/references)的主体运动和画面交接；[fal skills](https://github.com/fal-ai-community/skills/tree/ca79376d624d244e601f9182fa80b5bf66efec9c/skills/reels-creator/references)的具体画面动作。正文为本项目独立中文改编，不安装、不调用这些技能；未生成示例不作效果证据。
