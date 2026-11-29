@echo off
setlocal
cd /d "%~dp0"
title 圣诞回忆树

where python >nul 2>nul
if %errorlevel%==0 (
    echo 使用 Python 启动本地服务器...
    python server.py %*
    goto :end
)

where node >nul 2>nul
if %errorlevel%==0 (
    echo 使用 Node.js 启动本地服务器...
    node server.js %*
    goto :end
)

echo.
echo [错误] 没有找到 Python 或 Node.js，无法启动本地服务器。
echo        请安装 Python 3 或 Node.js 后重试。
echo.
pause

:end