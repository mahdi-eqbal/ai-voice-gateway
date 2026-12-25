@echo off
cd /d "%~dp0" || exit /b 1
setlocal
set "PS7=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\native\powershell\pwsh.exe"
if not exist "%PS7%" set "PS7=pwsh.exe"
"%PS7%" -NoProfile -File Present.ps1
pause
