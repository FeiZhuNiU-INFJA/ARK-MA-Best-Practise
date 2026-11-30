---
name: a2v-seed3d-assets
description: 将已就绪实体或部件参考图通过豆包Seed3D 2.0生成带纹理PBR的3D资产，保请求、任务、原始ZIP、GLB节点材质纹理和来源哈希。供Three.js/WebGL等消费，用户明确要求时也供Blender使用；不制作参考图、不渲染视频、不把整模假定为可拆部件。
---

# 从参考图得到可复用的实体模型

调用者传入已授权的`output_dir`绝对路径、参考图真实路径和用途。所有新建实体模型都采用图像→模型资产这条路线；消费者负责导入、尺度、装配、绑定、运动、布光与渲染。文字、轨迹、粒子、光场、坐标轴等解释图形不属于实体模型。用户已有模型按实际来源登记后可复用，不重复付费生成。

正常生产入口是本目录`scripts/seed3d.py`，在MA通过`"$A2V_PYTHON"`运行。令`S`为当前挂载本目录绝对路径，`O`为调用者指定内部输出根，入口如下：

```bash
"$A2V_PYTHON" "$S/scripts/seed3d.py" prepare --image /absolute/reference.png --asset-id fan_impeller --purpose "风扇叶轮实体" --output-dir "$O" --version v001 --subdivision-level medium
"$A2V_PYTHON" "$S/scripts/seed3d.py" submit --request "$O/source/requests/fan_impeller.v001.request.json" --output-dir "$O"
"$A2V_PYTHON" "$S/scripts/seed3d.py" wait --receipt "$O/source/requests/fan_impeller.v001.receipt.json" --output-dir "$O" --timeout-seconds 2400
```

`prepare`真实检查图像像素、格式、大小、比例和hash，将图像以data URL绑定请求；text字段仅为官方规格参数，不能塞入语义生成提示词。默认模型精确ID为`doubao-seed3d-2-0-260328`，medium规格按官方API为500000面；实际三角面数另按模型文件测量，不能将请求规格当实测值。非用户指定不能为了演示缩减到low。

凭证只读取MA Vault注入的`A2V_SEED3D_API_KEY`，不要打印、写入文件、在脚本安装其他服务或尝试从平台路径捞取token。API仅连接`https://ark.cn-beijing.volces.com/api/v3/contents/generations/tasks`。下载使用本次成功响应的真实`content.file_url`，不猜存储URL；文件链接有效24小时，成功后及时保原ZIP。平台网络权限由部署者配置，失败保完整响应，修合同后继续，不静默切模型。

`submit`是一次真实付费提交；已存在receipt的请求不得重发。`wait`仅查询这个已受理任务，queued/running正常等待，失败原样记录；超时保任务ID供后续继续查询。也可以分别调用`status --receipt ...`和`collect --status ...`；`status`生成带查询时间的独立JSON，`collect`仅接受succeeded和精确模型匹配。入口无通用重试或模型兜底。

输出合同为`a2v.mesh-asset/1`，保：

- 原图副本和来源、规格、完整请求（包含图像data URL但不包含密钥）、创建回执、每次查询状态；
- 原始下载ZIP及hash、安全展开后的全部模型与纹理文件；
- 每个GLB的实际mesh/primitive、顶点和三角面数、node父子结构、材质PBR字段、贴图image/texture索引、边界框；
- `asset_id`、精确模型ID、真实task ID、图像→task→ZIP→GLB哈希链、可用renderer文件路径及尚未核验项。

拆解动画必须有实际可动部件资产。整体模型只有一个节点时，不能将它叫“完整语义部件”；优先为每个独立部件准备参考图、独立模型任务，保局部坐标、尺寸、装配接点和部件清单。生成模型的背面、内部、孔洞和具体工程结构没有观察依据时要明确未知，不写成真实技术结构。导入后必须检查纹理加载、法线、连接、尺度、镜头下轮廓和部件运动；文件解析通过不等于效果验收。

官方依据：[创建API](https://www.volcengine.com/docs/82379/1856293?lang=zh)、[查询API](https://www.volcengine.com/docs/82379/1860231?lang=zh)。本技能独立交付模型合同，不调用其他技能。

## Optional reference experience

Optional: when relevant, consult the notes in `References/Experience/`. These notes do not change the Skill's required workflow or acceptance criteria.
