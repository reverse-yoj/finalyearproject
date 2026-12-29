@echo off
rem First-time setup. Double-click once, with internet. Safe to run again.
cd /d "%~dp0"
set "VENV=%USERPROFILE%\blinktalk-venv"
python --version || (echo Install Python 3.12 from python.org and tick "Add to PATH". & pause & exit /b 1)
if not exist "%VENV%\Scripts\python.exe" python -m venv "%VENV%" || (pause & exit /b 1)
"%VENV%\Scripts\python.exe" -m pip install --upgrade pip
"%VENV%\Scripts\python.exe" -m pip install -r requirements.txt || (echo Install failed. Check the internet and run again. & pause & exit /b 1)
if not exist .env copy .env.example .env
echo Downloading Tamil, Hindi and English audio...
"%VENV%\Scripts\python.exe" -m tools.prepare_voice
echo.
echo Setup finished.
pause
