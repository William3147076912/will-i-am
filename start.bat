@echo off
setlocal
cd /d %~dp0

echo [1/2] Installing dependencies...
python -m pip install -r requirements.txt
if %errorlevel% neq 0 (
  echo Dependency install failed.
  pause
  exit /b 1
)

echo [2/2] Starting app...
streamlit run app.py

