#!/usr/bin/env bash
# setup.sh — 创建 .venv 并安装 HarvestText 依赖（macOS / Linux / Git Bash）
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
venv="$root/.venv"
py="$venv/bin/python"

if [ ! -x "$py" ]; then
  echo "[1/3] 创建虚拟环境 .venv ..."
  python3 -m venv "$venv"
else
  echo "[1/3] .venv 已存在，跳过创建"
fi

echo "[2/3] 升级 pip ..."
"$py" -m pip install --upgrade pip

echo "[3/3] 安装依赖 (harvesttext)..."
"$py" -m pip install -r "$root/requirements.txt"

echo ""
echo "完成。验证安装："
echo "  .venv/bin/python scripts/ht.py demo"
