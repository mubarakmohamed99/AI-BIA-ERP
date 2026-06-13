@echo off
set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_run_now.log

echo === Direct /api/v1/analysis/run from inside bia_odoo === > %OUT%
%DOCKER% exec bia_odoo /tmp/direct_run.sh >> %OUT% 2>&1

echo. >> %OUT%
echo === DONE === >> %OUT%
