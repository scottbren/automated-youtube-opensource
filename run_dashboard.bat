@echo off
echo Starting YouTube Creator Dashboard...
cd /d "%~dp0"
.\venv\Scripts\streamlit.exe run dashboard.py
pause
