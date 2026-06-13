@echo off
set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_diag2_out.log

echo === ODOO LOGS (last 300 lines) === > %OUT%
%DOCKER% logs --tail 300 bia_odoo >> %OUT% 2>&1

echo. >> %OUT%
echo === POSTGRES LOGS (last 80 lines) === >> %OUT%
%DOCKER% logs --tail 80 bia_postgres >> %OUT% 2>&1

echo. >> %OUT%
echo === DONE === >> %OUT%
