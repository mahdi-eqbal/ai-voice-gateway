@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "PYTHONPATH=%CD%\runtime\retell-desktop-deps"
set "BVG_PY=C:\Users\BahaRayaneh\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
"%BVG_PY%" -s -c "import starlette.responses,retell_tunnel; print('Retell dependencies OK')"
if errorlevel 1 (pause & exit /b 1)
if /I "%~1"=="--check" exit /b 0
"%BVG_PY%" -s retell_tunnel.py agent_dd7c4b3a37951559023d01a714
pause
