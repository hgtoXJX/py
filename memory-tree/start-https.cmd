@echo off
setlocal
cd /d "%~dp0"
title 圣诞回忆树 (HTTPS)

if not exist cert.pem (
    echo.
    echo 还没生成证书。先右键运行 make-cert.ps1，再双击本文件。
    echo.
    pause
    exit /b 1
)

where python >nul 2>nul
if %errorlevel%==0 (
    python server.py --https %*
    goto :end
)

where node >nul 2>nul
if %errorlevel%==0 (
    node server.js --https %*
    goto :end
)

echo [错误] 没有找到 Python 或 Node.js
pause

:end