@echo off
set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_pg_logs.log

echo === Postgres log_connections / log_min_messages === > %OUT%
%DOCKER% exec bia_postgres psql -U odoo -d bia_dev -c "SHOW log_connections; SHOW log_min_messages; SHOW log_destination;" >> %OUT% 2>&1

echo. >> %OUT%
echo === Enable connection logging temporarily === >> %OUT%
%DOCKER% exec bia_postgres psql -U odoo -d bia_dev -c "ALTER SYSTEM SET log_connections = 'on'; ALTER SYSTEM SET log_min_messages = 'debug1'; SELECT pg_reload_conf();" >> %OUT% 2>&1

echo. >> %OUT%
echo === Trigger a failing connection === >> %OUT%
%DOCKER% run --rm --network ai-bia-erp_default -e PGPASSWORD=odoo postgres:15 psql -h host.docker.internal -p 5432 -U odoo -d bia_dev -c "SELECT 1;" >> %OUT% 2>&1

timeout /t 2 /nobreak > nul

echo. >> %OUT%
echo === Latest 40 postgres log lines === >> %OUT%
%DOCKER% logs --tail 40 bia_postgres >> %OUT% 2>&1

echo. >> %OUT%
echo === DONE === >> %OUT%
