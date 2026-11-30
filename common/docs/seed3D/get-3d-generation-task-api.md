# 查询 3D 生成任务 API

> 来源：[https://docs.volcengine.com/docs/ark/get-3d-generation-task-api?lang=zh](https://docs.volcengine.com/docs/ark/get-3d-generation-task-api?lang=zh)
> 原文：[https://docs.volcengine.com/docs/zh/ark/get-3d-generation-task-api.md](https://docs.volcengine.com/docs/zh/ark/get-3d-generation-task-api.md)
> 本地快照由 `common/scripts/sync_seed_docs.py` 生成；正文保留官方原文，仅修正网页相对链接。

`GET https://ark.cn-beijing.volces.com/api/v3/contents/generations/tasks/{id}`

查询 3D 生成任务的状态。

> **说明**

> 仅支持查询最近 7 天的历史数据。时间计算统一采用 UTC 时间戳，返回的 7 天历史数据范围以用户实际发起查询请求的时刻为基准（精确到秒），时间戳区间为 `[T-7 天, T)`。

## 鉴权

本接口支持鉴权方式如下，详情请参见 [Base URL 及鉴权](https://ark.volcengine.com/region:cn-beijing/docs/base-url-and-authentication)。

* API Key 鉴权，请在 [API Key 管理](https://ark.volcengine.com/region:cn-beijing/apiKey) 页面，获取长效 API Key。

---

## 请求参数

### Path 参数

**id** `string` `必选`  |  任务 ID

您需要查询的 3D 生成任务的 ID

## 响应参数

**id** `string`  |  任务 ID

3D 生成任务 ID

**model** `string`  |  模型名称与版本

任务使用的模型名称和版本，格式为 `模型名称-版本`

**status** `string`  |  任务状态

任务状态，以及相关的信息：

* `queued`：排队中。

* `running`：任务运行中。

* `cancelled`：取消任务，取消状态 24h 自动删除（只支持 `queued` 状态的任务被取消）。

* `succeeded`：任务成功。

* `failed`：任务失败。

**content** `object`  |  输出内容

3D 生成任务的输出内容

**file_url** `string`  |  文件 URL

`content.file_url`

生成的 3D 文件的 URL。为保障信息安全，生成的 3D 文件会在 24 小时后被清理，请及时转存。

> **说明**

* > 模型会自动将生成的 3D 文件打包为 .zip 格式以供下载，压缩包内文件的格式与您创建任务时所指定的格式一致。

* > 推荐配置火山引擎 TOS 提供的数据订阅功能，将您的模型推理产物自动转存到自己的 TOS 桶中，便于长期备份或二次加工。详细介绍请参见 [TOS 数据订阅](https://docs.volcengine.com/docs/torch-object-storage/data-subscription?lang=zh)。

**created_at** `integer`  |  创建时间

任务创建时间的 Unix 时间戳（秒）

**error** `object`  |  错误信息

错误提示信息。任务成功时返回 `null`，任务失败时返回错误数据，错误信息具体参见 [错误处理](https://ark.volcengine.com/region:cn-beijing/docs/error-codes)

**code** `string`  |  错误码

`error.code`

**message** `string`  |  错误提示信息

`error.message`

**fileformat** `string`  |  文件格式

生成的 3D 文件格式。

**subdivisionlevel** `string`  |  多边形面数

3D 文件中多边形面的数量。

**updated_at** `integer`  |  更新时间

任务当前状态更新时间的 Unix 时间戳（秒）

**usage** `object`  |  token 用量

本次请求的 token 用量

**completion_tokens** `integer`  |  生成 3D 内容消耗的 token 数

`usage.completion_tokens`

模型生成 3D 内容消耗的 token 数量，可作为计费对账依据。

**total_tokens** `integer`  |  总 token 数

`usage.total_tokens`

本次请求消耗的总 token 数量。3D 生成模型不统计输入 token，输入 token 为 0，故 `total_tokens` = `completion_tokens`

```mixin-react
return (<ApiSample data={"{\"config\":{\"inputName\":\"Request\",\"outputName\":\"Response\",\"envItems\":[{\"label\":\"ARK_API_KEY\",\"value\":\"ARK_API_KEY\"}]},\"type\":\"multiple\",\"data\":[{\"title\":\"默认\",\"children\":[{\"title\":\"cURL\",\"debug\":{\"openDebug\":true,\"debugParams\":{\"envs\":[\"ARK_API_KEY\"],\"value\":[1]}},\"inputCode\":\"TASK_ID=\\\"your_task_id\\\"\\ncurl -X GET \\\"https://ark.cn-beijing.volces.com/api/v3/contents/generations/tasks/$TASK_ID\\\" \\\\\\n  -H \\\"Content-Type: application/json\\\" \\\\\\n  -H \\\"Authorization: Bearer $ARK_API_KEY\\\"\",\"inputLanguage\":\"bash\",\"outputCode\":\"{\\n    \\\"id\\\"：\\\"cgt-2025******-****\\\",\\n    \\\"model\\\":\\\"doubao-seed3d-2-0-260328\\\",\\n    \\\"status\\\":\\\"succeeded\\\",\\n    \\\"created_at\\\":\\\"1718049470\\\",\\n    \\\"updated_at\\\":\\\"1718049470\\\",\\n    \\\"content\\\":{\\n        \\\"file_url\\\":\\\"https://xxx\\\"，\\n     }，\\n    \\\"subdivisionlevel\\\": \\\"medium\\\",\\n    \\\"fileformat\\\": \\\"glb\\\",\\n    \\\"usage\\\":{\\n        \\\"total_tokens\\\":30000，\\n        \\\"completion_tokens\\\":30000，\\n    }\\n}\",\"outputLanguage\":\"\",\"key\":\"s4KRbthT\"},{\"title\":\"Python\",\"debug\":{\"openDebug\":true,\"debugParams\":{\"envs\":[\"ARK_API_KEY\"],\"packages\":[{\"packageName\":\"arkruntime\",\"packageVersion\":\"\"}],\"value\":[1,2]}},\"inputCode\":\"import os\\nfrom arkruntime import Ark\\n\\n\\nclient = Ark(\\n    api_key=os.environ.get(\\\"ARK_API_KEY\\\"),\\n    base_url=\\\"https://ark.cn-beijing.volces.com/api/v3\\\",\\n)\\n\\nif __name__ == \\\"__main__\\\":\\n    resp = client.content_generation.tasks.get(\\n        task_id=\\\"cgt-2025****\\\",\\n    )\\n    print(resp)\",\"inputLanguage\":\"python\",\"outputCode\":\"{\\n    \\\"id\\\"：\\\"cgt-2025******-****\\\",\\n    \\\"model\\\":\\\"doubao-seed3d-2-0-260328\\\",\\n    \\\"status\\\":\\\"succeeded\\\",\\n    \\\"created_at\\\":\\\"1718049470\\\",\\n    \\\"updated_at\\\":\\\"1718049470\\\",\\n    \\\"content\\\":{\\n        \\\"file_url\\\":\\\"https://xxx\\\"，\\n     }，\\n    \\\"subdivisionlevel\\\": \\\"medium\\\",\\n    \\\"fileformat\\\": \\\"glb\\\",\\n    \\\"usage\\\":{\\n        \\\"total_tokens\\\":30000，\\n        \\\"completion_tokens\\\":30000，\\n    }\\n}\",\"outputLanguage\":\"\",\"key\":\"h4oZA9Aq\"},{\"title\":\"Java\",\"debug\":{\"openDebug\":true,\"debugParams\":{\"envs\":[\"ARK_API_KEY\"],\"packages\":[{\"packageName\":\"com.fasterxml.jackson.core:jackson-databind\",\"packageVersion\":\"2.12.7.1\"},{\"packageName\":\"com.volcengine:ark-runtime\",\"packageVersion\":\"0.9.0\"}],\"value\":[1,2]}},\"inputCode\":\"package com.volcengine.sample;\\n\\nimport com.volcengine.ark.runtime.models.content_generation.*;\\nimport com.fasterxml.jackson.core.JsonProcessingException;\\nimport com.volcengine.ark.runtime.service.ArkService;\\nimport java.util.concurrent.TimeUnit;\\nimport okhttp3.ConnectionPool;\\nimport okhttp3.Dispatcher;\\n\\n\\npublic class Sample {\\n\\n    static String apiKey = System.getenv(\\\"ARK_API_KEY\\\");\\n\\n    static ConnectionPool connectionPool = new ConnectionPool(5, 1, TimeUnit.SECONDS);\\n    static Dispatcher dispatcher = new Dispatcher();\\n    static ArkService service =\\n            ArkService.builder()\\n                    .dispatcher(dispatcher)\\n                    .connectionPool(connectionPool)\\n                    .apiKey(apiKey)\\n                    .baseUrl(\\\"https://ark.cn-beijing.volces.com/api/v3\\\")\\n                    .build();\\n\\n    public static void main(String[] args) throws JsonProcessingException {\\n        String taskId = \\\"cgt-2025****\\\";\\n\\n        String req = taskId;\\n\\n        service.getContentGenerationTask(req).toString();\\n        System.out.println(service.getContentGenerationTask(req));\\n\\n        service.shutdownExecutor();\\n    }\\n}\",\"inputLanguage\":\"java\",\"outputCode\":\"{\\n    \\\"id\\\"：\\\"cgt-2025******-****\\\",\\n    \\\"model\\\":\\\"doubao-seed3d-2-0-260328\\\",\\n    \\\"status\\\":\\\"succeeded\\\",\\n    \\\"created_at\\\":\\\"1718049470\\\",\\n    \\\"updated_at\\\":\\\"1718049470\\\",\\n    \\\"content\\\":{\\n        \\\"file_url\\\":\\\"https://xxx\\\"，\\n     }，\\n    \\\"subdivisionlevel\\\": \\\"medium\\\",\\n    \\\"fileformat\\\": \\\"glb\\\",\\n    \\\"usage\\\":{\\n        \\\"total_tokens\\\":30000，\\n        \\\"completion_tokens\\\":30000，\\n    }\\n}\",\"outputLanguage\":\"\",\"key\":\"OmMp1LtT\"},{\"title\":\"Go\",\"debug\":{\"openDebug\":true,\"debugParams\":{\"envs\":[\"ARK_API_KEY\"],\"packages\":[{\"packageName\":\"github.com/volcengine/volcengine-go-sdk\",\"packageVersion\":\"\"}],\"value\":[1,2]}},\"inputCode\":\"package main\\n\\nimport (\\n        \\\"context\\\"\\n        \\\"fmt\\\"\\n        \\\"os\\\"\\n\\n        \\\"github.com/volcengine/ark-runtime-go/arkruntime\\\"\\n)\\n\\n\\nfunc main() {\\n        client := arkruntime.NewClientWithApiKey(\\n        os.Getenv(\\\"ARK_API_KEY\\\"),\\n        arkruntime.WithBaseUrl(\\\"https://ark.cn-beijing.volces.com/api/v3\\\"),\\n    )\\n        ctx := context.Background()\\n\\n        req := \\\"cgt-2026****\\\"\\n        resp, err := client.GetContentGenerationTask(ctx, req)\\n        if err != nil {\\n                fmt.Printf(\\\"get content generation task error: %v\\\\n\\\", err)\\n                return\\n        }\\n        fmt.Printf(\\\"%+v\\\\n\\\", resp)\\n}\",\"inputLanguage\":\"go\",\"outputCode\":\"{\\n    \\\"id\\\"：\\\"cgt-2025******-****\\\",\\n    \\\"model\\\":\\\"doubao-seed3d-2-0-260328\\\",\\n    \\\"status\\\":\\\"succeeded\\\",\\n    \\\"created_at\\\":\\\"1718049470\\\",\\n    \\\"updated_at\\\":\\\"1718049470\\\",\\n    \\\"content\\\":{\\n        \\\"file_url\\\":\\\"https://xxx\\\"，\\n     }，\\n    \\\"subdivisionlevel\\\": \\\"medium\\\",\\n    \\\"fileformat\\\": \\\"glb\\\",\\n    \\\"usage\\\":{\\n        \\\"total_tokens\\\":30000，\\n        \\\"completion_tokens\\\":30000，\\n    }\\n}\",\"outputLanguage\":\"\",\"key\":\"SRhe4cU5\"}],\"key\":\"bvy8ls0b\"}]}"} />);
```
