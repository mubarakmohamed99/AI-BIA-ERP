@echo off
set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_phase8.log
set PROJDIR=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP
set MWLOG=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_mw_boot.log

echo === [1/5] Kill python === > %OUT%
C:\Windows\System32\taskkill.exe /F /IM python.exe /T >> %OUT% 2>&1
C:\Windows\System32\timeout.exe /t 3 /nobreak > nul

echo. >> %OUT%
echo === [2/5] Upgrade ai_bia_connector (new model, view, menu, security) === >> %OUT%
%DOCKER% stop bia_odoo >> %OUT% 2>&1
cd /d %PROJDIR%
%DOCKER% compose run --rm --no-deps odoo odoo -d bia_dev -u ai_bia_connector --stop-after-init --no-http >> %OUT% 2>&1
%DOCKER% start bia_odoo >> %OUT% 2>&1
C:\Windows\System32\timeout.exe /t 10 /nobreak > nul

echo. >> %OUT%
echo === [3/5] Launch middleware (with new /api/v1/datasets endpoints) === >> %OUT%
set DB_HOST=127.0.0.1
set DB_PORT=5432
set DB_USER=odoo
set DB_PASSWORD=odoo_dev_password_change_me
set DB_NAME=bia_dev
start "AI-BIA Middleware" cmd /c ".\.venv\Scripts\python.exe -m uvicorn middleware.main:app --host 0.0.0.0 --port 8000 > %MWLOG% 2>&1"
C:\Windows\System32\timeout.exe /t 15 /nobreak > nul

echo. >> %OUT%
echo === [4/5] Launch Streamlit === >> %OUT%
set MIDDLEWARE_BASE_URL=http://localhost:8000
set MIDDLEWARE_USER=admin
set MIDDLEWARE_PASS=admin
start "AI-BIA Streamlit" cmd /c ".\.venv\Scripts\python.exe -m streamlit run dashboards\streamlit_app.py --server.port 8501 --server.headless true --browser.gatherUsageStats false"
C:\Windows\System32\timeout.exe /t 10 /nobreak > nul

echo. >> %OUT%
echo === [5/5] Verify === >> %OUT%
echo --- ports --- >> %OUT%
C:\Windows\System32\netstat.exe -ano | C:\Windows\System32\findstr.exe ":8000 :8069 :8501" >> %OUT% 2>&1
echo --- new datasets endpoint --- >> %OUT%
%DOCKER% exec bia_odoo curl -sS -m 8 http://host.docker.internal:8000/api/v1/datasets >> %OUT% 2>&1
echo. >> %OUT%

echo. >> %OUT%
echo === DONE === >> %OUT%
echo === Hard-refresh Odoo with Ctrl+Shift+R === >> %OUT%
