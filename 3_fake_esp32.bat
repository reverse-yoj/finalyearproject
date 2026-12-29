@echo off
cd /d "%~dp0"
"%USERPROFILE%\blinktalk-venv\Scripts\python.exe" -m blinktalk.fake_esp32
pause
