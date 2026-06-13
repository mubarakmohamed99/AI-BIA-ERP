@echo off
REM ============================================
REM Reload middleware + Odoo together.
REM Use after adding/changing analyses in:
REM   - middleware/services/analysis_catalog.py
REM   - middleware/services/handlers/*.py
REM   - middleware/services/feature_store.py
REM   - odoo/addons/ai_bia_connector/wizards/analysis_wizard.py
REM ============================================
set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_reload_all.log
set PROJDIR=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP
set MWLOG=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_mw_boot.log

echo === [1/4] Kill existing python processes (middleware) === > %OUT%
C:\Windows\System32\taskkill.exe /F /IM python.exe /T >> %OUT% 2>&1
C:\Windows\System32\timeout.exe /t 3 /nobreak > nul

echo. >> %OUT%
echo === [2/4] Restart Odoo (picks up Python file changes in wizard) === >> %OUT%
%DOCKER% restart bia_odoo >> %OUT% 2>&1
C:\Windows\System32\timeout.exe /t 12 /nobreak > nul

echo. >> %OUT%
echo === [3/4] Launch middleware === >> %OUT%
cd /d %PROJDIR%
set DB_HOST=127.0.0.1
set DB_PORT=5432
set DB_USER=odoo
set DB_PASSWORD=odoo_dev_password_change_me
set DB_NAME=bia_dev
start "AI-BIA Middleware" cmd /c ".\.venv\Scripts\python.exe -m uvicorn middleware.main:app --host 0.0.0.0 --port 8000 > %MWLOG% 2>&1"
C:\Windows\System32\timeout.exe /t 18 /nobreak > nul

echo. >> %OUT%
echo === [4/4] Launch Streamlit if not already up === >> %OUT%
C:\Windows\System32\netstat.exe -ano | C:\Windows\System32\findstr.exe ":8501" >> %OUT% 2>&1
if errorlevel 1 (
    echo Launching Streamlit... >> %OUT%
    set MIDDLEWARE_BASE_URL=http://localhost:8000
    set MIDDLEWARE_USER=admin
    set MIDDLEWARE_PASS=admin
    start "AI-BIA Streamlit" cmd /c ".\.venv\Scripts\python.exe -m streamlit run dashboards\streamlit_app.py --server.port 8501 --server.headless true --browser.gatherUsageStats false"
    C:\Windows\System32\timeout.exe /t 12 /nobreak > nul
)

echo. >> %OUT%
echo === Final port check === >> %OUT%
C:\Windows\System32\netstat.exe -ano | C:\Windows\System32\findstr.exe ":8000 :8069 :8501" >> %OUT% 2>&1

echo. >> %OUT%
echo === Verify new catalog entry is live === >> %OUT%
%DOCKER% exec bia_odoo curl -sS -m 5 http://host.docker.internal:8000/api/v1/analysis/catalog | C:\Windows\System32\findstr.exe payment_delay >> %OUT% 2>&1

echo. >> %OUT%
echo === DONE === >> %OUT%
echo === HARD-REFRESH browser with Ctrl+Shift+R afterwards === >> %OUT%
