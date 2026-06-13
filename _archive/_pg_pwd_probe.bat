@echo off
set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_pg_probe_out.log

echo === Connect from bia_odoo to Postgres VIA HOST.DOCKER.INTERNAL (same path middleware uses) === > %OUT%
echo. >> %OUT%

echo === Try 'odoo' === >> %OUT%
%DOCKER% exec -e PGPASSWORD=odoo bia_odoo sh -c "apt list --installed 2>/dev/null | grep -q postgresql-client || echo NO_PSQL_AVAILABLE_IN_ODOO_CONTAINER"
%DOCKER% run --rm --network ai-bia-erp_default -e PGPASSWORD=odoo postgres:15 psql -h host.docker.internal -p 5432 -U odoo -d bia_dev -c "SELECT 'odoo' AS pwd;" >> %OUT% 2>&1
echo. >> %OUT%

echo === Try 'odoo_dev_password_change_me' === >> %OUT%
%DOCKER% run --rm --network ai-bia-erp_default -e PGPASSWORD=odoo_dev_password_change_me postgres:15 psql -h host.docker.internal -p 5432 -U odoo -d bia_dev -c "SELECT 'odoo_dev' AS pwd;" >> %OUT% 2>&1
echo. >> %OUT%

echo === Try 'postgres' === >> %OUT%
%DOCKER% run --rm --network ai-bia-erp_default -e PGPASSWORD=postgres postgres:15 psql -h host.docker.internal -p 5432 -U odoo -d bia_dev -c "SELECT 'postgres' AS pwd;" >> %OUT% 2>&1
echo. >> %OUT%

echo === DONE === >> %OUT%
