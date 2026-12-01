# 在方舟沙箱制作和审查

从运行时挂载定位 Skill，用 Bash 检查 Python、FFmpeg 及所选渲染依赖。读取实际的 `A2V_WORK_DIR`（新会话为 `/mnt/session/storage`），每个工程使用独立子目录，源帧、中间音视频、运行记录和审查证据留在工程内。输入目录读 `A2V_UPLOAD_DIR`（默认 `/mnt/session/uploads`），交付目录读 `A2V_OUTPUT_DIR`（默认 `/mnt/session/outputs`）。方舟与豆包凭据由 Vault 在出站时注入。工具参数以实际接口为准，记录服务返回的模型和任务 ID，缺失值写 null。

所有命令使用同一个工程根目录。命令的最后一个参数是工程内的本地 JSON 文件，正文描述之外的参数以实际文件为准。

```bash
cd "$PROJECT"
python3 /mnt/skills/film-production/scripts/studio.py \
  --project "$PWD" submit_production_plan plan-call.json
```

| 操作 | 本地 JSON 字段 |
| --- | --- |
| `submit_production_plan` | `manifest` 是计划对象，`expected_revision` 首次为 0，后续为最近受理的版本。计划对象的 revision 加一。用户在对话中明确设置累计上限时，同次提交传入例如 `"budget_caps":{"max_video_calls":1}`；后续修订沿用已记录的上限，用户取消累计上限时传空对象。 |
| `submit_asset_review` | `review` 是观察记录，字段见制作契约。 |
| `submit_seed_media` | `basename`、`sha256` 是生成请求文件的实际文件名和哈希，另传 `expected_revision`。用于 Seed3D 网格重建。 |
| `seed_media_status` | `output_path` 是原提交的计划输出路径，可选 `wait_seconds`，范围 0–25。 |
| `synthesize_speech` | 讲稿请求文件的 `basename`、`sha256`，以及可选的短 ASCII `output_prefix`。输出路径及哈希从结果的 files 读取。 |
| `review_reference` | 候选视频的 `basename`、`sha256`、`reference_asset_ids` 和 `entity_ids`。 |
| `review_media` | 实际定稿或片段的 `basename`、`sha256`。 |
| `commit_edit` | `expected_revision` 及 `edit` 对象，或本地剪辑文件的 `basename`、`sha256`。 |
| `export_evidence` | 完整交付时填写定稿的 `basename`、`sha256`。将返回对象写入 `verification.json` 的 `production_evidence`。 |

计划、服务任务 ID、审查缓存和失败记录保存在工程的 `.studio/` 中。新任务要沿用当前工程的已用记录，生成状态不明时先对账。同一输出路径不能提交不同请求。Seed Audio 直接调用 `seed_audio.py`，计划路径使用 `.studio/plan.json`。

图像与视频由 MA 内置 GenImage 和 GenVideo 生成。按计划路径检查实际文件并记录 SHA-256。Seed3D 网格的收据保存在主素材旁的 `<文件名>.seed/`，旁白结果在 `assets/speech/`。

制作依赖均位于 Skill 的 `scripts/`，审查模型配置位于 `config/reviewer.json`。`studio.py` 使用独立运行模块，将任务和审查缓存写入当前工程的 `.studio/`，无需本地部署控制器。

`review_reference` 和 `review_media` 由沙箱读取当前工程素材，再请求独立审查模型。保存审查输出供剪辑和交付核对。默认只发布经快速检查的成片，请求完整工程时再发布完整交付件。
