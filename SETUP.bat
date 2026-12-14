@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if not defined LAUNCHER_PYTHON set "LAUNCHER_PYTHON=python"
"%LAUNCHER_PYTHON%" -I -S -B verify_env.py setup
exit /b %errorlevel%
