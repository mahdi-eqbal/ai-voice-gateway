@echo off
setlocal
cd /d "%~dp0"
"C:\Users\BahaRayaneh\.cache\codex-runtimes\codex-primary-runtime\dependencies\native\powershell\pwsh.exe" -NoProfile -File "%~dp0phone-connect.ps1" %*
if errorlevel 1 (
 echo Connection did not complete. Do not share the pairing code.
 pause
 exit /b 1
)
endlocal

