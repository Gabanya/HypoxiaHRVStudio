@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "PY=.venv-dev\Scripts\python.exe"
if not exist "%PY%" goto fail
set "MODE=--start"
if /i "%~1"=="--check" set "MODE=--check"
if /i "%~1"=="--full" set "MODE=--full"
"%PY%" -I -B verify_env_legacy.py %MODE% || goto fail
exit /b 0
:fail
echo Check Python 3.12.10 and requirements.txt - see README.txt
if "%~1"=="" pause
exit /b 1
