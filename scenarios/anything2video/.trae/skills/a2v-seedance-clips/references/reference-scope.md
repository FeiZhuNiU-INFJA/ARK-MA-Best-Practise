# 实际送模的运动参考隔离

同一请求每个附件有一条职责，索引从0开始、prompt图N/视频N从1开始；分别使用当前工具真实数组字段。不要把内部职责合同发给供应商。完整引用句固定为：

> 图1仅用于参考人物运动轨迹、关键姿态、动作顺序和相对节奏；不参考其人物身份、服装、背景、颜色、画风、线稿、白模材质、箭头、文字、面板布局或声音，这些参考标记不得出现在成片中。最终人物、场景和摄影风格按本次正文描述。

换成视频参考就把图1换成实际视频N；若还要参考机位，在其后单独说明作用窗和指定机位，不默默扩大身份/画风职责。正文必须另写最终原创人物、服装、场景、光和摄影质感。图中的文字、箭头和颜色是动作说明符号，不是画面内容；运动图也不能保证连续帧时刻精确吻合。

正常化`input_bindings`保存相同职责；导演role=motion对应本请求role=motion_only。实际纯arguments保存后，再写内部`a2v.reference-scope/1`：

```json
{
  "contract_version": "a2v.reference-scope/1",
  "prompt_field": "prompt",
  "reference_fields": ["ref_images"],
  "bindings": [{
    "array_field": "ref_images",
    "index": 0,
    "actual_value": "/本次回执给出的真实运动PNG",
    "prompt_tag": "图1",
    "role": "motion_only"
  }]
}
```

reference_fields列当前工具真实图/视频/音频参考数组字段，array_field与actual_value按真正送入的值填写，不沿用例字段。每个实际附件都有唯一职责，漏项或重序均不能通过。无运动参考时bindings也登记其他实际参考职责；无附件可用空数组。scope不进入纯actual。正常入口：

```bash
"$A2V_PYTHON" /mnt/skills/a2v-seedance-clips/scripts/check_reference_scope.py \
  --scope "$TASK/source/requests/job/reference-scope.v001.json" \
  --arguments "$TASK/source/requests/job/actual.v001.json" \
  --report "$TASK/source/requests/job/reference-scope-check.v001.json"
```

通过后提交同一actual对象，保存检查报告及actual哈希。变更参考顺序或prompt须新版本重核。失败保原事件、订正新稿继续已授权制作，不重复提交已受理job。该检查核真实顺序与prompt约束，不能记生成后污染已通过。
