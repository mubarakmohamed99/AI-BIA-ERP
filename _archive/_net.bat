@echo off
set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_net.log

echo === networks === > %OUT%
%DOCKER% network ls >> %OUT% 2>&1
echo. >> %OUT%
echo === volumes === >> %OUT%
%DOCKER% volume ls >> %OUT% 2>&1
echo. >> %OUT%
echo === odoo container network === >> %OUT%
%DOCKER% inspect bia_odoo --format "{{range $k,$v := .NetworkSettings.Networks}}{{$k}}{{end}}" >> %OUT% 2>&1
