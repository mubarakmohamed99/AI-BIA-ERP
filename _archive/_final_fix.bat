@echo off
set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_final_out.log
set PROJDIR=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP

echo === Restore pg_hba.conf to scram-sha-256 (clean state) === > %OUT%
%DOCKER% exec bia_postgres sed -i "s/^host all all all trust/host all all all scram-sha-256/" /var/lib/postgresql/data/pg_hba.conf >> %OUT% 2>&1
%DOCKER% exec bia_postgres psql -U odoo -d bia_dev -c "SELECT pg_reload_conf();" >> %OUT% 2>&1

echo. >> %OUT%
echo === Kill any uvicorn on port 8000 === >> %OUT%
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8000" ^| findstr "LISTENING"') do (
    echo Killing PID %%a >> %OUT%
    taskkill /F /PID %%a >> %OUT% 2>&1
)
timeout /t 3 /nobreak > nul

echo. >> %OUT%
echo === Launching middleware fresh (DB_HOST=127.0.0.1, explicit env) === >> %OUT%
start "AI-BIA Middleware" cmd /k "cd /d %PROJDIR% && set DB_HOST=127.0.0.1 && set DB_PORT=5432 && set DB_USER=odoo && set DB_PASSWORD=odoo_dev_password_change_me && set DB_NAME=bia_dev && .\.venv\Scripts\python.exe -m uvicorn middleware.main:app --host 0.0.0.0 --port 8000"
timeout /t 12 /nobreak > nul

echo. >> %OUT%
echo === /healthz === >> %OUT%
%DOCKER% exec bia_odoo curl -sS -m 5 http://host.docker.internal:8000/healthz >> %OUT% 2>&1
echo. >> %OUT%

echo. >> %OUT%
echo === Direct /run test === >> %OUT%
%DOCKER% exec bia_odoo /tmp/direct_run.sh >> %OUT% 2>&1

echo. >> %OUT%
echo === DONE === >> %OUT%
