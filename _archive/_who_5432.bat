@echo off
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_who_5432.log
set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"

echo === Everything listening on 5432 === > %OUT%
netstat -ano | findstr ":5432" >> %OUT% 2>&1

echo. >> %OUT%
echo === Mapping PIDs to processes === >> %OUT%
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":5432" ^| findstr "LISTENING"') do (
    echo PID %%a >> %OUT%
    tasklist /FI "PID eq %%a" >> %OUT% 2>&1
    echo. >> %OUT%
)

echo. >> %OUT%
echo === Postgres services === >> %OUT%
sc query state= all | findstr /I "postgres" >> %OUT% 2>&1

echo. >> %OUT%
echo === Postgres processes by name === >> %OUT%
tasklist | findstr /I "postgres" >> %OUT% 2>&1

echo. >> %OUT%
echo === Docker port mapping for bia_postgres === >> %OUT%
%DOCKER% port bia_postgres >> %OUT% 2>&1

echo. >> %OUT%
echo === DONE === >> %OUT%
