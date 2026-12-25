@echo off
cd /d "%~dp0"
"%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" -I -B new_voice_invite.py
if not errorlevel 1 start "" "%LOCALAPPDATA%\FenmereVoiceInvitation.png"
pause
