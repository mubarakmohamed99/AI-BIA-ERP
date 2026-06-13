@echo off
set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"
set TASKKILL=C:\Windows\System32\taskkill.exe
set NETSTAT=C:\Windows\System32\netstat.exe
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_hard_out.log
set PROJDIR=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP
set MWLOG=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_mw_boot.log

echo === Kill python.exe (best-effort) === > %OUT%
%TASKKILL% /F /IM python.exe /T >> %OUT% 2>&1
timeout /t 3 /nobreak > nul

echo. >> %OUT%
echo === Launching middleware with output to %MWLOG% === >> %OUT%
cd /d %PROJDIR%
set DB_HOST=127.0.0.1
set DB_PORT=5432
set DB_USER=odoo
set DB_PASSWORD=odoo_dev_password_change_me
set DB_NAME=bia_dev
start "AI-BIA Middleware" cmd /c ".\.venv\Scripts\python.exe -m uvicorn middleware.main:app --host 0.0.0.0 --port 8000 > %MWLOG% 2>&1"
timeout /t 18 /nobreak > nul

echo. >> %OUT%
echo === Port 8000 status === >> %OUT%
%NETSTAT% -ano | C:\Windows\System32\findstr.exe ":8000" >> %OUT% 2>&1

echo. >> %OUT%
echo === First 60 lines of middleware boot log === >> %OUT%
C:\Windows\System32\more.com +0 < %MWLOG% >> %OUT% 2>&1

echo. >> %OUT%
echo === /healthz === >> %OUT%
%DOCKER% exec bia_odoo curl -sS -m 5 http://host.docker.internal:8000/healthz >> %OUT% 2>&1
echo. >> %OUT%

echo. >> %OUT%
echo === Run test === >> %OUT%
%DOCKER% exec bia_odoo /tmp/direct_run.sh >> %OUT% 2>&1

echo. >> %OUT%
echo === DONE === >> %OUT%
