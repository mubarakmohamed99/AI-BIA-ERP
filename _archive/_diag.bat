@echo off
set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_diag_out.log

echo === docker ps -a === > %OUT%
%DOCKER% ps -a >> %OUT% 2>&1

echo. >> %OUT%
echo === docker stats (snapshot) === >> %OUT%
%DOCKER% stats --no-stream >> %OUT% 2>&1

echo. >> %OUT%
echo === docker compose ps (from project dir) === >> %OUT%
cd /d C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP
%DOCKER% compose ps >> %OUT% 2>&1

echo. >> %OUT%
echo === DONE === >> %OUT%
