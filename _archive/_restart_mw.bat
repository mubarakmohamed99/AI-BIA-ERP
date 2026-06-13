@echo off
set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_restart_mw_out.log
set PROJDIR=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP

echo === Killing existing python.exe processes on port 8000 === > %OUT%
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8000" ^| findstr "LISTENING"') do (
    echo Killing PID %%a >> %OUT%
    taskkill /F /PID %%a >> %OUT% 2>&1
)

echo. >> %OUT%
echo === Waiting 3s === >> %OUT%
timeout /t 3 /nobreak > nul

echo. >> %OUT%
echo === Launching middleware in new window === >> %OUT%
start "AI-BIA Middleware" cmd /k "cd /d %PROJDIR% && set DB_PASSWORD=odoo_dev_password_change_me && set DB_USER=odoo && set DB_HOST=localhost && set DB_PORT=5432 && set DB_NAME=bia_dev && .\.venv\Scripts\python.exe -m uvicorn middleware.main:app --host 0.0.0.0 --port 8000"

echo. >> %OUT%
echo === Waiting 10s for boot === >> %OUT%
timeout /t 10 /nobreak > nul

echo. >> %OUT%
echo === Test /healthz === >> %OUT%
%DOCKER% exec bia_odoo curl -sS -m 5 http://host.docker.internal:8000/healthz >> %OUT% 2>&1
echo. >> %OUT%

echo. >> %OUT%
echo === Re-run direct /api/v1/analysis/run === >> %OUT%
%DOCKER% exec bia_odoo /tmp/direct_run.sh >> %OUT% 2>&1

echo. >> %OUT%
echo === DONE === >> %OUT%
