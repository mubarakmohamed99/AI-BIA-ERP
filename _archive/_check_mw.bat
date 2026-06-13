@echo off
set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_check_mw.log

echo === ports === > %OUT%
C:\Windows\System32\netstat.exe -ano | C:\Windows\System32\findstr.exe ":8000 :8069 :8501" >> %OUT% 2>&1

echo. >> %OUT%
echo === middleware /healthz === >> %OUT%
%DOCKER% exec bia_odoo curl -sS -m 5 http://host.docker.internal:8000/healthz >> %OUT% 2>&1
echo. >> %OUT%

echo. >> %OUT%
echo === middleware /api/v1/analysis/catalog === >> %OUT%
%DOCKER% exec bia_odoo curl -sS -m 5 http://host.docker.internal:8000/api/v1/analysis/catalog >> %OUT% 2>&1
echo. >> %OUT%

echo. >> %OUT%
echo === DONE === >> %OUT%
