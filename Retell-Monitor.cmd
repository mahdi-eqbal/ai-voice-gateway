@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "PYTHONPATH=%CD%\runtime\monitor-deps;%CD%\runtime\retell-desktop-deps"
"%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" -s retell_monitor.py %1
if /I "%~1"=="--check" exit /b
pause
