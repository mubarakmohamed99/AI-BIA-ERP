@echo off
cd /d C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_train_rf.log
set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"

echo === Stop ALL containers + python === > %OUT%
C:\Windows\System32\taskkill.exe /F /IM python.exe /T >> %OUT% 2>&1
%DOCKER% stop bia_odoo bia_postgres bia_pgadmin >> %OUT% 2>&1
C:\Windows\System32\timeout.exe /t 10 /nobreak > nul

echo. >> %OUT%
echo === Free memory after stops === >> %OUT%
C:\Windows\System32\systeminfo.exe | C:\Windows\System32\findstr.exe /C:"Available Physical Memory" /C:"Virtual Memory: Available" >> %OUT% 2>&1

echo. >> %OUT%
echo === Train RF === >> %OUT%
.\.venv\Scripts\python.exe -m ml.maintenance_rf.train >> %OUT% 2>&1

echo. >> %OUT%
echo === Artifacts === >> %OUT%
if exist ml\_artifacts\v1\maintenance_rf (
    dir /B ml\_artifacts\v1\maintenance_rf >> %OUT% 2>&1
) else (
    echo (no artifact directory created) >> %OUT%
)

echo. >> %OUT%
echo === Restart Docker containers === >> %OUT%
%DOCKER% start bia_postgres >> %OUT% 2>&1
C:\Windows\System32\timeout.exe /t 5 /nobreak > nul
%DOCKER% start bia_odoo >> %OUT% 2>&1

echo. >> %OUT%
echo === DONE === >> %OUT%
