@echo off
set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_revive_out.log
set PROJDIR=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP
set MWLOG=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_mw_boot.log

echo === Current port 8000 status === > %OUT%
C:\Windows\System32\netstat.exe -ano | C:\Windows\System32\findstr.exe ":8000" >> %OUT% 2>&1

echo. >> %OUT%
echo === Python processes === >> %OUT%
C:\Windows\System32\tasklist.exe /FI "IMAGENAME eq python.exe" >> %OUT% 2>&1

echo. >> %OUT%
echo === Tail of last middleware log === >> %OUT%
C:\Windows\System32\more.com +0 < %MWLOG% >> %OUT% 2>&1

echo. >> %OUT%
echo === Relaunching middleware with explicit env === >> %OUT%
cd /d %PROJDIR%
set DB_HOST=127.0.0.1
set DB_PORT=5432
set DB_USER=odoo
set DB_PASSWORD=odoo_dev_password_change_me
set DB_NAME=bia_dev
start "AI-BIA Middleware" cmd /c ".\.venv\Scripts\python.exe -m uvicorn middleware.main:app --host 0.0.0.0 --port 8000 > %MWLOG% 2>&1"
C:\Windows\System32\timeout.exe /t 18 /nobreak > nul

echo. >> %OUT%
echo === Port 8000 after relaunch === >> %OUT%
C:\Windows\System32\netstat.exe -ano | C:\Windows\System32\findstr.exe ":8000" >> %OUT% 2>&1

echo. >> %OUT%
echo === Boot log === >> %OUT%
C:\Windows\System32\more.com +0 < %MWLOG% >> %OUT% 2>&1

echo. >> %OUT%
echo === Test from bia_odoo === >> %OUT%
%DOCKER% exec bia_odoo curl -sS -m 10 http://host.docker.internal:8000/healthz >> %OUT% 2>&1
echo. >> %OUT%

echo. >> %OUT%
echo === DONE === >> %OUT%
