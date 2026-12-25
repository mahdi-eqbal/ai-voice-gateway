@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "WAV=%CD%\runtime\rfq-clear.wav"
set "CHROME=%ProgramFiles%\Google\Chrome\Application\chrome.exe"
if not exist "%CHROME%" goto fail
if not exist "%WAV%" goto fail
powershell.exe -NoProfile -NonInteractive -Command "if (([BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash([IO.File]::ReadAllBytes($env:WAV)))).Replace('-','') -ne '2645d2d8afdbb0b5fbc7ddc739f60e38df655c3850071201faac9dde76e707f3') {exit 1}"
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

