@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if not "%~2"=="" goto usage
set "MODE=start"
if "%~1"=="" goto run
if /i "%~1"=="--check" (set "MODE=check") else if /i "%~1"=="--full" (set "MODE=full") else goto usage
:run
if not defined LAUNCHER_PYTHON set "LAUNCHER_PYTHON=python"
"%LAUNCHER_PYTHON%" -I -S -B verify_env.py %MODE%
exit /b %errorlevel%
:usage
echo START.bat [--check ^| --full]
exit /b 2
