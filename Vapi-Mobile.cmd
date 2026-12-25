@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "PYTHONPATH=%CD%\runtime\monitor-deps;%CD%\runtime\retell-desktop-deps"
"%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" -s mobile_vapi.py --live
pause
