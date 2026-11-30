# 当前图像定义与正常请求检查

这一步在第一次图像外呼前执行。使用当前会话真实工具定义决定画幅；构图喜欢某个宽高比不表示工具允许这个值。当前只需产品身份参考时，从当前允许值选择适合完整瓶身的竖幅，不凭广告平台常见比例造接口枚举。

先直接保存当前工具可读定义，再用Write保存完整工具定义记录，命名为`<本会话真实工具名>.definition.json`。没有供应商原始JSON Schema时如实标明“当前可读定义的忠实结构化整理”，不能冒称原始schema。定义只在当前会话和相同工具范围复用，历史测试文件不作为本会话允许值依据。

传给`--definition`的完整文件顶层含以下三个字段；工具参数的JSON Schema全部嵌在`input_schema`内：

```json
{
  "tool_name": "当前真实工具名",
  "definition_source": {
    "kind": "current_session_tool_definition",
    "readable_definition_path": "调用者output_dir/source/requests/tool-schemas/当前工具.md",
    "session_source": "当前会话可读工具定义的实际来源",
    "derivation": "忠实结构化整理，不是供应商原始schema"
  },
  "input_schema": {
    "type": "object",
    "additionalProperties": false,
    "properties": {},
    "required": []
  }
}
```

按当前工具的可读定义替换示例中的工具名和来源，并填全`input_schema.properties/required`及其余限制，再把整个外层记录保存为一个文件。这个空properties示意不能直接执行。单独的`{"type":"object","properties":...}`属于嵌套的参数schema，不是本入口的完整定义记录。ratio须保完整enum，不能只写string或只列本次想用的值。参考数量上限写入maxItems。字段说明中的本地文件存在、图片格式、输出不得已存在等要求仍须按真实文件单独核，不能把文字description当自动检查。

“完整字段”也包含后台编排字段，不能只保存媒体内容参数。若当前工具声明run_in_background与task_description，两者都写入properties，真实默认与条件分别记录：字段非空用minLength=1，显式run_in_background=true才要求描述时，if中同时使用required和const，不能把省略的默认模式也误判为显式true。例如当前定义与此条件一致时：

```json
{
  "allOf": [{
    "if": {
      "required": ["run_in_background"],
      "properties": {"run_in_background": {"const": true}}
    },
    "then": {"required": ["task_description"]}
  }]
}
```

这是条件表达片段，需和当前完整properties/required合并，不是独立工具schema，也不是图像工具一定具有这些字段的声明。条件只写在description中不会被通用JSON检查器执行。

使用Write保存当前normalized记录和纯工具arguments.json，准备逐字文字、图N顺序与真实输入哈希；然后正常运行本技能自带入口：

```bash
"$A2V_PYTHON" /mnt/skills/a2v-reference-images/scripts/preflight_media_request.py \
  --tool-name "当前真实工具名" \
  --definition "当前完整工具定义记录路径" \
  --arguments "当前纯工具参数JSON路径" \
  --report "当前新版本请求检查报告路径"
```

读取实际返回的`a2v.media-request-preflight/2`报告。`definition_path/definition_sha256`绑定完整定义记录，`arguments_path/arguments_sha256`绑定纯调用参数；图像工具只接收arguments对象。通过仅证明保存的定义与参数满足明列结构，输入资产、权限、参考职责和内容要求另核。所有必需检查完成后，把arguments.json里的同一对象原值提交当前工具，不现场加字段或替换ratio。输入、参数或定义改变须保存新版本并完成受影响检查，旧报告不能绑定新调用。

成功生成时保工具自动输出的真实元数据；不手写冒充。说明声称JPEG而实际文件为PNG时按真实解码登记，扩展名或description不代替格式测量。

本入口没有外呼、参数转换、重试或兜底。真实错误保完整报告，由调用者按本合同订正尚未受理的参数并重核后继续。

历史独立MA `sesn-20261122232622-yhbgn3xbt2`曾用当时入口完成一次检查、一条GenImage调用和回归验证：1728×2304 PNG，9项true；4:5、未声明identity_lock、ratio缺枚举仅在检查器负例中被拒绝，没有发给服务。报告SHA256为44865a9c841a3fef000f92c7661324310032e15983af1cdcbaa0d96094183076。fixtures中的v029源包保留当时接口字节，不能执行它替代当前入口；当前CLI以本文为准，当前运行证据另记。
