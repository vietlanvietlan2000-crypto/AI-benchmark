# Build "AI Bench Client.exe" (app for client machines). Output: client\dist\
# Usage:  powershell -ExecutionPolicy Bypass -File client\build.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$env:UV_HTTP_TIMEOUT = "300"

Write-Host "[1/2] Preparing build environment (uv sync)..."
uv sync
if ($LASTEXITCODE -ne 0) { throw "uv sync failed" }

Write-Host "[2/2] Packaging with PyInstaller..."
$ui = Join-Path $PSScriptRoot "ui.html"
$ico = Join-Path $PSScriptRoot "icon.ico"
uv run --no-sync pyinstaller --noconfirm --clean --onefile --windowed `
  --name "AI Bench Client" --icon "$ico" --add-data "$ui;." `
  --distpath dist --workpath build --specpath build app.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed" }

$exe = Join-Path $PSScriptRoot "dist\AI Bench Client.exe"
$mb = [math]::Round((Get-Item $exe).Length / 1MB, 1)
Write-Host ""
Write-Host "Done: $exe ($mb MB)"
