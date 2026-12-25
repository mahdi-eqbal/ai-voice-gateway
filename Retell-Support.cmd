@echo off
cd /d "%~dp0"
set "PYTHONPATH=%CD%\runtime\monitor-deps;%CD%\runtime\retell-desktop-deps"
"%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" -s retell_support_check.py
pause
