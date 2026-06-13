@echo off
cd /d "%~dp0\.."
".venv\Scripts\python.exe" -m uvicorn middleware.main:app --host 127.0.0.1 --port 8000 > .middleware.log 2>&1
