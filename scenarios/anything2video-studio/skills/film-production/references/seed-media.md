# 图像、视频与网格生成

图像使用 MA 内置 GenImage，视频使用 GenVideo。调用前核对计划、已用次数和用户给出的上限，按当前工具支持的参数附上已审核的参考文件。工具支持指定输出路径时使用计划路径。工具返回会话文件时，将实际产物复制到对应的工程路径，再检查内容并记录 SHA-256。中断时按[任务恢复](recovery.md)核对原会话事件。

## Seed3D 2.0 接入 Three.js

将下方重建请求保存为工程内的 JSON，按[沙箱制作命令](sandbox-production.md)用 `submit_seed_media` 提交文件名、SHA-256 和当前计划版本。保存返回的任务 ID，用 `seed_media_status` 按原输出路径查询并取回网格和收据。


单张对象图需要转台、新视角、可重用机位、光照、深度、遮挡或动作预演时，选 Seed3D 重建静态网格。精确尺寸选真实 CAD 或手工三维，真实动作选实拍，平面图层优先 Seedream 或现有图片。需要手工绑定、精确机构、形变或包装文字时，用实际模型部件、图稿和独立动画。

经审核的单物体源图示例：

```json
{
  "kind": "mesh",
  "mode": "reconstruct",
  "output_path": "assets/3d/packshot-low.zip",
  "references": [{"asset_id": "packshot-front", "role": "reference_image"}],
  "options": {"file_format": "glb", "subdivision_level": "low"}
}
```

源图宽高各 300–6000px，宽高比 0.4–2.5，最好同主体清晰分离。Seed3D 接受图生 3D，不使用创意文本。新任务固定提交 `file_format:"glb"`，省略时也是 GLB。结果仍是 ZIP，解包获取实际 `.glb` 和可能随附的素材，再用 Three.js 的 GLTFLoader 验证。多边形档位 low/medium/high 分别标称 10 万、50 万、100 万，预演先用低档，特写确需精度再加密。将供应商 ZIP 和源图完整保留。

按 [Three.js 三维渲染](three.md) 从本地路径加载 GLB。检查纹理、PBR、坐标轴、尺寸、轮廓、法线和拓扑。至少看正面、侧面或斜侧面、背面和动作峰值。隐藏表面标为推断。包装贴准确的授权图稿。相似度或结构不够时采用实拍、已授权模型、人工重建或二维合成。Seedance 用实际审核过的渲染帧或渲染视频，分开身份与动作参考。已采用的衍生素材用 `source_asset_ids` 登记网格、贴图和收据，源码包同时保留场景、脚本和重放命令。
