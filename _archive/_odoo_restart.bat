@echo off
set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_odoo_restart_out.log

echo === Restart bia_odoo === > %OUT%
%DOCKER% restart bia_odoo >> %OUT% 2>&1
C:\Windows\System32\timeout.exe /t 12 /nobreak > nul

echo. >> %OUT%
echo === Odoo last 20 log lines === >> %OUT%
%DOCKER% logs --tail 20 bia_odoo >> %OUT% 2>&1

echo. >> %OUT%
echo === DONE === >> %OUT%
