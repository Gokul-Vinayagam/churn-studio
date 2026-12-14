@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  py -3.12 -m venv .venv
  if errorlevel 1 exit /b 1
)
call .venv\Scripts\activate.bat
if not exist .venv\.churn-ready (
  python -m pip install -r requirements.txt
  if errorlevel 1 exit /b 1
  python -m pip install -e . --no-deps
  if errorlevel 1 exit /b 1
  echo ready>.venv\.churn-ready
)
python -m streamlit run app/main.py --server.address=127.0.0.1
