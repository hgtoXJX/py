# 下载 cloudflared（公网隧道用；仓库里没带这个 53MB 的二进制）
$ErrorActionPreference = "Stop"
$dest = Join-Path $PSScriptRoot "cloudflared.exe"
if (Test-Path $dest) { Write-Host "已存在：$dest"; exit 0 }
$url = "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe"
Write-Host "正在下载 cloudflared ..."
Invoke-WebRequest -Uri $url -OutFile $dest -UseBasicParsing
Write-Host "完成：$dest"