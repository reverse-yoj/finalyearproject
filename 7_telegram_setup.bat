@echo off
cd /d "%~dp0"
if not exist .env copy .env.example .env >nul
echo Starting, please wait...
"%USERPROFILE%\blinktalk-venv\Scripts\python.exe" -m tools.telegram_setup
pause
