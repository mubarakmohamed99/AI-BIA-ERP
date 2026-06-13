@echo off
setlocal enabledelayedexpansion
cd /d C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP

set OUT=_rerun_4.log
del %OUT% 2>nul
del _rerun_mw.log 2>nul

echo === Killing existing uvicorn on :8000 === > %OUT%
for /f "tokens=5" %%P in ('netstat -aon ^| findstr ":8000" ^| findstr LISTENING') do (
  echo Killing PID %%P >> %OUT%
  taskkill /PID %%P /F >> %OUT% 2>&1
)
timeout /t 2 /nobreak >nul

echo === Starting middleware === >> %OUT%
start "AI-BIA Middleware" cmd /c "cd /d C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP && set DB_HOST=127.0.0.1 && set DB_PORT=5432 && set DB_USER=odoo && set DB_PASSWORD=odoo_dev_password_change_me && set DB_NAME=bia_dev && .\.venv\Scripts\python.exe -m uvicorn middleware.main:app --host 0.0.0.0 --port 8000 > _rerun_mw.log 2>&1"

echo Waiting 10s for middleware to come up... >> %OUT%
timeout /t 10 /nobreak >nul

echo. >> %OUT%
echo === HEALTH === >> %OUT%
curl -s http://127.0.0.1:8000/api/health >> %OUT% 2>&1
echo. >> %OUT%

echo. >> %OUT%
echo === Run CRM === >> %OUT%
curl -s -X POST http://127.0.0.1:8000/api/analysis/run -H "Content-Type: application/json" -d "{\"app\":\"crm\",\"object\":\"leads\",\"analysis\":\"win_probability\",\"params\":{}}" > _crm.json
.\.venv\Scripts\python.exe -c "import json; d=json.load(open('_crm.json')); md=d.get('model_demo') or {}; print('CRM         available=', md.get('available'), '  algo=', md.get('algorithm'))" >> %OUT% 2>&1

echo === Run POS === >> %OUT%
curl -s -X POST http://127.0.0.1:8000/api/analysis/run -H "Content-Type: application/json" -d "{\"app\":\"pos\",\"object\":\"products\",\"analysis\":\"top_sellers\",\"params\":{}}" > _pos.json
.\.venv\Scripts\python.exe -c "import json; d=json.load(open('_pos.json')); md=d.get('model_demo') or {}; print('POS         available=', md.get('available'), '  algo=', md.get('algorithm'))" >> %OUT% 2>&1

echo === Run Inventory === >> %OUT%
curl -s -X POST http://127.0.0.1:8000/api/analysis/run -H "Content-Type: application/json" -d "{\"app\":\"inventory\",\"object\":\"products\",\"analysis\":\"demand_forecast\",\"params\":{}}" > _inv.json
.\.venv\Scripts\python.exe -c "import json; d=json.load(open('_inv.json')); md=d.get('model_demo') or {}; print('INVENTORY   available=', md.get('available'), '  algo=', md.get('algorithm'))" >> %OUT% 2>&1

echo === Run Cashflow === >> %OUT%
curl -s -X POST http://127.0.0.1:8000/api/analysis/run -H "Content-Type: application/json" -d "{\"app\":\"accounting\",\"object\":\"cashflow\",\"analysis\":\"forecast\",\"params\":{}}" > _cf.json
.\.venv\Scripts\python.exe -c "import json; d=json.load(open('_cf.json')); md=d.get('model_demo') or {}; print('CASHFLOW    available=', md.get('available'), '  algo=', md.get('algorithm'))" >> %OUT% 2>&1

echo. >> %OUT%
echo === DONE === >> %OUT%
type %OUT%
echo.
pause
endlocal
