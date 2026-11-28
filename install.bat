@echo off
setlocal
title Chitauri Audio Suite Installer
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1"
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Installation failed.
    pause
    exit /b 1
)
echo.
pause
