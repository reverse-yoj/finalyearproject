@echo off
cd /d "%~dp0"
"%USERPROFILE%\blinktalk-venv\Scripts\python.exe" -m blinktalk.blink_counter
pause
