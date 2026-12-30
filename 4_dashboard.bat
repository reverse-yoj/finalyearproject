@echo off
cd /d "%~dp0"
echo Starting, please wait. This can take 10 to 30 seconds...
"%USERPROFILE%\blinktalk-venv\Scripts\python.exe" -m streamlit run blinktalk/dashboard.py
pause
