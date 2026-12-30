@echo off
cd /d "%~dp0"
if not exist .env copy .env.example .env >nul
echo Starting, please wait. This can take 10 to 30 seconds...
"%USERPROFILE%\blinktalk-venv\Scripts\python.exe" -m blinktalk.app
pause
