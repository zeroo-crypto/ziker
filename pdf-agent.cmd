@echo off
python "%~dp0run.py" agent %*
exit /b %ERRORLEVEL%
