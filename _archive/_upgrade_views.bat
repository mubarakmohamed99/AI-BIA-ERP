@echo off
REM ============================================
REM Reload XML views / data files in ai_bia_connector
REM Use this whenever you edit any *.xml in the addon
REM (Plain `docker restart` does NOT re-read XML.)
REM ============================================
set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_upgrade_views.log
set PROJDIR=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP

echo === Stopping bia_odoo === > %OUT%
%DOCKER% stop bia_odoo >> %OUT% 2>&1

echo. >> %OUT%
echo === Running upgrade (-u ai_bia_connector) === >> %OUT%
cd /d %PROJDIR%
%DOCKER% compose run --rm --no-deps odoo odoo -d bia_dev -u ai_bia_connector --stop-after-init --no-http >> %OUT% 2>&1

echo. >> %OUT%
echo === Starting bia_odoo again === >> %OUT%
%DOCKER% start bia_odoo >> %OUT% 2>&1

echo. >> %OUT%
echo === Tail of last 30 lines === >> %OUT%
C:\Windows\System32\timeout.exe /t 10 /nobreak > nul
%DOCKER% logs --tail 30 bia_odoo >> %OUT% 2>&1

echo. >> %OUT%
echo === DONE === >> %OUT%
echo === Refresh your browser with Ctrl+Shift+R === >> %OUT%
