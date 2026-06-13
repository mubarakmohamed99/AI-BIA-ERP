@echo off
set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_find_pg.log

echo === Processes named postgres/pg/psql === > %OUT%
C:\Windows\System32\tasklist.exe | C:\Windows\System32\findstr.exe /I "postgres pg_ psql" >> %OUT% 2>&1

echo. >> %OUT%
echo === Services starting with postgres === >> %OUT%
C:\Windows\System32\sc.exe query state= all | C:\Windows\System32\findstr.exe /I "postgres" >> %OUT% 2>&1

echo. >> %OUT%
echo === netstat for 5432 (all states) === >> %OUT%
C:\Windows\System32\netstat.exe -ano | C:\Windows\System32\findstr.exe ":5432" >> %OUT% 2>&1

echo. >> %OUT%
echo === Stop bia_postgres, see if 5432 is still listening === >> %OUT%
%DOCKER% stop bia_postgres >> %OUT% 2>&1
C:\Windows\System32\timeout.exe /t 5 /nobreak > nul
echo (after stop) >> %OUT%
C:\Windows\System32\netstat.exe -ano | C:\Windows\System32\findstr.exe ":5432" >> %OUT% 2>&1

echo. >> %OUT%
echo === Re-test from sidecar (bia_postgres is DOWN now) === >> %OUT%
%DOCKER% run --rm --network ai-bia-erp_default -e PGPASSWORD=anything postgres:15 psql -h host.docker.internal -p 5432 -U odoo -d bia_dev -c "SELECT 'impostor' AS who;" >> %OUT% 2>&1

echo. >> %OUT%
echo === Start bia_postgres back up === >> %OUT%
%DOCKER% start bia_postgres >> %OUT% 2>&1

echo. >> %OUT%
echo === DONE === >> %OUT%
