@echo off
set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_diag_now.log

echo === Port listeners === > %OUT%
C:\Windows\System32\netstat.exe -ano | C:\Windows\System32\findstr.exe ":8000 :8069 :8501" >> %OUT% 2>&1

echo. >> %OUT%
echo === Middleware /healthz from container === >> %OUT%
%DOCKER% exec bia_odoo curl -sS -m 5 http://host.docker.internal:8000/healthz >> %OUT% 2>&1
echo. >> %OUT%

echo. >> %OUT%
echo === Middleware /api/v1/analysis/catalog === >> %OUT%
%DOCKER% exec bia_odoo curl -sS -m 5 http://host.docker.internal:8000/api/v1/analysis/catalog >> %OUT% 2>&1
echo. >> %OUT%

echo. >> %OUT%
echo === Wizard CATALOG_CACHE - app/analysis entries === >> %OUT%
C:\Windows\System32\findstr.exe /R "\"analysis\":" C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\odoo\addons\ai_bia_connector\wizards\analysis_wizard.py >> %OUT% 2>&1

echo. >> %OUT%
echo === DONE === >> %OUT%
