# CET Mate

四六级备考工作台：刷真题、练听力、背单词、写作拍照批改、AI 答疑，一套能自己部署的全栈应用。

![status](https://img.shields.io/badge/tests-19%20passed-brightgreen) ![license](https://img.shields.io/badge/license-MIT-blue)

## 功能

- **真题练习**：96 套真题（CET4 46 套 / CET6 50 套），共 5142 道题、5002 条解析。书架式选卷，仔细阅读自动判分，选词填空与长篇阅读按词库/段落作答，错题本，可对照原卷 PDF。
- **听力训练**：HTTP Range 流式加载音频，按题组时间戳一键跳转，边听边做 1–25 题。
- **写作翻译**：拍照或手写 → AI 识别 → 按评分标准批改（分维度打分、逐句修改、润色参考）→ 历史回看。
- **单词学习**：真题词频词库、按级选词书、每日背诵、AI 生成短文串记。
- **AI 学习助手**：流式对话，可带入具体题目上下文。
- **学习总览 / 学习计划**：做题与正确率统计、个性化每日任务。

## 技术栈

- 前端：Vite 7 + React 18 + TypeScript（严格模式），单页 + 视图状态切换
- 后端：FastAPI + SQLAlchemy 2 + Alembic + SQLite，`schemas / repositories / services / routers` 分层
- AI：DeepSeek（OpenAI 兼容协议），**用户自带 Key（BYOK）**
- 部署：Docker 多阶段构建 + Caddy 自动 HTTPS，单端口同源托管前端

## 快速开始

### 一键启动（推荐）

**macOS / Linux**：双击 `start.command`（或在终端执行 `./start.command`）

**Windows**：双击 `start.bat`

脚本会自动建虚拟环境、装依赖、构建前端、生成随机 `SECRET_KEY`，然后打开 `http://127.0.0.1:8000`。首次运行会慢几分钟。

前提：已装 Python 3.10+ 和 Node.js 18+。

### 手动启动

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                 # 至少填 SECRET_KEY
alembic upgrade head                                 # 建表
uvicorn app.main:app --reload --port 8000
```

```bash
npm install
npm run dev        # http://localhost:5173，/api 代理到 8000
```

### 第一次使用

1. 登录页注册（没配邀请码就是开放注册）
2. 点左下角**设置**，填自己的 DeepSeek Key（在 platform.deepseek.com 创建，几块钱够用很久）
3. 选级别、开始做题

**没填 Key 也能用**：题库、做题、判分、听力、背单词、统计全部正常；AI 助手、题目解析、写作批改、生成短文这些需要模型的入口会先弹出设置框。

## 部署到服务器

单端口同源部署，不需要 CORS：

```bash
cp backend/.env.example backend/.env             # 填 SECRET_KEY / INVITE_CODES / MAX_USERS
docker compose up -d
```

仓库已自带 `data/cet_mate.db`（干净题库，无任何用户数据）、原卷 PDF 与听力音频，clone 下来即可用，无需手动导入。

上线要点：`SECRET_KEY` 用 64 位随机串（`python -c "import secrets;print(secrets.token_hex(32))"`），配好 `INVITE_CODES` 和 `MAX_USERS`；域名 A 记录指向服务器，把 `Caddyfile` 第一行换成你的域名，放通 80/443，Caddy 自动申请 HTTPS 证书。最简上手见 [GUEST_GUIDE.md](GUEST_GUIDE.md)。

## 配置

全部通过 `backend/.env` 或环境变量，均有默认值：

| 变量 | 作用 | 默认 |
|---|---|---|
| `APP_ENV` | `prod` 时校验密钥、托管前端、下发 CSP | `dev` |
| `SECRET_KEY` | JWT 签名密钥，`prod` 下缺失或短于 32 位直接拒绝启动 | 无 |
| `TOKEN_EXPIRE_MINUTES` | 登录有效期（分钟） | `10080`（7 天） |
| `DATABASE_URL` | SQLite 路径，生产请用绝对路径 | `sqlite:///./cet_mate.db` |
| `INVITE_CODES` | 逗号分隔的邀请码，留空则开放注册 | 空 |
| `MAX_USERS` | 注册人数上限，`0` 表示不限制 | `0` |
| `ADMIN_EMAILS` | 管理员邮箱，可查看反馈后台 | 空 |
| `CORS_ORIGINS` | 前后端分离时才需要 | 空 |

AI Key **不在服务端配置**：每个用户在自己的浏览器里填，请求时通过 `X-AI-Key` 头透传，服务端不落盘。离线脚本 `generate_translations.py` 除外，它从 `DEEPSEEK_API_KEY` 取。

## 数据与备份

用户数据都在 SQLite 单文件里。定期备份：

```bash
cd backend && python scripts/backup_db.py --keep 14
```

加到 crontab 每天跑一次：

```
0 4 * * * cd /srv/cet-mate/backend && python scripts/backup_db.py >> /var/log/cet-backup.log 2>&1
```

用户自己也能在**设置 → 导出我的数据**里下载完整 JSON（错题、计划、写作记录、生词本），换设备或服务关停都不丢。

## 测试

```bash
cd backend && pip install -r requirements-dev.txt && python -m pytest tests -q
npx tsc --noEmit && npm run build
```

GitHub Actions 在每次 push 和 PR 时自动跑这三条。

## 资料来源与版权

- 真题题目与原卷 PDF 整理自 [0609x/CET46-Resources](https://github.com/0609x/CET46-Resources)
- 答案与解析校对参考 [ShepiTT/CET_practice_questions](https://github.com/ShepiTT/CET_practice_questions)（Apache-2.0）
- 词库来自 [exam-data/CETVocabulary](https://github.com/exam-data/CETVocabulary)（CC BY-NC-SA 4.0）
- 高频词筛选参考 [skywind3000/ECDICT](https://github.com/skywind3000/ECDICT)（MIT）

**代码**以 MIT 许可开源，见 [LICENSE](LICENSE)。

**真题题目、原卷 PDF 与听力音频的版权不属于本项目**，归教育部教育考试院及相关权利方所有。仓库内含题干文本、原卷 PDF 与听力音频，**仅供个人学习，请勿二次分发或商用**；如涉侵权请联系删除。

## 重建题库（可选）

仓库已自带清理过用户数据的 `data/cet_mate.db`，一般无需重建。若要从头导入，在 `backend` 下按顺序运行 `import_*.py` 系列脚本，前置数据（原卷 PDF、`ref/cet4_v2.db`、`audio/*.mp3`）的放置位置见各脚本头部注释。
