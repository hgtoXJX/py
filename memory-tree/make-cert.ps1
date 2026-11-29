# 生成自签名证书 cert.pem / key.pem（手机 HTTPS 访问摄像头用）
# 用法:  .\make-cert.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$openssl = (Get-Command openssl.exe -ErrorAction SilentlyContinue).Source
if (-not $openssl) {
    $candidates = @(
        "$env:ProgramFiles\Git\usr\bin\openssl.exe",
        "D:\git\Git\usr\bin\openssl.exe",
        "C:\git\Git\usr\bin\openssl.exe"
    )
    foreach ($p in $candidates) {
        if (Test-Path $p) { $openssl = $p; break }
    }
}
if (-not $openssl) {
    Write-Host "没找到 openssl。请安装 Git for Windows（自带 openssl），或用 ngrok / cloudflared 提供 HTTPS。" -ForegroundColor Red
    exit 1
}

$ips = @(Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
    Where-Object { $_.IPAddress -match '^(10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.)' } |
    Where-Object { $_.InterfaceAlias -notmatch 'VPN|Radmin|Tailscale|ZeroTier|vEthernet|VMware|VirtualBox|Hyper-V' } |
    Select-Object -ExpandProperty IPAddress -Unique)
if (-not $ips -or $ips.Count -eq 0) { $ips = @("127.0.0.1") }
$ip = $ips[0]
$san = "DNS:localhost,IP:127.0.0.1"
foreach ($one in $ips) { $san += ",IP:$one" }

Write-Host "使用 openssl: $openssl"
Write-Host "局域网 IP: $ip"
Write-Host "生成证书中..."

$sslArgs = @(
    "req", "-x509", "-nodes", "-newkey", "rsa:2048", "-days", "3650",
    "-keyout", "key.pem", "-out", "cert.pem",
    "-subj", "/C=CN/ST=Local/L=Local/O=ChristmasMemory/CN=$ip",
    "-addext", "subjectAltName=$san"
)
& $openssl @sslArgs 2>$null

if (-not (Test-Path cert.pem) -or -not (Test-Path key.pem)) {
    Write-Host "证书生成失败" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "已生成：" -ForegroundColor Green
Write-Host "  $PSScriptRoot\cert.pem"
Write-Host "  $PSScriptRoot\key.pem"
Write-Host "  SAN: localhost / 127.0.0.1 / $($ips -join ' / ')"
Write-Host ""
Write-Host "接着运行  .\start.cmd --https ，手机访问 https://$ip:8443/ （首次会提示证书不受信任，选择继续访问）。"
