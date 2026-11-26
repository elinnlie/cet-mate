# CET Mate

大学英语四级备考练习平台（个人学习项目）：真题练习、听力训练、写作拍照批改、学习数据概览，一套本地可跑通的全栈应用。

## 功能

- **真题练习**：2024–2025 共 12 套四级真题，书架式选卷；仔细阅读（46–55）结构化做题自动判分，选词填空与长篇阅读匹配（26–45）按词库/段落作答；错题本；部分卷可对照原卷 PDF。
- **听力训练**：4 个考次听力音频（HTTP Range 流式加载），按题组时间戳一键跳转，边听边做 1–25 题。
- **写作翻译**：拍照上传 → DeepSeek 识别手写内容 → 确认原文 → AI 按四级评分标准批改（分维度打分、逐句修改建议、润色参考）→ 历史回看。
- **单词学习**：真题词频词库，标记生词。
- **学习总览 / 学习计划**：做题与正确率统计，个性化学习计划。

## 技术栈

- 前端：Vite + React 18 + TypeScript
- 后端：FastAPI + SQLAlchemy 2 + Alembic + SQLite（schemas / repositories / services / routers 分层）
- AI：DeepSeek API（`deepseek-chat`）
- 模块设计文档见 [docs/](docs/)

## 快速开始

### 后端（Python 3.10+）

```bash
cd backend
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env      # 填 SECRET_KEY；需要 AI 功能再填 DEEPSEEK_API_KEY
alembic upgrade head      # 建表
uvicorn app.main:app --reload --port 8000
```

### 前端

```bash
npm install
npm run dev               # http://localhost:5173，/api 代理到 8000
```

首次启动在登录页注册任意邮箱即可使用。

### 重建题库（可选）

数据库文件不随仓库分发。需要重建题库时，在 `backend` 下按顺序运行：

```bash
python import_reading.py          # 建 12 套卷 + 导入 46–55 仔细阅读
python import_listening.py        # 导入 1–25 听力题
python import_stubs.py            # 26–45 占位题（依赖参考答案库，见下）
python import_cloze_matching.py   # 26–45 结构化词库/段落
python import_explanations.py     # 2316 条真题解析（从 data/explanations.json）
```

`import_stubs.py` 依赖参考答案库 `data/exam/ref/cet4_v2.db`（约 10MB，不入库），可从
[ShepiTT/CET_practice_questions](https://github.com/ShepiTT/CET_practice_questions)
下载后放到该路径。听力音频放 `data/exam/audio/*.mp3`（不入库），文件名映射见
`audio/mapping.json`，时间戳配置见 `audio/marks.json`。

## 资料来源与版权

- 真题题目与原卷 PDF 整理自 [0609x/CET46-Resources](https://github.com/0609x/CET46-Resources)
- 答案与真题解析校对参考 [ShepiTT/CET_practice_questions](https://github.com/ShepiTT/CET_practice_questions)（Apache-2.0），解析经整理后存于 `data/explanations.json` 随仓库分发
- 词库数据来自 [exam-data/CETVocabulary](https://github.com/exam-data/CETVocabulary)（CC BY-NC-SA 4.0），基于四六级考试大纲 5278 词与真题语料词频，本项目使用其智能重排版
- 高频词筛选参考 [skywind3000/ECDICT](https://github.com/skywind3000/ECDICT)（MIT）的 `zk`/`gk` 标签，仅提取中学基础词列表用于过滤，原始词库不随仓库分发
- 听力音频来源同上（因体积与版权未随仓库分发）

CET 真题版权归教育部教育考试院及相关权利方所有，本项目仅作个人学习与技术展示用途，不提供商业使用；如涉侵权请联系删除。
