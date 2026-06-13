@echo off
set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_pwd_fix2.log

echo === Set odoo user password (scram-sha-256 active) === > %OUT%
%DOCKER% exec bia_postgres psql -U odoo -d bia_dev -c "ALTER USER odoo WITH ENCRYPTED PASSWORD 'odoo_dev_password_change_me';" >> %OUT% 2>&1

echo. >> %OUT%
echo === Sanity: hash starts with SCRAM-SHA-256 === >> %OUT%
%DOCKER% exec bia_postgres psql -U odoo -d bia_dev -c "SELECT substring(rolpassword, 1, 20) AS hash_prefix FROM pg_authid WHERE rolname='odoo';" >> %OUT% 2>&1

echo. >> %OUT%
echo === Test from sidecar container connecting via host.docker.internal === >> %OUT%
%DOCKER% run --rm --network ai-bia-erp_default -e PGPASSWORD=odoo_dev_password_change_me postgres:15 psql -h host.docker.internal -p 5432 -U odoo -d bia_dev -c "SELECT 'pwd_ok' AS r, COUNT(*) FROM res_partner;" >> %OUT% 2>&1

echo. >> %OUT%
echo === Now run middleware analysis === >> %OUT%
%DOCKER% exec bia_odoo /tmp/direct_run.sh >> %OUT% 2>&1

echo. >> %OUT%
echo === DONE === >> %OUT%
