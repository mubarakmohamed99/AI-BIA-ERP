@echo off
cd /d "%~dp0\.."
".venv\Scripts\pip.exe" list 2>nul | findstr /B /I "numpy pandas scipy scikit-learn xgboost lightgbm joblib fastapi uvicorn streamlit pydantic httpx"
echo ---
".venv\Scripts\pip.exe" list 2>nul | find /c /v ""
