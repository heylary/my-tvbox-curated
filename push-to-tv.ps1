# 一键在本机运行精选聚合 + 直播测活，并直接推送到红米电视 /sdcard/TV/ 目录
# 用法：powershell -ExecutionPolicy Bypass -File push-to-tv.ps1 -TvHost 192.168.31.207
param(
    [string]$TvHost = "192.168.31.207",
    [switch]$SkipBuild
)
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$tvPy = "C:\Users\lary\.gemini\antigravity\scratch\cleanyourtv\tools\venv\Scripts\python.exe"
$tvClient = "C:\Users\lary\.gemini\antigravity\scratch\cleanyourtv\tools\tv.py"

if (-not $SkipBuild) {
    Write-Host "1. Running curated aggregator & live stream health check..."
    python (Join-Path $root "scripts\build_curated.py") --out-dir (Join-Path $root "dist") --live-ref "./live.txt"
    if ($LASTEXITCODE -ne 0) { throw "build_curated.py failed" }
}

$env:TV_HOST = $TvHost
Write-Host "2. Pushing dist/tv.json and dist/live.txt to $TvHost (/sdcard/TV/)..."
& $tvPy -I $tvClient "mkdir -p /sdcard/TV"
& $tvPy -I $tvClient --push (Join-Path $root "dist\tv.json") "/sdcard/TV/tv.json"
& $tvPy -I $tvClient --push (Join-Path $root "dist\live.txt") "/sdcard/TV/live.txt"
& $tvPy -I $tvClient "sync"

Write-Host "Done! In FongMi 影视 TV, use config URL: file:///sdcard/TV/tv.json"
