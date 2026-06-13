@echo off
set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_direct_out.log

%DOCKER% cp "C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\scripts\_direct_run.sh" bia_odoo:/tmp/direct_run.sh > %OUT% 2>&1
%DOCKER% exec bia_odoo chmod +x /tmp/direct_run.sh >> %OUT% 2>&1
echo === Running direct test from inside bia_odoo === >> %OUT%
%DOCKER% exec bia_odoo /tmp/direct_run.sh >> %OUT% 2>&1

echo. >> %OUT%
echo === DONE === >> %OUT%
