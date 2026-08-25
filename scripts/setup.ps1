# setup.ps1 — 创建 .venv 并安装 HarvestText 依赖（Windows）
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$venv = Join-Path $root ".venv"
$py = Join-Path $venv "Scripts\python.exe"

if (-not (Test-Path $py)) {
    Write-Host "[1/3] 创建虚拟环境 .venv ..."
    python -m venv $venv
} else {
    Write-Host "[1/3] .venv 已存在，跳过创建"
}

Write-Host "[2/3] 升级 pip ..."
& $py -m pip install --upgrade pip

Write-Host "[3/3] 安装依赖 (harvesttext)..."
& $py -m pip install -r (Join-Path $root "requirements.txt")

Write-Host ""
Write-Host "完成。验证安装："
Write-Host "  .venv\Scripts\python scripts\ht.py demo"
