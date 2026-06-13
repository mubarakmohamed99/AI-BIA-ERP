@echo off
cd /d "%~dp0\.."

echo === odoo addon status ===
docker exec bia_postgres psql -U odoo -d bia_dev -c "SELECT name, state FROM ir_module_module WHERE name='ai_bia_connector';" 2>&1

echo.
echo === containers ===
docker ps --format "table {{.Names}}\t{{.Status}}"

echo.
echo === venv packages count ===
".venv\Scripts\pip.exe" list 2>&1 | find /c /v ""

echo.
echo === venv key packages ===
".venv\Scripts\pip.exe" show tensorflow fastapi streamlit xgboost pandas numpy scikit-learn 2>nul | findstr /B "Name: Version:"
