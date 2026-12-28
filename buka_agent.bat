@echo off
title ZIKer
cd /d "%~dp0"
echo ========================================================
echo   ZIKer
echo ========================================================
echo Membuka aplikasi di browser (http://localhost:8765)...
python run.py agent
pause
