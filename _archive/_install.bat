@echo off
set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_install_out.log
set PROJDIR=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP

echo === Stopping running Odoo === > %OUT%
%DOCKER% stop bia_odoo >> %OUT% 2>&1

echo. >> %OUT%
echo === Force-install ai_bia_connector === >> %OUT%
cd /d %PROJDIR%
%DOCKER% compose run --rm --no-deps odoo odoo -d bia_dev -i ai_bia_connector --stop-after-init --no-http >> %OUT% 2>&1

echo. >> %OUT%
echo === Restarting Odoo === >> %OUT%
%DOCKER% start bia_odoo >> %OUT% 2>&1

echo. >> %OUT%
echo === Waiting 15s then tailing log === >> %OUT%
timeout /t 15 /nobreak > nul
%DOCKER% logs --tail 80 bia_odoo >> %OUT% 2>&1

echo. >> %OUT%
echo === DONE === >> %OUT%
