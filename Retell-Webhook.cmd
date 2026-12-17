@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "PYTHONPATH=.deps;."
set "BVG_PY=C:\Users\BahaRayaneh\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
"%BVG_PY%" retell_tunnel.py agent_dd7c4b3a37951559023d01a714
pause
