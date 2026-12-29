@echo off
cd /d "%~dp0"
"%USERPROFILE%\blinktalk-venv\Scripts\python.exe" -m tools.record_blinks
pause
