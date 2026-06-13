@echo off
set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_full_revive.log
set PROJDIR=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP
set MWLOG=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_mw_boot.log

echo === Hard-kill any python.exe holding port 8000 === > %OUT%
C:\Windows\System32\taskkill.exe /F /IM python.exe /T >> %OUT% 2>&1
C:\Windows\System32\timeout.exe /t 3 /nobreak > nul

echo. >> %OUT%
echo === Restart bia_odoo to pick up the new 'pos' Selection value === >> %OUT%
%DOCKER% restart bia_odoo >> %OUT% 2>&1
C:\Windows\System32\timeout.exe /t 14 /nobreak > nul

echo. >> %OUT%
echo === Launch middleware (DB_HOST=127.0.0.1, scram-aligned password) === >> %OUT%
cd /d %PROJDIR%
set DB_HOST=127.0.0.1
set DB_PORT=5432
set DB_USER=odoo
set DB_PASSWORD=odoo_dev_password_change_me
set DB_NAME=bia_dev
start "AI-BIA Middleware" cmd /c ".\.venv\Scripts\python.exe -m uvicorn middleware.main:app --host 0.0.0.0 --port 8000 > %MWLOG% 2>&1"
C:\Windows\System32\timeout.exe /t 18 /nobreak > nul

echo. >> %OUT%
echo === Launch Streamlit if not already up === >> %OUT%
C:\Windows\System32\netstat.exe -ano | C:\Windows\System32\findstr.exe ":8501" >> %OUT% 2>&1
if errorlevel 1 (
    echo Streamlit not running, launching... >> %OUT%
    set MIDDLEWARE_BASE_URL=http://localhost:8000
    set MIDDLEWARE_USER=admin
    set MIDDLEWARE_PASS=admin
    start "AI-BIA Streamlit" cmd /c ".\.venv\Scripts\python.exe -m streamlit run dashboards\streamlit_app.py --server.port 8501 --server.headless true --browser.gatherUsageStats false"
    C:\Windows\System32\timeout.exe /t 12 /nobreak > nul
)

echo. >> %OUT%
echo === Verify all ports === >> %OUT%
echo --- port 8000 (middleware) --- >> %OUT%
C:\Windows\System32\netstat.exe -ano | C:\Windows\System32\findstr.exe ":8000" >> %OUT% 2>&1
echo --- port 8069 (odoo) --- >> %OUT%
C:\Windows\System32\netstat.exe -ano | C:\Windows\System32\findstr.exe ":8069" >> %OUT% 2>&1
echo --- port 8501 (streamlit) --- >> %OUT%
C:\Windows\System32\netstat.exe -ano | C:\Windows\System32\findstr.exe ":8501" >> %OUT% 2>&1

echo. >> %OUT%
echo === Test middleware healthz from bia_odoo === >> %OUT%
%DOCKER% exec bia_odoo curl -sS -m 5 http://host.docker.internal:8000/healthz >> %OUT% 2>&1
echo. >> %OUT%

echo. >> %OUT%
echo === Test analysis run from bia_odoo === >> %OUT%
%DOCKER% exec bia_odoo /tmp/direct_run.sh >> %OUT% 2>&1

echo. >> %OUT%
echo === DONE === >> %OUT%
