@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "WAV=%CD%\runtime\rfq-review.wav"
set "CHROME=%ProgramFiles%\Google\Chrome\Application\chrome.exe"
if not exist "%CHROME%" goto fail
if not exist "%WAV%" goto fail
powershell.exe -NoProfile -NonInteractive -Command "if (([BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash([IO.File]::ReadAllBytes($env:WAV)))).Replace('-','') -ne '297361C16D0FE928E14CEA3050AA31A40333A927C7F324AF906034042E222689') {exit 1}"
if errorlevel 1 goto fail
set "INPUT=%WAV%%%noloop"
if /I "%~1"=="--check" goto check
set "LAB=%TEMP%\BVG-Retell-Review-%RANDOM%-%RANDOM%"
mkdir "%LAB%" || goto fail
start "BVG Retell Review Synthetic" "%CHROME%" --user-data-dir="%LAB%" --incognito --no-first-run --no-default-browser-check --use-fake-device-for-media-stream --use-fake-ui-for-media-stream "--use-file-for-fake-audio-capture=%INPUT%" "https://dashboard.retellai.com/"
exit /b
:check
echo "%INPUT%"
exit /b 0
:fail
echo Failed to verify synthetic review audio or Chrome. No call started.
pause
exit /b 1
