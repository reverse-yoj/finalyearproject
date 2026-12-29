@echo off
cd /d "%~dp0"
"%USERPROFILE%\blinktalk-venv\Scripts\python.exe" -m tools.train_model
pause
