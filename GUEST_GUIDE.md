# CET Mate 上手指南

四六级备考工作台，自带题库、听力音频、原卷 PDF，克隆下来就能用。

## 一、拿到项目

```bash
git clone <仓库地址>
cd cet-mate
```

仓库里已经包含 `data/cet_mate.db`（5142 道题、96 套卷、5089 词，不含任何用户数据）、听力音频和原卷 PDF，不用自己导入。

## 二、本地体验（最简单）

前提：装了 Python 3.10+ 和 Node.js 18+。

```bash
# 后端
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                 # 填一个随机 SECRET_KEY
alembic upgrade head
uvicorn app.main:app --reload --port 8000

# 前端（另开一个终端）
npm install
npm run dev        # http://localhost:5173
```

macOS / Windows 也可以直接双击 `start.command` / `start.bat` 一键启动。

## 三、部署到服务器（给别人用）

1. 准备一台装了 Docker 的服务器，可选一个域名。
2. 克隆项目，填配置：
   ```bash
   cp backend/.env.example backend/.env
   # 编辑 backend/.env：SECRET_KEY 填 64 位随机串，设置 INVITE_CODES 和 MAX_USERS
   ```
   生成密钥：`python -c "import secrets;print(secrets.token_hex(32))"`
3. 启动：`docker compose up -d`，等 `docker compose ps` 显示 healthy。
4. HTTPS：域名 A 记录指向服务器，把 `Caddyfile` 第一行的 `cet.example.com` 换成你的域名，放通 80/443，启动 Caddy，证书自动申请。
5. 打开 `https://你的域名/healthz` 返回 `{"ok":true}` 即成功。

## 四、第一次使用

1. 注册（配了邀请码就需要）。
2. 左下角**设置**填自己的 DeepSeek Key（platform.deepseek.com 创建，几块钱能用很久）。Key 只存在浏览器，服务端不保存。
3. 不填 Key 也能用：做题、判分、听力、背单词、统计都正常；AI 助手、解析、写作批改会先弹设置框。

## 五、数据备份

服务器每天定时备份 SQLite：

```bash
0 4 * * * cd /srv/cet-mate/backend && python scripts/backup_db.py >> /var/log/cet-backup.log 2>&1
```

备份文件记得同步到服务器之外的地方。用户也能在**设置 → 导出我的数据**下载自己的完整记录。

## 六、注意事项

- 真题原卷 PDF 和听力音频版权归原权利方所有，**仅供个人学习，请勿二次分发或商用**。
- 代码以 MIT 许可开源。
