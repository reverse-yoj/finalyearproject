@echo off
cd /d "%~dp0"
"%USERPROFILE%\blinktalk-venv\Scripts\python.exe" -m streamlit run blinktalk/dashboard.py
pause
