@echo off
cd /d "%~dp0"
set "JOBSHIELD_LOCAL=1"
if not exist ".venv\Scripts\python.exe" (
  echo Follow the installation steps in README.md first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m streamlit run app.py --server.address localhost
if errorlevel 1 pause
