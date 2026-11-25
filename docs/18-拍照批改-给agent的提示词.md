# 任务：写作与翻译「拍照上传 + AI 批改」模块

把当前占位的写作翻译页做成可用模块：用户上传手写作答的照片 → AI 识别成文字 → 用户确认原文 → AI 按四级评分标准批改/翻译 → 结构化保存，可回看历史。

---

## 一、项目背景（先看懂再动手）

- 路径：`/Users/lijiayue/WorkBuddy/2026-11-21-14-46-15`
- 前端：Vite + React 18 + TypeScript，单页 + view state 切换，`src/App.tsx` 里 `view === 'writing'` 分支目前是 `<PlaceholderPage .../>`（约 177 行）。
- 后端：FastAPI + SQLAlchemy + SQLite，`backend/app` 分四层：`schemas / repositories / services / routers`，入口 `main.py` 里 `include_router` 注册。
- 鉴权：所有接口 `Depends(get_current_user)`，JWT。
- AI：已有 `backend/app/ai.py`，用 OpenAI 兼容客户端连 DeepSeek（`deepseek-flash` 模型），`ask_ai(question: str) -> str` 是现有唯一封装。
- 样式：`src/index.css` 单文件，CSS 变量色板（Anthropic 风：米白 #faf9f5 / 炭黑 #141413 / 橙 #d97757），Poppins 标题 + Lora 正文。
- demo 账号：`demo@cet.com / 123456`。
- 参考现有模块的写法再动手：`backend/app/routers/study_plan.py`、`services/study_plan.py`、`schemas/study_plan.py`、`models/study_plan.py` 是最新的完整 CRUD 样板。

## 二、你要做的范围（文件边界）

**你只碰这些新文件 + 指定的两个接入点，其他一律不要动：**

新建：
- `backend/app/models/writing_practice.py`（新表）
- `backend/app/schemas/writing_practice.py`
- `backend/app/repositories/writing_practice.py`
- `backend/app/services/writing_practice.py`
- `backend/app/routers/writing_practice.py`
- `backend/migrations/versions/<自动生成>_writing_practices.py`（alembic 迁移）
- `src/api/writing.ts`
- `src/components/WritingPage.tsx`
- `docs/19-写作翻译拍照批改-技术方案.md`（交付文档，见第五节）

只允许修改这两个已有文件（只加必要的接入代码，别重构）：
- `backend/app/main.py`：注册新 router（一行 import + 一行 include_router）
- `src/App.tsx`：把 `view === 'writing'` 分支的 `<PlaceholderPage>` 换成 `<WritingPage />`

**绝对不要碰**：`src/components/ListeningPage.tsx`、`src/data/listeningMarks.ts`、`src/api/audio.ts`、`backend/app/routers/audio.py`、`backend/probe_listening_marks.py`、`backend/import_listening.py`、`backend/extract_listening.py`、`backend/data/exam/**`、`src/index.css`、`vite.config.ts`、任何 migration 以外的已有迁移。这些是另一条线正在改的，碰了会冲突。
（`src/index.css` 确需加样式时：把新样式单独追加到文件末尾，不要改动已有规则。）

## 三、功能与接口要求

### 1. 数据模型 `writing_practices` 表
字段至少：`id`、`user_id`（FK users）、`kind`（写作/翻译）、`prompt`（题目原文）、`recognized_text`（AI 识别出的手写原文）、`image_path`（可选，见下）、`result_json`（AI 批改结果，Text 存 JSON）、`score`（可空，便于列表排序）、`created_at`。按用户隔离。

### 2. 后端接口（前缀 `/api/writing`）
- `POST /api/writing/recognize`：入参 base64 图片（或 multipart 文件，二选一，你定但写清楚）。调 DeepSeek 图片输入，把照片里的英文手写内容识别成纯文本返回。**只返回识别文本，不写库**。
- `POST /api/writing/grade`：入参 `{kind, prompt, recognized_text}`。调 DeepSeek 按四级标准批改（写作看结构/语法/词汇/立意，翻译看准确度/通顺度），**强制输出结构化 JSON**：维度评分、总分、逐句问题与修改建议、润色后的参考版本。解析成 dict 存入 `result_json`，返回给前端。
- `POST /api/writing`：保存一次练习（把上面两步的结果落库）。
- `GET /api/writing`：当前用户的历史列表（按时间倒序）。
- `GET /api/writing/{id}`：单次详情。

### 3. AI 图片输入怎么调
`backend/app/ai.py` 的 `ask_ai` 只接受字符串，不够用。你在新模块里另写一个函数调用同一个 `client`，用 `chat.completions.create`，`messages` 里放多模态 content：
```python
{"role": "user", "content": [
    {"type": "text", "text": "请原样识别照片里的英文手写内容，只输出文字，不要解释。"},
    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
]}
```
DeepSeek 的模型走 OpenAI 兼容接口；如果当前 `deepseek-flash` 不支持图片，改用支持视觉的 deepseek 模型并在文档里注明你实际用的模型名。**不要假设，实际调一次验证**（可以用一张纯色/带字母的小测试图）。

### 4. 前端 `WritingPage.tsx`
- 顶部两个模式切换：写作 / 翻译；一个题目输入框或下拉（翻译可给 1-2 道四级真题示例题）。
- 拍照/上传控件：支持 `input type=file accept=image/*` 与手机拍照（`capture="environment"`）。
- **两步确认**：识别出来后先把 `recognized_text` 显示在一个可编辑文本框里让用户改（手写识别会错），用户确认后才点"提交批改"。这是硬要求，不能跳过。
- 批改结果区：分维度评分 + 问题列表 + 润色参考，用现有 CSS 变量配色，不要引入颜色库、不要用 `::before` 伪元素做装饰（用户明确否掉过）。
- 历史列表：可点开回看。
- 样式只追加到 `src/index.css` 末尾，类名统一 `writing-` 前缀，避免和已有类冲突。

### 5. 图片存储策略
**默认只存识别后的文本，不存原图**（省空间、降隐私风险）。`image_path` 字段先留着但写入 None；文档里说明这个取舍，以及将来若要存图该放哪（不要现在就建目录/写代码）。

### 6. 成本与滥用
接口都走 `Depends(get_current_user)`。识别/批改接口加个简单限流（内存计数或按用户一天 N 次即可，不要引入 Redis）。

## 四、验收标准（做完自己跑一遍）

1. `backend` 下用 `/Users/lijiayue/.workbuddy/binaries/python/envs/default/bin/python` 跑迁移；注意这个 venv 已装 sqlalchemy/fastapi，托管裸 python3 没装依赖。
2. 启动后端：`cd backend && uvicorn app.main:app --port 8000`（用托管后台任务启动，别用 nohup——nohup 起的进程和前端代理网络不通）。
3. 前端 `cd 项目根 && npx tsc --noEmit` 必须过。
4. 实测一次完整链路：上传一张图 → 识别文本返回 → 用户确认 → 批改 JSON 返回 → 保存 → 历史列表能看到。AI 调用失败要有可读错误提示，不能白屏。
5. 后端服务已在 8000 端口跑着；修改 `main.py` 后需要重启才生效。

## 五、交付文档要求

写 `docs/19-写作翻译拍照批改-技术方案.md`，简洁平实，包含：模块目标、涉及文件、数据/请求链路、关键设计决策及取舍（尤其"两步确认""只存文本不存图""用哪个视觉模型"）、实测结论（贴关键返回）、可讲的面试点。不要过度工程化。

## 六、约束提醒

- 少注释或无注释。
- 每步用最简单易懂的解法，不要过度设计。
- 技术上有取舍或风险（比如用哪个模型、图片要不要存、限流阈值）先讲清楚再定，不要自己闷头拍板——如果不确定，把选项列出来让用户选。
- 不要截图给用户，用户自己会看页面。
- 做完用中文简要汇报改了哪些文件、实测结果、遗留问题。
