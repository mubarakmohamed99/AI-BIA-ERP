@echo off
set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_upgrade_out.log

echo === Upgrading ai_bia_connector === > %OUT%
%DOCKER% restart bia_odoo >> %OUT% 2>&1

echo. >> %OUT%
echo === Waiting 12s for Odoo to come back === >> %OUT%
timeout /t 12 /nobreak > nul

echo. >> %OUT%
echo === Pinging Odoo === >> %OUT%
%DOCKER% logs --tail 25 bia_odoo >> %OUT% 2>&1

echo. >> %OUT%
echo === DONE === >> %OUT%
