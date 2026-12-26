@echo off
setlocal
set "PROJECT_DIR=%~dp0"

if "%~1"=="" goto run_agent
if /i "%~1"=="agent" goto run_agent
if /i "%~1"=="agetn" goto run_agent
if /i "%~1"=="ui" goto run_agent
if /i "%~1"=="run" goto run_agent
if /i "%~1"=="test" goto run_test
if /i "%~1"=="restart" goto run_restart

python "%PROJECT_DIR%run.py" %*
goto end

:run_agent
shift
python "%PROJECT_DIR%run.py" agent %*
goto end

:run_restart
shift
python "%PROJECT_DIR%run.py" restart %*
goto end

:run_test
shift
python "%PROJECT_DIR%run.py" test %*
goto end

:end
exit /b %ERRORLEVEL%
