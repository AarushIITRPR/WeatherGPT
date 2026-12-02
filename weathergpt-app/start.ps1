$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
if (-not (Test-Path -LiteralPath 'dist/index.html')) { npm.cmd install; npm.cmd run build }
if (-not (Test-Path -LiteralPath '.deps/fastapi')) {
    New-Item -ItemType Directory -Force .tmp | Out-Null
    $env:TEMP = Join-Path $PSScriptRoot '.tmp'
    $env:TMP = $env:TEMP
    python -m pip install --no-cache-dir --target .deps -r requirements.txt
}
python run.py
