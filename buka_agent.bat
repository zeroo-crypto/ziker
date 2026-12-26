@echo off
title ZEROo Local Document Agent
cd /d "%~dp0"
echo ========================================================
echo   ZEROo - Local Document Agent Launcher
echo ========================================================
echo Membuka aplikasi di browser (http://localhost:8765)...
python run.py agent
pause
