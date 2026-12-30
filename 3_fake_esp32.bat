@echo off
cd /d "%~dp0"
if not exist .env copy .env.example .env >nul
echo Starting. The page opens by itself. KEEP THIS WINDOW OPEN while testing.
"%USERPROFILE%\blinktalk-venv\Scripts\python.exe" -m blinktalk.fake_esp32
pause
