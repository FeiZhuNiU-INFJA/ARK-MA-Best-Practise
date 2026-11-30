# 语音剪口、动作状态与代表材质

在工程根目录维护实际采用的 edit.json 与 manifest.json。单一连续渲染源可作为一个 shot，有多段采用区间时按实际时间拆镜。下列字段仅用于相应镜头。完整工程随包保留被调用的脚本和实际证据。

## 语音

“大约”允许片长随完整句伸缩。遇到“严格”或“最多”先在限额内缩稿或重选完整原话，再合成、实测。计划 presentation.narration 登记必需旁白和收据。混音和交付共读源区间、采用起点、帧数、变速和延后入轨时间。豆包无字级边界时保留完整解码时长。供应录音先听源片，按完整句标源区间。另有必听对白时在 edit.audio_tracks 声明，例如：

```json
{"id":"reply","role":"dialogue","required":true,"path":"assets/reply.wav","speech_interval":[0.18,2.81],"expected_ending":"就交给你了","start_frame":48,"frames":70}
```

每段必听语音写 expected_ending，取讲稿的实际词尾。TTS 区间取该语音 SHA 对应的收据。音乐可单独淡出。编码成片最后一句、临近剪口的语音须从定稿试听。听错时依次比对讲稿、源音频、选段、混音、导出，修复最早出现错误的一步。

## 关键状态

在 manifest.continuity_events 按叙事顺序登记改变后续镜头的事件。代码动作、血条、音效和计分读同一事件数据。实拍或生成镜头先看采用片段，在可见接触或反应处量源时间。source_seconds 使用原素材 PTS，frame 使用成片零起算帧。替换候选、换序和变速需要重新映射。无法辨识触发动作时改选段、机位或补镜。

```json
{"id":"blocked","entity":"fighterB","property":"hp","trigger":"前臂挡住拳头","shot_id":"s2","asset_sha256":"填写所用镜头的实际哈希","source_seconds":0.5,"frame":84,"before":70,"after":70,"delta":0}
```

按本片规则登记数值。空挥或无伤格挡可记录 delta=0，K.O. 时一起核对血量和停表。剧情可登记钥匙持有者，教程可登记操作前后的参数。用下一镜的首个事件或入镜观察再次登记继承值。跨场重置、倒叙才填写 reset_reason。查看事件前、当下、后的帧与下一镜开场，复核触发动作、状态和后果。

## 材质

分镜写清观众需要辨认的外观、结构或空间关系，逐镜选择真实素材、审核过的图像、科学插画或带材质的三维资产。皮肤可先拍微距，再以匹配方向切入结构剖面和代码标注。科普结构和比例依据可核对资料。批量渲染前以目标机位、分辨率输出最难一镜的代表帧和短段。查看皮纹尺度、颜色、高光、运动时纹理是否漂移；产品查看粗糙度、接触阴影和轮廓。代表镜头像塑料或层次难辨时先换素材、机位或表现方式。选定试片后在 manifest.material_proofs 登记一条记录：

```json
{"shot_id":"macro","source":"登记采用微距底片的来源","criterion":"能辨认皮纹与其上的汗滴","preview_path":"proofs/macro.mp4","preview_sha256":"实际 SHA-256","finding":"记录在目标分辨率看到的纹理及运动表现","frame":12}
```

frame 是镜内偏移。比较定稿相应位置和试片，再核对剖面中同一皮肤表面和汗滴的对应关系。

## 定稿复核

运行 rendering.md 中的 measure.py。若时间线另存，传 --edit。脚本会检查映射并在报告旁的 focused-review/ 下提取需要的定稿片段。首次待审时报告返回失败；逐条读 focused_review，试听或观看对应文件。沙箱中可用 review_media 听取实际声音。记录实际观察，语音需逐字填写听到的词尾。复制 binding.json 的两个哈希到同目录 observations.json 并添加：

```json
{"observations":{"speech/reply":{"pass":true,"heard_ending":"就交给你了","finding":"尾字清楚，音乐在尾字后淡出"},"event/blocked":{"pass":true,"finding":"接触前后值相同，下一镜继承"},"material/macro":{"pass":true,"finding":"具体写下对照试片看见的材质细节"}}}
```

再次运行同一命令。换定稿或时间线需重新审片。验收文件留在工程中。
