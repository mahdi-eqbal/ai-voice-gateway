@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "PYTHONPATH=%CD%\runtime\monitor-deps;%CD%\runtime\retell-desktop-deps;%CD%\runtime\p02-deps;%CD%"
"%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" -s -c "import psycopg,lab,sys;sys.path.pop(0);from receipt_audit import check;print(check(input('Tracking code: ').strip()))"
pause
