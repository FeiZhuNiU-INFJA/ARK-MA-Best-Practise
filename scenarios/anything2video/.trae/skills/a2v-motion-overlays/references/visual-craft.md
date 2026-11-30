# 清楚且精细的FUI与图卡

层先解决一个观看问题：指出耳罩软垫、显示开盖已完成、解释手被腾出来，或让观众看到另一段真实使用画面。没有这个问题时可不加层。FUI不等于蓝色转圈，装饰粒子不等于动作反馈。

## 设计一个焦点

先给主动作留白，文字使用一个清楚主次。标题与标签沿共同边界排，相关内容靠距离分组；不把每一句都放进圆角卡片。需要底色时只托住文字可读区域，别把整个人物和商品盖成玻璃面板。强调色从本次产品世界取，不自动蓝紫霓虹。

1920×1080可从主字72–108px、标签28–40px、外边距96–144px起步，随后按本次字数、画幅和实际字体测量调整。字体大小、字重、意群和间距共同建立层级，不能靠每字换色、弹跳和满屏发光。

标注用一条有落点的细引线，源端指向本次要解释的部件，文字在主体旁的干净空白。静止引线是屏幕设计，不冒称商品跟踪；实测跟随才绑定真实轨迹。使用视频层时给足够可辨面积，正文让位，不能把一小块缩略图叫做清楚叠化。

## 实际绘制能力

原`fui/ring/particles/trail/image/light_sweep`合同保留。新增`text/callout/panel/rule`直接使用同一个`render_overlays.py render`入口，详见本目录[字段与完整例](contracts.md)；不从kind猜新的脚本。

新文字使用`lines[]`逐行原文、真实font_path、size_px、max_width_px、offset_px和align。坐标是相对anchor的实际墨迹顶边；入口测字体包围盒，超宽报真实错误，不暗缩字号或改文案。两倍绘制后高质量下采样使线、角和中文边缘更平顺，`render_scale=1/2`只改变采样，帧尺寸保持合同值。

`panel`是明确宽高、圆角、填充色和细边的局部文字托底，不承诺背景模糊。`callout`有源端点、折线和独立文字。`rule`是静态说明线。需要三维图形或复杂组件时本次独立写适用renderer，仍交真正RGBA；这些基础原语不是所有风格的模板。

## 运动传递信息

入场短促到达，出场为下一信息让位。`motion.enter_frames/exit_frames/offset_px`分别控制到达和退场；标题落稳后不浮动。运动从本效果局部age求值，任意frame能独立重画。

一个标签跟一个已发生的动作出现，读清后消失。粒子从明确接触点短释放，不在全片无限轮回；扫描只在真的表示扫描或流程时用。人物使用视频→模型细节的交接可保一个方向或形状，然后短叠化；双画面的同时存在应有用途，不能用长淡入掩盖无信息静陈。

## 看真实合成

单层透明像素、字体hash、帧数和包围盒是技术证据。要证明层可读，必须观察实际底片上的文字对比、主轮廓避让、入场落点与有效面积。保护区清alpha可能切掉文字，须在设计时避开，不能仅以清alpha成功称布局通过。

参考：[Impeccable type/layout/color](https://github.com/pbakaus/impeccable/tree/b49177d32788f2dc585c42831d845dacf1ebed2c/skill/reference)、[Hyperframes overlays/motion](https://github.com/heygen-com/hyperframes/tree/34c7e64bb1997103474dbd0ab155767ff84f8543/skills/hyperframes/references)、[fal reels design/animation](https://github.com/fal-ai-community/skills/tree/ca79376d624d244e601f9182fa80b5bf66efec9c/skills/reels-creator/references)。中文方法及绘制代码为本项目独立实现，不调用外部技能或安装器。
