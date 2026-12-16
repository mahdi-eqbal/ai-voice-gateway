@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "WAV=%CD%\runtime\rfq-synthetic.wav"
set "CHROME=%ProgramFiles%\Google\Chrome\Application\chrome.exe"
if not exist "%CHROME%" goto fail
if not exist "%WAV%" goto fail
powershell.exe -NoProfile -NonInteractive -Command "if (([BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash([IO.File]::ReadAllBytes($env:WAV)))).Replace('-','') -ne 'CDE5D86A4B98356CB22CAD32F2B46E48B6BB50653BFB2B7A82A318E2A446BC59') {exit 1}"
if errorlevel 1 goto fail
set "INPUT=%WAV%%%noloop"
if /I "%~1"=="--check" (echo "%INPUT%" & exit /b 0)
set "LAB=%TEMP%\BVG-Synthetic-%RANDOM%-%RANDOM%"
mkdir "%LAB%" || goto fail
start "BVG Synthetic" "%CHROME%" --user-data-dir="%LAB%" --incognito --no-first-run --no-default-browser-check --use-fake-device-for-media-stream "--use-file-for-fake-audio-capture=%INPUT%" "https://dashboard.retellai.com/"
exit /b
:fail
echo Failed to verify synthetic audio or Chrome. No call started.
pause
exit /b 1
