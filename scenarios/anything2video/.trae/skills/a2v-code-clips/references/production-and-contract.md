# 输入规格、实际渲染与结果合同

独立非语音动作声另消费本技能procedural-sfx.md的a2v.sfx-spec/1与正常render_sfx入口，输出真实WAV和a2v.sfx-map/1。它不是视频render-request、TTS、字幕或代码主片；同版源包保spec、入口、完整WAV、map及下游样本消费证据。视频和透明层仍输出完整连续帧，音效使用同一动作事件但独立时钟映射。

时间机器字段使用整数帧/样本、字符串fps/rate与有限数值秒；内部Fraction只用于运算，写完整JSON前转为这些类型。秒值需要精确回查时另存有理字符串，不用default=str隐式改变合同字段类型。

独立需求整理为单job；有导演计划只读取指定job/实现/对象/局部时窗/层序与真实输入，不改变计划内容。按调用者工作/输出目录执行，权限以当前平台为准。

自写制作源码负责正常初始化自己输出的父目录。首次`open`、`write_bytes/write_text`、WAV写入、GLB导出或保存图片前，Python对最终文件路径执行`Path(path).parent.mkdir(parents=True, exist_ok=True)`；Node对应`mkdir(dirname(path), {recursive: true})`。每个资产和报告用同一实际路径创建目录并写入，不把`audio/music`与`source/audio/music`等不同位置混用。若shell将stdout/stderr重定向到日志，先创建日志父目录，因为重定向早于脚本启动；不读取尚未生成的文件或以ls确认目录。

导演v2正常化：job.spec→本合同对象/轨迹/材料/文字规格；目标窗口长度/video_spec.fps给有效秒数，再乘本render job的fps得到源total_frames，必须为整数；segments引用的shots→画面与摄影约束；display_text→准确内容与按秒换算的源采样窗。segments.local_frames仍使用目标video_spec.fps，不能拿它当capture的count。例：60fps目标240帧是4秒，120fps render输出480帧，assembly.source_use另记[0,480)、fps=120/1、rate=1/1。此例只说明时钟换算，实际源fps按本次正式job确定。没有production_groups要求。计划request_duration_s与局部使用长度不是代码工具统一接口，正式代码输出帧数按已定规格确认。

## 1. 输入合同

`a2v.render-request/1`必选`task_id/output_dir/job`；`work_dir/plan_path`可为null，`assets/fonts`缺省[]。独立自然语言可由本技能正常化，缺关键结构或字体则明确pending。

job含`job_id/implementation/output_asset_id/role/spec/target_frames/objects/motion/layers/instructions`；3D再给`world/camera/materials/lights`与层级。仅把二维对象改叫“3D”不是三维规格。

`spec`宽高、total_frames为正整数，fps为正有理字符串，声明background/alpha_mode/color_space/seed。区间半开`[start,end)`；目标位置与源局部时间分开。

`fonts[]`每项`font_id/path/family/weight/sha256/license_ref`；`assets[]`每项`asset_id/kind/path/sha256/source_ref`。font_id=null或fonts=[]不表示文字字体已经解决。

下面是**未执行完整二维请求**，独立演示三个编号对象聚拢后返回、数量与身份保持的制作方式。首次正式制作前补真实字体：

```json
{
  "contract_version": "a2v.render-request/1",
  "task_id": "balls_demo",
  "output_dir": "/mnt/session/storage/tasks/balls-render",
  "work_dir": null,
  "plan_path": null,
  "assets": [],
  "fonts": [],
  "job": {
    "job_id": "render_balls", "implementation": "browser_canvas",
    "output_asset_id": "balls_video", "role": "primary",
    "spec": {"width": 1080, "height": 1920, "fps": "60/1", "total_frames": 480, "background": "#101828", "alpha_mode": "none", "color_space": "sRGB", "seed": null},
    "target_frames": {"start": 0, "end": 480},
    "objects": [
      {"object_id": "ball_1", "label": "1", "color": "#D94E56", "radius_px": 60, "origin": [150,380], "center": [390,920]},
      {"object_id": "ball_2", "label": "2", "color": "#3478C8", "radius_px": 60, "origin": [930,380], "center": [690,920]},
      {"object_id": "ball_3", "label": "3", "color": "#C28B20", "radius_px": 60, "origin": [540,1640], "center": [540,1180]}
    ],
    "motion": [
      {"frames": {"start": 0, "end": 120}, "from": "origin", "to": "center", "easing": "ease_out_cubic", "endpoint_sample": 119},
      {"frames": {"start": 120, "end": 270}, "from": "center", "to": "center", "easing": "hold", "endpoint_sample": null},
      {"frames": {"start": 270, "end": 420}, "from": "center", "to": "origin", "easing": "smoothstep", "endpoint_sample": 419},
      {"frames": {"start": 420, "end": 480}, "from": "origin", "to": "origin", "easing": "hold", "endpoint_sample": null}
    ],
    "text_style": {"font_id": null, "font_size_px": 64, "color": "#FFFFFF", "align": "center"},
    "layers": [],
    "instructions": "编号全程跟随；中央为三角位置，不融合，数量和半径不变；不加语音或音乐"
  }
}
```

原创磨砂泵瓶的完整3D job另在风格教材正文；灯、相机和真实材质数值需制作时补齐，不能拿准备规格当工程已完成。

## 2. 正式执行

按已选实现的公开入口执行，入口登记实际资源与运行结果，不让Agent先查版本、exports、目录或环境报告。本项目执行在MA；其他Agent遵守调用者环境。

当前MA标准依赖由Environment的`packages.apt/pip/npm`原生声明并预装；`build_script`只准备指定Blender/浏览器二进制、字体和可复用运行资产。初始化完成后全部固定依赖已经就绪，`setup_script`不执行包安装或下载，制作默认复用预装模块。用户明确要求安装某包或授权缺失任务包时，允许装到本任务source/runtime独立目录，保存原文、精确版本、来源、路径和完整实际日志；消费者显式绑定新解析根，不修改共享预装根或Environment。Python脚本使用A2V_PYTHON，浏览器使用PLAYWRIGHT_BROWSERS_PATH。节点socket和动画按完整工程中的真实实例处理，CLI直接用本文正常参数；不另设接口预读步骤、不猜路径或安装全部工具。系统与预构建问题由部署者更新配置，不在制作技能中加通用循环重试或静默兜底。

后台执行的工具参数不是建模脚本参数。当前MA的Bash显式`run_in_background=true`须有非空`task_description`，普通`description`不满足该字段；按当前真实定义填写command、超时与两个描述字段。受理后保实际task_id，完成通知后取完整stdout/stderr与退出码。未受理不代表构建入口运行过，参数错误保第一失败，按真实schema订正后提交。

运行配置由调用者预先部署，正常入口内部加载所需信息；Agent不先读取环境或专项报告，不运行env/grep/sed/which、`--python-expr`或试渲染确认环境。Blender插件属性从真实实例使用，不假定插件类存在于`bpy.types`。源码参数、字体与实际资产由正常构建入口核验；环境记录不复制到outputs或源包，也不作为产品资产或画质证据。

工程生成前一次落实所有设计，只用Write整体保存完整版本。同一实际路径的写入、回读和依赖构建串行；不同文件无依赖时才可并行。收到回执后Read全文，核函数/参数/声明、入口和末尾完整，再交正常构建与全帧捕获。所有实现保同版全部资产、相机target、显隐、背景、灯、动画和渲染设置，不能切片删掉中间依赖。Canvas完整结构见自有examples/canvas-scene.html。本次要求效果观察时，正式捕获后保真实关键视角、连续动作窗与源映射，供独立观察；技术调用错误保完整日志，由调用者按本合同订正本任务工程的新版本、完整回读并重核后继续正式制作，不抹去首次失败。

设置完整state(frame/spec/seed)，资源ready后捕获；模拟先固定初态求解或烘焙。浏览器保存pageerror/404/shader/context错误，Blender使用A2V_PYTHON执行正常入口，保实际A2V_BLENDER命令与全日志。命令不接tail/head/grep过滤、不使用2>/dev/null，不以管道末项退出码代表构建或渲染。环境已初始化，无需制作前再渲染探针或小窗；本项目正式执行在MA。

Blender正常构建使用`scripts/build_blender.py --script <完整源码> --blend <新.blend> --evidence <新证据目录> -- <源码实际参数>`。源码只创建场景与资源，不自行save_as_mainfile；`--`后的参数须由该源码真实CLI支持。入口无需--frame、--previews或尺寸参数，不渲染任何预览。

入口在MA一次构建，保全stdout/stderr、真实退出码及commands.json。内部build_blender_project.py在同一进程解析FILE贴图/外部字体真实路径，核原字节、pack_all与打包字节并保存绝对.blend；源码不提前保存而改变路径基准。project-assets.json（a2v.blender-project-assets/1）登记真实资产。源图、字体、build_blender.py、build_blender_project.py、capture_blender.py与项目源码保入源包，序列/缓存/链接库按实际用途另登记。只包含本任务真实消费的文件，不递归打包工作区和依赖目录。

保存成功后返回build-result.json（a2v.blender-build/1），包含script/blend及哈希、commands、project_assets_path/project_assets_sha256。入口的visual_review=not_requested仅说明技术范围。Read报告后使用同版blend交capture_blender.py一次生产正式全帧窗，核编号、PNG加载、尺寸、编码与完整解码。返回a2v.render/1与源清单；独立效果观察按本次要求登记真实媒体与报告，不用技术通过代替。build_blender_preview.py及verify_blender_preview.py仅供明确专项技术回归；历史a2v.blender-preview/1合同仍可读取，但不是常规广告入口。

全帧输出编号完整，编码不隐式drop/duplicate或改fps。原序列和派生编码分开登记，不将静态重复像素当缺帧。

明确选择透明输出时，capture_browser.py/capture_blender.py使用`--output-mode rgba_sequence`，分别不传movie/output；局部PNG数量、实际RGBA、尺寸、alpha范围和可见内容由同技能media_frames.py正常测量。返回真实frames_dir/first_file/frame_manifest/contact_sheet与alpha_channel_status，交消费者，不经过丢alpha的H.264通路。Blender工程提前设置film_transparent及PNG RGBA。屏幕贴层与模型材质输入按自有overlays-and-surface-textures.md分别登记，贴图及字体由正常工程保存入口核路径与打包。

浏览器主片和RGBA工程都以`window.a2vReady`作为资源启动合同：初始false，图片decode、纹理、字体load/ready与场景绑定全部await完成后设true。capture_browser.py与capture_canvas.py等待此标志和帧函数；capture_browser结果及browser-events保存实际readiness，旧结果缺该字段不能冒称已执行新版启动检查。

capture_browser可选`--project-root <真实工程资源根>`，HTML必须属于此根，HTTP URL保其根内相对位置。共用`source/projects/fonts`的多job工程传共同`source/projects`；单job根下自足资产可省略此参数，默认HTML父目录。入口只提供根内文件及已部署模块，不提供根外字体/图片；结果保project_root及实际404。所有复现命令保存该参数，源包保实际消费的共同资源。

导演source_use.clock=planned_timeline只是目标CFR时间坐标。代码捕获的源fps/count仍取job.spec实际renderer规格，由目标时长乘源fps计算；不能用计划CFR帧数覆盖源count。生成回执记录真正的源帧、fps与hash，交消费方按秒重新映射actual_source。

Canvas主画面用capture_canvas.py的完整CLI参数一次制作；其同一次编码保存逐帧PNG路径与哈希清单，并在回执交frame_manifest/hash与result_path。所有正常主片编码与RGBA测量入口统一返回`frame_manifest`与`frame_manifest_sha256`，包括浏览器、Blender与供Remotion/Manim消费的编码入口。下游打包或合成直接引用真实清单及其哈希，不另算同一份哈希，不以第二次编码、手写Python命令或再次渲染来补源帧证据。帧清单、工程与用于成片的片段属于同一次捕获。

需要将成片解码为PNG时，用本技能自带`scripts/decode_frames.py --input <实际片段> --frames <新工作帧目录> --evidence <证据目录>`。它明确`-vsync 0 -start_number 0`，真实首帧为000000.png；读取其实际返回的frames_dir/first_file/count，不能用FFmpeg默认从1开始的序列再猜0。帧和时间映射保真实源指纹。

对象/编号/轨迹在生成前按完整源码与规格落实，生成后消费正常入口的真实帧号、资源和数值报告，本次要求动作观察时实际读取连续帧，不由轨迹数值推视觉通过。整幅平均像素差只可描述，不设无依据的通用运动通过阈值。小对象运动时整幅均值很小属正常；不为已合格片段另造任意阈值或通过降阈值制造合格。

降尺寸、删对象、换实现会改变合同，不能静默报完成。真实技术错误保完整日志，不将未完成项伪称成功。

## 3. 输出合同

核心为真实片段/序列、可编辑源、`render-result.vNNN.json`、`render-notes.vNNN.md`、`current-render.json`。源含配置、入口、真实依赖锁、资产/字体与复现命令；Blender另保.blend与脚本。

这些角色文件实际放source/results/render/<job_id>，工程和源序列在source/projects/<job_id>，证据在source/evidence/<job_id>，当前片段/层在clips或layers。/1示例旧输出位置不作为新任务根目录规则，正式路径由调用者明确传入。

`a2v.render/1`字段：

| 字段 | 形状 |
|---|---|
| `task_id/result_version/status/example_only` | prepared/running/complete/partial/blocked/failed |
| `job_id/implementation/normalized_spec` | 完整本次job与实际实现 |
| `runtime` | null或真实版本、设备、API/CLI与依赖证据 |
| `sources[]/input_assets[]/fonts[]` | 实际路径、类型、哈希与授权来源 |
| `outputs[]` | asset_id/path/planned_path/kind/sha256/bytes/measurements |
| `layer_mapping` | null或source_local_frames/target_frames/fps/z_order/alpha_mode/audio_policy |
| `execution` | command_ref/log_ref/exit_code/status；未执行null |
| `checks[]` | check_id/status/evidence_ref/detail；未执行not_run |
| `errors[]/unresolved[]/visual_review` | 入口登记具体技术缺项；技术入口visual_review=not_requested不替代本次独立效果观察，已观察媒体另绑定真实报告 |

measurements给真实宽高、fps/time_base、帧数、时长、编码、像素格式/alpha、完整解码范围与证据。未产出测量null，计划路径不是实际ready资产。

`current-render.json`含`contract_version=a2v.current-render/1`、task_id、result_version、result_path、notes_path、result_sha256、status；结果与说明写完再建立指针。

48帧文字alpha完整准备结果在技能根目录`examples/text-alpha-result.json`，同版说明为`examples/text-alpha-result.md`；它不是可供合成消费的图层。

## 4. 完成条件

真实全帧输出、必需几何/文字/alpha检查、实际测量与完整源登记完成才complete。元数据探测不是完整解码；字形、包围盒、数量/对象、几何规则各给范围与证据。

alpha核完整通路、数值与模式，短层保局部到目标映射和层序。数值几何不证明造型相似或美感；本次要求效果观察时实际看造型、材质、连续运动与合成层可辨性。仅静帧不证明运动稳定，未观察属性保持未核，不写视觉pass。

保存命令可交“复现入口已提供”；另一个干净受控环境真实重建过才说“重建已验证”。确定性不承诺跨GPU/浏览器/版本逐比特一致；未重跑检查写not_run。
