@echo off
set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_pg_restart_out.log

echo === Confirm which pg_hba.conf Postgres is using === > %OUT%
%DOCKER% exec bia_postgres psql -U odoo -d bia_dev -c "SHOW hba_file;" >> %OUT% 2>&1
echo. >> %OUT%

echo === Show last 10 lines of that file === >> %OUT%
%DOCKER% exec bia_postgres tail -n 15 /var/lib/postgresql/data/pg_hba.conf >> %OUT% 2>&1
echo. >> %OUT%

echo === Restart bia_postgres === >> %OUT%
%DOCKER% restart bia_postgres >> %OUT% 2>&1
echo Waiting 15s... >> %OUT%
timeout /t 15 /nobreak > nul

echo. >> %OUT%
echo === Test from host network with trust === >> %OUT%
%DOCKER% run --rm --network ai-bia-erp_default postgres:15 psql -h host.docker.internal -p 5432 -U odoo -d bia_dev -c "SELECT 'trust_finally_works' AS r, COUNT(*) FROM res_partner;" >> %OUT% 2>&1

echo. >> %OUT%
echo === Run analysis === >> %OUT%
%DOCKER% exec bia_odoo /tmp/direct_run.sh >> %OUT% 2>&1

echo. >> %OUT%
echo === DONE === >> %OUT%
