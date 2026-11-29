@echo off
setlocal
cd /d "%~dp0"
title 圣诞回忆树 · 公网隧道

where python >nul 2>nul
if %errorlevel%==0 (
    python share.py %*
    goto :end
)

echo [错误] 没有找到 Python，请先安装 Python 3。
pause

:end