@echo off
set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"
set PROJDIR=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP
set MWLOG=%PROJDIR%\_mw_boot.log
set OUT=%PROJDIR%\_test4.log

echo === Kill python === > %OUT%
C:\Windows\System32\taskkill.exe /F /IM python.exe /T >> %OUT% 2>&1
C:\Windows\System32\timeout.exe /t 3 /nobreak > nul

echo. >> %OUT%
echo === Launch middleware === >> %OUT%
cd /d %PROJDIR%
set DB_HOST=127.0.0.1
set DB_PORT=5432
set DB_USER=odoo
set DB_PASSWORD=odoo_dev_password_change_me
set DB_NAME=bia_dev
start "AI-BIA Middleware" cmd /c ".\.venv\Scripts\python.exe -m uvicorn middleware.main:app --host 0.0.0.0 --port 8000 > %MWLOG% 2>&1"
C:\Windows\System32\timeout.exe /t 15 /nobreak > nul

echo. >> %OUT%
echo === Copy and run all 4 analyses === >> %OUT%
%DOCKER% cp "%PROJDIR%\scripts\_test_all_4.sh" bia_odoo:/tmp/test4.sh >> %OUT% 2>&1
%DOCKER% exec bia_odoo /tmp/test4.sh >> %OUT% 2>&1
