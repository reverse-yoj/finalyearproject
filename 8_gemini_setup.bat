@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist .env copy .env.example .env >nul
set PYTHONIOENCODING=utf-8
echo Starting, please wait...
"%USERPROFILE%\blinktalk-venv\Scripts\python.exe" -m tools.gemini_setup
pause
