@echo off
cd /d "%~dp0"
title Muse AI Video Studio

echo Starting Muse AI Video Studio...
start "" /b cmd /c "timeout /t 3 /nobreak >nul & start http://127.0.0.1:8000"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start.ps1"

if %errorlevel% neq 0 (
    echo.
    echo [Error] Khoi dong that bai voi ma loi %errorlevel%.
    pause
)
