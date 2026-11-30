# 商用评测素材来源

素材库位于 `evals/commercial-media/` 并由 Git 忽略。用例里的 `recipe.sha256` 锁定实际外部媒体，准备时核对原始字节。Agent 只收到用例附件与客户稿。

## 多模态生成参考图

六份概念图通过内置 ImageGen 生成。每份请求一张无文字、无边框、三栏等宽且各自构图完整的三联图，输出 2172×724。素材原图在 `commercial-media/reference-sheets/`。每栏按原像素裁成 724×724 的独立参考，交给 Agent 作原料。以下是生成提示的内容和用途。

| 文件 | 生成提示 |
| --- | --- |
| pro-01.png | 同一款虚构无标识 CALDER E71 旅行意式咖啡机，石墨灰拉丝铝壳，右侧三条通风槽，中置黑色圆冲煮头，图左蒸汽棒，冲煮头上方单一橙色圆灯，木柄朝前右。正面、右前三分之四、冲煮头及木柄微距，背景为暖灰摄影棚。 |
| pro-02.png | 同一只无标户外鞋，白垩色尼龙鞋面、炭黑深齿外底、单个短酸绿鞋跟织带、烧橙色不对称侧片。鞋侧全景、后侧三分之四、湿鞋面和外底微距。 |
| pro-04.png | 三张冷链设施素材，冷色仓库走廊、输送线上的深蓝周转箱、不锈钢探针冷凝水特写。无标牌、无人员、无温度数字。 |
| pro-05.png | 纺织馆概念照片，棕木底座上的暗色工业织机、亚麻线穿过织机金属细齿微距、老砖厂高窗和悬挂亚麻的空展厅。 |
| pro-06.png | 同一雨后旧影院窗口，氧化红窗框和暖灯。蓝调外景、黄铜投票托盘与空座、湿路面上无字双孔锈红旧票，真实电影质感。 |
| pro-07.png | 虚构北大西洋港湾勘景，雾中石坡道和船屋、系在蓝柱上的湿绳、蓝调傍晚亮着暖灯的工坊。低饱和纪实照片，无名称和可辨人物。 |

pro-10 的原始剪辑片段来自工作区 [Espresso 项目记录](../acceptance/complex-espresso.md) 指向的 `outputs/complex-espresso/delivery/source.zip`。项目用 Seedance 生成原片，此处只抽取原片文件和其配乐。映射定义在 [媒体准备脚本](build_commercial_media.py)。pro-07 的环境铺底是可重建的合成声床，pro-09 的几何是按公开给定尺寸构造的虚拟工程样件。其他业务 brief、流程、模拟数据和原型是为评测编写的客户资料。

## 公开档案影像

pro-11 的媒体来自 NASA 官网。两段视频取连续原始画面的开场选段：城市灯光 20 秒，极光约 12.48 秒。选段转码为 H.264 / MP4，无调色、插帧或内容增补。亚洲夜光图保留官网原始 JPG。

| 本地名称 | 发布页及原文件 |
| --- | --- |
| `city-lights-excerpt.mp4` | [NASA SVS 30180](https://svs.gsfc.nasa.gov/30180/) · [NASA 官方 WebM](https://svs.gsfc.nasa.gov/vis/a030000/a030100/a030180/iss028_nighttime_20110819_720p.webm) |
| `aurora-excerpt.mp4` | [NASA SVS 31281](https://svs.gsfc.nasa.gov/31281/) · [NASA 官方 WebM](https://svs.gsfc.nasa.gov/vis/a030000/a031200/a031281/ISS067_20220817_aurora_1080p25.webm) |
| `viirs-asia.jpg` | [NASA SVS 30082](https://svs.gsfc.nasa.gov/30082/) · [NASA 官方 JPG](https://svs.gsfc.nasa.gov/vis/a030000/a030000/a030082/city_lights_asia_night_hyperwall.jpg) |

两份 ISS 档案署名为 Earth Science and Remote Sensing Unit, NASA Johnson Space Center。VIIRS 图署名 NASA Earth Observatory / Robert Simmon，数据由 NOAA NGDC 的 Chris Elvidge 提供。假想的科学馆成片是事实性科普编辑，不使用 NASA 标识营销，不暗示背书。具体图片、影音及署名使用范围见来源指南。 [NASA Images and Media Guidelines](https://www.nasa.gov/nasa-brand-center/images-and-media/)

## 新增场景用图

下表为新增五份原图的内置 ImageGen 生成提示摘要。每份原图为三栏等宽的参考图。拆分时只裁掉边缘及接缝，保留各栏原始视觉内容。

| 文件 | 生成提示 |
| --- | --- |
| pro-12.png | 三栏分别展示同一款无印字的琥珀短玻璃果酱罐闭盖正面、打开的斜视、桃片和中性吐司俯拍。薄金盖有红细圈，鼠尾草灰绿桌面，真实果肉与柔侧光。 |
| pro-13.png | 同一旧厂房两厅，街边薄荷绿入口、A 厅东侧拱窗和西侧长凳、B 厅圆天窗与两座橡木低展台；北向推进、灰泥墙和微红地坪。 |
| pro-14.png | 同一虚构成年舞者，短卷发和酒红排练服，蓝幕和黑色地面，三个排练位置分别为跪姿伸手、站起伸展转身、叠暖侧灯的止势。 |
| pro-18.png | 原创丝网印刷感游戏概念，深蓝港口曲线防波堤、奶油色连帽信使与橙色包、海岬灯塔。无系统界面或文字。 |
| pro-19.png | 同一无标识三层釉面陶瓷吊灯，红编织吊线，不亮的完整产品、暖光点亮的暗入口、编织线与釉面细节。 |

## 新增项目的公开音画和数据

| 用例 | 本地素材 | 原始出处与处理 |
| --- | --- | --- |
| pro-14 | score-original.mp3 | Kevin MacLeod 的《Valse Gymnopedie》作节奏权威。保存源 MP3，发布样片需附署名、CC BY 4.0 和编辑说明。[作者曲目页](https://incompetech.com/music/royalty-free/index.html?Search=Search&isrc=USUAN2100012) |
| pro-15 | picture-lock.mp4、original-mix.wav | 从 W3C 样例库的《Sintel》预告取 00:04–00:39，分离画面和原混。导入件为原分辨率、24 fps 的 840 帧画面和等长 48 kHz 立体声。片段使用 CC BY 3.0，并注明改编范围。[样例原视频](https://media.w3.org/2010/05/sintel/trailer.mp4) · [Blender 官方许可](https://durian.blender.org/about/) |
| pro-16 | lift-off.mp3、eagle.mp3、small-step.mp3、lunar-surface.jpg | NASA 历史声音库的 Apollo 11 发射、着陆与第一步原声。照片为 NASA AS11-40-5903 低分辨率档案版本，现场同期素材，和第一步录音不同时刻。[NASA 声音库](https://www.nasa.gov/historical-sounds/) · [照片档案](https://eol.jsc.nasa.gov/SearchPhotos/photo.pl?frame=5903&mission=AS11&roll=40) |
| pro-17 | wdi-rural.json、wdi-urban.json | World Bank WDI API 原始响应，巴西、印度尼西亚、肯尼亚，2000–2022 年，每个响应 69 条，版本 2026-11-11。各自保留城乡人口指标和原始精度。[WDI 指标说明](https://databank.worldbank.org/metadataglossary/world-development-indicators/series/EG.ELC.ACCS.RU.ZS) · [World Bank API](https://datahelpdesk.worldbank.org/knowledgebase/articles/889392) |
