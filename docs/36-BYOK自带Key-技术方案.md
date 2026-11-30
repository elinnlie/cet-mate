# BYOK：用户自带 AI Key

## 目标

把 AI 调用成本从站长转移到用户自己：每个用户在「设置」里填自己的 DeepSeek Key，请求时带在头上；服务端**不保存、不缓存、不写入任何日志**。没填 Key 的用户，所有需要 AI 的功能都不能用。

## 涉及文件

| 文件 | 作用 |
| --- | --- |
| `backend/app/ai.py` | `get_client(api_key)` 按请求造客户端；`has_key()`；缺 Key 抛 `MissingAIKey` |
| `backend/app/deps.py` | `require_ai_key` 依赖，从 `X-AI-Key` 头取 Key，缺失返回 428 |
| `backend/app/writing_ai.py` | 三个函数加 `api_key` 形参 |
| `backend/app/services/*.py` | conversation / question / vocabulary / writing_practice 共 11 个函数加 Key 透传 |
| `backend/app/routers/*.py` | 8 个 AI 接口挂 `Depends(require_ai_key)` |
| `backend/generate_translations.py` | 离线脚本从环境变量取 Key |
| `src/api/aiKey.ts` | Key 读写、`aiHeader()`、`ensureAiKey()`（缺 Key 时派发打开设置事件） |
| `src/api/{chat,question,writing,vocabulary}.ts` | AI 请求头展开 `...aiHeader()` |
| `src/components/SettingsDialog.tsx` | 设置弹窗：填写 / 清除 Key |
| `src/components/AppShell.tsx` | 侧栏加「设置」按钮，监听 `cetmate:open-settings` |
| `App.tsx`、`WritingPage`、`QuizPage`、`StudyPage`、`ListeningPage`、`CurrentQuestionCard` | 7 个 AI 入口前置 `ensureAiKey()` |

## 哪些功能需要 Key

| 功能 | 接口 |
| --- | --- |
| AI 学习助手（含流式） | `POST /api/conversations/{id}/messages`、`/messages/stream` |
| 题目解析 | `POST /api/questions/{id}/explanation` |
| 文章翻译（含流式） | `POST /api/materials/{id}/translation`、`/translation/stream` |
| 单词阅读材料（含流式） | `POST /api/vocabulary/articles/generate`、`/generate/stream` |
| 写作/翻译批改（含流式） | `POST /api/writing/grade`、`/grade/stream` |
| 拍照/手写识别 | `POST /api/writing/recognize` |

不需要 Key 的：背单词、做题判分、听力播放、学习计划、反馈、书架——这些不调模型。

## 请求链路

```
用户点「AI 学习助手」发送
  → ensureAiKey() 检查 localStorage
      ├─ 没有 → 派发 cetmate:open-settings 事件 → AppShell 弹出设置框 → 中止
      └─ 有   → fetch，headers 带 X-AI-Key: sk-xxx
          → require_ai_key 依赖校验（缺失 428）
          → service 层逐层透传 api_key
          → ai.get_client(api_key) 造临时 OpenAI 客户端
          → 调 DeepSeek，流式 chunk 原样返回
```

## 关键设计决策

1. **显式传参，不用 contextvar**：本来可以在中间件里把 Key 塞进 `ContextVar`，省掉改 11 个函数签名。但所有 AI 接口都是 `StreamingResponse`，生成器在中间件返回**之后**才被迭代，那时 `ContextVar` 已经被重置，流式接口会拿不到 Key。改成一路透传参数最笨但最可靠。
2. **服务端一个 Key 也不留**：`get_client` 只认请求里带的 Key，不读环境变量，也不缓存客户端对象。这样"服务器不保存你的 Key"是字面属实的，不是话术。
3. **428 而不是 401/400**：`428 Precondition Required` 语义就是"先满足前置条件再请求"，和"先去设置里填 Key"完全对应；401 会和登录态混淆。
4. **前端预检 + 后端强校验**：前端 `ensureAiKey()` 只是体验（直接弹设置框，不让用户白等一个报错）；真正拦人的是后端依赖。改前端 JS 绕不过去。
5. **离线脚本单独走环境变量**：`generate_translations.py` 这类批量任务是站长自己跑的，不属于用户请求，仍从 `DEEPSEEK_API_KEY` 读。所以 `.env.example` 里这个变量保留，但注释写明"仅离线脚本使用"。
6. **Key 存 localStorage 而不是数据库**：换设备要重填，但换来的是"服务端零持有"。对一个学生项目，隐私干净比少填一次更重要。

## 实测结论

后端（`uvicorn` + curl）：

| 场景 | 结果 |
| --- | --- |
| 不带 `X-AI-Key` 调对话流 | 428 `请先在设置里填写你的 AI Key` |
| 不带 Key 调题目解析 | 428 同上 |
| 不带 Key 调写作批改 | 428 同上 |
| 带一个假 Key 调批改 | 不再是 428，而是 502 + `Authentication Fails, Your api key: ****test is invalid` |

最后一条是关键：它证明 Key 真的被透传到 DeepSeek 了，而不是被服务端拦下。前端 `npm run build` + `tsc --noEmit` 均通过。

## 常见坑 / 面试可讲的点

- **`StreamingResponse` 和请求上下文是两段生命周期**：中间件里设的状态（`ContextVar`、`request.state`）在生成器开始迭代时可能已经失效。凡是流式接口要用的数据，都得在进生成器之前捕获成闭包变量或显式传参。
- **"不保存 Key"要能自证**：不落库、不写日志、不缓存客户端对象，三件事都做到，才敢在界面上写"不会上传到服务器"。只要有一处缓存了 client 实例，这句话就不成立。
- **降级路径要显式设计**：BYOK 的代价是"没配 Key 就完全用不了 AI"。所以必须在用户点下去的那一刻就把他引到设置页，而不是让他等一个 428 的报错——同一个问题，体验差一个数量级。
- **成本和责任一起转移**：BYOK 不只是省钱，也把"Key 泄露"的责任交给了用户自己（存他的浏览器里）。这比"站长统一保管所有人的 Key"风险低得多。
