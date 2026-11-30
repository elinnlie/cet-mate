#!/usr/bin/env bash
# CET Mate 一键启动（macOS / Linux）
# 首次运行会自动装依赖、构建前端、生成密钥，然后打开浏览器。
set -e
cd "$(dirname "$0")"

if ! command -v python3 >/dev/null 2>&1; then
  echo "没找到 python3，请先安装 Python 3.10 或更高版本：https://www.python.org/downloads/"
  exit 1
fi
if ! command -v node >/dev/null 2>&1; then
  echo "没找到 node，请先安装 Node.js 18 或更高版本：https://nodejs.org/"
  exit 1
fi

if [ ! -d .venv ]; then
  echo "[1/4] 创建 Python 虚拟环境…"
  python3 -m venv .venv
fi

echo "[2/4] 安装后端依赖…"
.venv/bin/pip install -q --disable-pip-version-check -r backend/requirements.txt

if [ ! -d node_modules ]; then
  echo "[3/4] 安装前端依赖…"
  npm install --silent
fi

echo "[4/4] 构建前端…"
npm run build --silent

if [ ! -f backend/.env ]; then
  KEY=$(.venv/bin/python -c "import secrets; print(secrets.token_hex(32))")
  printf 'APP_ENV=prod\nSECRET_KEY=%s\n' "$KEY" > backend/.env
  echo "已生成 backend/.env（随机 SECRET_KEY）"
fi

echo
echo "启动中：http://127.0.0.1:8000"
echo "关闭这个窗口或按 Ctrl+C 即可停止。"
echo

(
  sleep 3
  if command -v open >/dev/null 2>&1; then
    open http://127.0.0.1:8000
  elif command -v xdg-open >/dev/null 2>&1; then
    xdg-open http://127.0.0.1:8000
  fi
) &

cd backend
exec ../.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
