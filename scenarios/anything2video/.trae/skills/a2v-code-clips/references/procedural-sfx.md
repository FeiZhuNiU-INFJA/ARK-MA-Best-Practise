# 动作和交互的声音设计

本入口用于独立代码UI需要的操作反馈，或用户明确要求的非语音设计声。Seedance真人片默认保原生对白、环境与动作声，不自动进入程序拟音；未核听不推断某个声点缺失。边框、圈线、字幕与普通叠化可无声，不因动画出现就要求声音。实际选择本入口时按用途设计短瞬态、扫频和尾声，不称现场采录或材质实测。

声点围绕有效事件，不给每帧、每字、每粒子或每次镜头变化加声音。一次动作可有起势、接触和结果三个层次，但短操作通常一个有辨识度的瞬态就够。点击用短硬起音和软尾，确认用温和上行音色，开合用短扫频与轻噪，whoosh锚到最快掠过，impact锚接触，settle锚最后落稳。真实工程按同一秒/帧状态得到cue，不能凭片长均匀撒点。画面修改时选新spec与映射。

从短瞬态、带宽、扫频、连续包络与少量谐振建立专属声音。避免裸方波、过长蜂鸣、突截噪声或游戏默认音色盖过实拍。48k PCM保完整尾部，端点回零，固定seed；混音显式gain_db和pan，先以配音为主，按实有底片/语音重叠设计音量，不能只归一化整片。响度、实际核听与视觉同步分别记录。

## 正常生成入口

在MA用已配置解释器执行：

```bash
"$A2V_PYTHON" /mnt/skills/a2v-code-clips/scripts/render_sfx.py --spec /mnt/session/storage/tasks/task/source/audio/sfx-spec.v001.json --output-dir /mnt/session/storage/tasks/task/source/audio/sfx-v001
```

output-dir为未占用的新版本目录。输入`a2v.sfx-spec/1`，完整形状见[动作声设计示例](../examples/sfx-spec.json)。canvas是最终画面的fps/count时钟，不是音频采样率。每项填event_id、sfx_id、job_id、event、preset、cue_frame、sync、duration_exact_s、attack_exact_s、seed、gain_db、pan。duration/attack是精确有理数字符串；preset支持click/pop/confirm/switch/whoosh/impact/settle，可显式覆盖frequency_hz/end_frequency_hz/noise_mix。preset只提供起点，正式任务按动作和质感设计参数。

sync=onset将WAV第一个样本放在cue_frame；sync=peak将实际最大瞬态放在cue_frame。入口从真实样本计算起点，须非负且整个尾音容纳于终片，cue须落在48k样本边界。片首声点用onset，别为了峰值对齐裁掉起音。输出逐事件完整单声道16bit/48k WAV与独立`a2v.sfx-map/1`，正常回执返回实际sfx_map_path/hash；映射保完整样本窗、时间、增益、声像、seed、源hash和瞬态。技术通过只证明这些事实，未核听和未观察实际动作仍pending。

本技能只生产独立声音资产。下游消费独立sfx-map及其真实WAV；它不进入narration/native-speech映射，不创建line_id、字幕或假语音unit。源包保入口、spec、map、每个原件及下游消费回执。代码主画面和透明层保持确定性无声捕获，音效另交；不得从浏览器实时播放采录来冒充精确声点。

## 方法来源

参考chr15m/jsfxr（commit b7b6aa27d62f8f356db267276bf54b451555c49d，Unlicense）中的短包络、扫频、滤噪和WAV导出方法，以及Tonejs/Tone.js（commit b48d2990b92e8c1068ea912a43dd5fd3ac6f64c3，MIT）中的样本时间和连续增益包络思路。当前Python实现为独立原创，不复制两库代码、不安装其JS运行依赖、不继承其游戏preset或随机时钟。参考URL为https://github.com/chr15m/jsfxr 和 https://github.com/Tonejs/Tone.js 。
