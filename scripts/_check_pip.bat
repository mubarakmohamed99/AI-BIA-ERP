@echo off
cd /d "%~dp0\.."
".venv\Scripts\pip.exe" list 2>&1 | findstr /B /I "Package tensorflow fastapi streamlit xgboost lightgbm pandas numpy uvicorn pydantic"
echo ---
".venv\Scripts\pip.exe" list 2>&1 | find /c /v ""
