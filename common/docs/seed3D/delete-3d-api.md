# 取消或删除 3D 生成任务

> 来源：[https://docs.volcengine.com/docs/ark/delete-3d-api?lang=zh](https://docs.volcengine.com/docs/ark/delete-3d-api?lang=zh)
> 原文：[https://docs.volcengine.com/docs/zh/ark/delete-3d-api.md](https://docs.volcengine.com/docs/zh/ark/delete-3d-api.md)
> 本地快照由 `common/scripts/sync_seed_docs.py` 生成；正文保留官方原文，仅修正网页相对链接。

`DELETE https://ark.cn-beijing.volces.com/api/v3/contents/generations/tasks/{id}`

取消排队中的 3D 生成任务，或者删除 3D 生成任务记录。

## 鉴权

本接口支持鉴权方式如下，详情请参见 [Base URL 及鉴权](https://ark.volcengine.com/region:cn-beijing/docs/82379/1298459?lang=zh)。

* API Key 鉴权，请在 [API Key 管理](https://ark.volcengine.com/region:cn-beijing/apiKey) 页面，获取长效 API Key。

---

## 请求参数

### Path 参数

**id** `string` `必选`  |  任务 ID

需要取消或者删除的 3D 生成任务 ID。

任务状态不同，调用 `DELETE` 接口，执行的操作有所不同，具体说明如下：

|当前任务状态 |是否支持 DELETE 操作 |操作含义 |DELETE 操作后任务状态 |
|---|---|---|---|
|`queued` |是 |任务取消排队，任务状态被变更为 `cancelled` |`cancelled` |
|`running` |否 |— |— |
|`succeeded` |是 |删除 3D 生成任务记录，后续将不支持查询 |— |
|`failed` |是 |删除 3D 生成任务记录，后续将不支持查询 |— |
|`cancelled` |否 |— |— |
|`expired` |是 |删除 3D 生成任务记录，后续将不支持查询 |— |

## 响应参数

本接口无特有的返回参数，成功时 HTTP 状态码为 `200`，返回结构中 `Result` 为空对象 `{}`。

```mixin-react
return (<ApiSample data={"{\"config\":{\"inputName\":\"Request\",\"outputName\":\"Response\",\"envItems\":[{\"label\":\"ARK_API_KEY\",\"value\":\"ARK_API_KEY\"}]},\"type\":\"multiple\",\"data\":[{\"title\":\"默认\",\"children\":[{\"title\":\"cURL\",\"debug\":{\"openDebug\":true,\"debugParams\":{\"envs\":[\"ARK_API_KEY\"],\"value\":[1]}},\"inputCode\":\"TASK_ID=\\\"your_task_id\\\"\\ncurl -X DELETE \\\"https://ark.cn-beijing.volces.com/api/v3/contents/generations/tasks/$TASK_ID\\\" \\\\\\n  -H \\\"Content-Type: application/json\\\" \\\\\\n  -H \\\"Authorization: Bearer $ARK_API_KEY\\\"\",\"inputLanguage\":\"bash\",\"outputCode\":\"{}\",\"outputLanguage\":\"\",\"key\":\"jF1XfR4d\"},{\"title\":\"Python\",\"debug\":{\"openDebug\":true,\"debugParams\":{\"envs\":[\"ARK_API_KEY\"],\"packages\":[{\"packageName\":\"arkruntime\",\"packageVersion\":\"\"}],\"value\":[1,2]}},\"inputCode\":\"import os\\n\\nfrom arkruntime import Ark\\n\\n\\nclient = Ark(\\n    api_key=os.environ.get(\\\"ARK_API_KEY\\\"),\\n    base_url=\\\"https://ark.cn-beijing.volces.com/api/v3\\\",\\n)\\n\\nif __name__ == \\\"__main__\\\":\\n    try:\\n        client.content_generation.tasks.delete(\\n            # 替换为您要删除/取消的生成任务的 ID\\n            task_id=\\\"cgt-2025****\\\",\\n        )\\n    except Exception as e:\\n        print(f\\\"failed to delete task: {e}\\\")\",\"inputLanguage\":\"python\",\"outputCode\":\"{}\",\"outputLanguage\":\"\",\"key\":\"jvLfQPJF\"},{\"title\":\"Java\",\"debug\":{\"openDebug\":true,\"debugParams\":{\"envs\":[\"ARK_API_KEY\"],\"packages\":[{\"packageName\":\"com.fasterxml.jackson.core:jackson-core\",\"packageVersion\":\"2.21.3\"},{\"packageName\":\"com.volcengine:ark-runtime\",\"packageVersion\":\"0.6.0\"}],\"value\":[1,2]}},\"inputCode\":\"package com.volcengine.sample;\\n\\nimport com.volcengine.ark.runtime.models.content_generation.*;\\nimport com.fasterxml.jackson.core.JsonProcessingException;\\nimport com.volcengine.ark.runtime.service.ArkService;\\nimport java.util.concurrent.TimeUnit;\\nimport okhttp3.ConnectionPool;\\nimport okhttp3.Dispatcher;\\n\\npublic class Sample {\\n\\n    static String apiKey = System.getenv(\\\"ARK_API_KEY\\\");\\n\\n    static ConnectionPool connectionPool = new ConnectionPool(5, 1, TimeUnit.SECONDS);\\n    static Dispatcher dispatcher = new Dispatcher();\\n    static ArkService service =\\n            ArkService.builder()\\n                    .dispatcher(dispatcher)\\n                    .connectionPool(connectionPool)\\n                    .apiKey(apiKey)\\n                    .baseUrl(\\\"https://ark.cn-beijing.volces.com/api/v3\\\")\\n                    .build();\\n\\n    public static void main(String[] args) throws JsonProcessingException {\\n\\n        String req =\\n                \\\"cgt-2025****\\\";\\n\\n        service.deleteContentGenerationTask(req);\\n\\n        service.shutdownExecutor();\\n    }\\n}\",\"inputLanguage\":\"java\",\"outputCode\":\"{}\",\"outputLanguage\":\"\",\"key\":\"LB3EdPKH\"},{\"title\":\"Go\",\"debug\":{\"openDebug\":true,\"debugParams\":{\"envs\":[\"ARK_API_KEY\"],\"packages\":[{\"packageName\":\"github.com/volcengine/ark-runtime-go\",\"packageVersion\":\"v0.6.0\"}],\"value\":[1,2]}},\"inputCode\":\"package main\\n\\nimport (\\n        \\\"context\\\"\\n        \\\"fmt\\\"\\n        \\\"os\\\"\\n\\n        \\\"github.com/volcengine/ark-runtime-go/arkruntime\\\"\\n)\\n\\n\\nfunc main() {\\n        client := arkruntime.NewClientWithApiKey(\\n        os.Getenv(\\\"ARK_API_KEY\\\"),\\n        arkruntime.WithBaseUrl(\\\"https://ark.cn-beijing.volces.com/api/v3\\\"),\\n    )\\n        ctx := context.Background()\\n\\n        req := \\\"cgt-2025****\\\"\\n        err := client.DeleteContentGenerationTask(ctx, req)\\n        if err != nil {\\n                fmt.Printf(\\\"delete content generation task error: %v\\\\n\\\", err)\\n                return\\n        }\\n}\",\"inputLanguage\":\"go\",\"outputCode\":\"{}\",\"outputLanguage\":\"\",\"key\":\"sOM4CugH\"}],\"key\":\"XaqVepsK\"}]}"} />);
```
