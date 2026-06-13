@echo off
cd /d "%~dp0\.."
echo === checking critical packages ===
for %%P in (tensorflow xgboost lightgbm fastapi uvicorn streamlit pandas scikit-learn joblib pydantic SQLAlchemy psycopg2-binary odoorpc plotly matplotlib jupyter) do (
  ".venv\Scripts\pip.exe" show %%P >nul 2>&1
  if errorlevel 1 (echo MISSING: %%P) else (echo OK: %%P)
)
echo.
echo === pip install log tail ===
powershell -Command "Get-Content -Tail 5 .install.log"
