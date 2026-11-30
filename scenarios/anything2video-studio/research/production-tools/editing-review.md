# 素材复用、剪辑、字幕与成片检查

## 从长素材中选一段能剪的动作

先用 ffprobe 读每路流的编码、时基、帧率、画幅与起点。素材有可变帧率时按解码时间戳定位，定稿采用工程帧率。看动作准备、接触、结束三个时刻，记录可用源区间和两侧可留的余量。PySceneDetect 的 AdaptiveDetector 将当前帧的变化分数与邻近帧的平均变化比较，适合给长素材标出候选切点。快速摇镜、闪光、片内转场仍要看相邻帧。已知时间点的短素材可以直接看片。[ffprobe](https://ffmpeg.org/ffprobe.html) · [PySceneDetect 检测实现](https://github.com/Breakthrough/PySceneDetect/blob/a696070d1a30d81b35ba9aff89de50eb80696f04/scenedetect/detectors/adaptive_detector.py)

OpenTimelineIO 分别表达素材可用范围、选用范围、片段在父轨道的位置。沿用这个区分，每次修剪保存素材哈希、源入点、播放倍率、成片起始帧和帧数。例：24 fps 项目里，源素材从 2.00 秒起取 1.50 秒，按 1.5 倍速播出，占 24 帧。若从成片第 96 帧开始，这段占 [96, 120)，源片 2.75 秒的接触落在成片第 108 帧。动作声跟源时钟变速，新加的拟音对齐第 108 帧。工程已有 edit.json 可表达这些量，OTIO 在这里用作剪辑语义参考。[OTIO 时间范围](https://github.com/AcademySoftwareFoundation/OpenTimelineIO/blob/f38b2cb6c9d22b91a82c129d5551d41910a3a1db/docs/tutorials/time-ranges.md) · [本地时间线格式](../../skills/film-production/references/timeline-audio.md)

## 字幕和图形在最终画幅排版

- 精确价格、单位和品牌字样用原文和实际字体生成。固定字体文件及地区字形，在预期观看尺寸检查中英混排、换行、描边和缺字。Pillow 的文字前进量适合算行宽，字形外接框适合查越界，二者可能不同。当前合成器用 Pillow 生成透明字板，按时间窗叠加，适合静态字幕和短文案。[Pillow 字体度量](https://pillow.readthedocs.io/en/stable/reference/ImageFont.html) · [Noto CJK](https://github.com/notofonts/noto-cjk) · [compose.py](../../skills/film-production/scripts/compose.py)
- 横版改竖版时先看人物脸、产品标签和动作接触点。当前合成器按目标画幅放大并居中裁切；主体偏侧时应先做有意图的重构图或用合适画幅重渲。对白字幕从实际音轨的采用区间映射，广告字卡跟画面信息出现的时刻排。用带字定稿检查字幕是否遮住关键动作。[本地合成实现](../../skills/film-production/scripts/compose.py) · [FFmpeg 裁切与叠加](https://ffmpeg.org/ffmpeg-filters.html#crop)
- 对重复出现的 UI，可截同尺寸的预期帧和输出帧，用 OpenCV 的绝对差寻找位移，NumPy 的分位数统计变化范围。局部检查标签或按钮所在区域，另存差异图与原帧供判断。若问题仅存在于转码后的同一镜头，可在对齐帧、分辨率和时间戳后比较 SSIM 或 VMAF。换机位、重新生成的画面用参考图和内容审查判断主体特征。[OpenCV 示例源码](https://github.com/opencv/opencv/blob/60aeb36381836df2d541ed725f7caf93a055d3e0/samples/cpp/tutorial_code/videoio/video-input-psnr-ssim/video-input-psnr-ssim.cpp) · [NumPy percentile](https://numpy.org/doc/stable/reference/generated/numpy.percentile.html) · [Netflix VMAF 的 FFmpeg 示例](https://github.com/Netflix/vmaf/blob/cf677baaa039723876fff8c2677164f25102e684/resource/doc/ffmpeg.md)

## 在仓库样片上复核

2026-11-24 对 [cut_v12-8539cd42.mp4](../../cut_v12-8539cd42.mp4) 读取流信息、完整解码音画并运行下列滤镜。样片 SHA-256 为 `8539cd42c1a4bd86aebe112c50f83090bff5d7575593982199aa4bc7f1a74f43`。容器时长 47.000 秒，视频为 1280×720、24 fps、1128 帧、H.264/yuv420p，音频为 48 kHz 单声道 AAC。完整解码退出码为 0。

从场景根目录执行。第二条使用场景的 Python 环境选择 FFmpeg，本次实际版本为 n9.0.2-17；宿主 PATH 里的 2.4.3 缺少 freezedetect。[二进制选择逻辑](../../scripts/media_tools.py) · [FFmpeg 检测滤镜](https://ffmpeg.org/ffmpeg-filters.html#freezedetect)

```bash
ffprobe -v error -show_entries \
  stream=index,codec_name,pix_fmt,width,height,avg_frame_rate,nb_frames,sample_rate,channels:format=duration \
  -of json cut_v12-8539cd42.mp4

ffmpeg_bin=$(PYTHONPATH=scripts .venv/bin/python -c 'from media_tools import ffmpeg_binary; print(ffmpeg_binary())')
"$ffmpeg_bin" -hide_banner -nostats -i cut_v12-8539cd42.mp4 \
  -map 0:v:0 -map 0:a:0 \
  -vf 'blackdetect=d=0.20:pix_th=0.10,freezedetect=n=-50dB:d=0.75' \
  -af 'silencedetect=n=-50dB:d=0.50' -f null -
```

按这组示例阈值，滤镜报出 45.667–46.458 秒画面近似静止，45.772–47.000 秒静音，没有黑场事件。两段时间重叠，值得带声音回看片尾，核对讲稿是否已说完、画面是否预留落版阅读时间。检测结果本身不足以判定片尾故障。实际项目按素材特点选阈值，例如纯黑转场、屏幕录制和静态图表会产生有意的命中。

## 按问题选择检查成本

| 要回答的问题 | 可复核证据 | 返工位置 |
|---|---|---|
| 能否以要求的规格交付 | 默认用 measure.py --quick 核对计划、轨道、帧率、时长和首中尾合图。需要全量技术检查时解码计帧 | 输入损坏、裁切、编码或封装 |
| 指定动作是否发生，前后镜主体是否一致 | 在定稿中标出帧号，比较身份参考、接触前后和动作峰值。用 review_reference 检查有参考的片段 | 选材、剪点、参考绑定或生成镜头 |
| 旁白是否听得清，字幕是否同步 | 试听最终混音，核对关键字的实际发声和字幕出现帧。必要时分轨听同一段 | 讲稿、配音、字幕映射或增益 |
| 需要全片内容详审 | review_media 逐段传实际画面和音频；当前每段 30 秒，画面采样 2 fps。段内时间加段起点还原成片时间。闪帧和快速接触另取逐帧证据 | 对照原始需求，修命中镜头并复查相邻切点 |

检查的是哪一版文件，记录其 SHA；版号相同而字节改变时需要重新建立证据。完整工程包同时保存 edit、源媒体、字体与实际重放命令。对外只需成片的交付沿用场景快速验收路径。[技术测量](../../skills/film-production/scripts/measure.py) · [独立音画审查](../../scripts/media_review.py) · [审查配置](../../config/reviewer.json) · [交付约定](../../skills/film-production/references/rendering.md)
