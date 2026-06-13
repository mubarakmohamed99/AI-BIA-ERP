@echo off
set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_final_align.log

echo === Set bia_postgres password to match .env === > %OUT%
%DOCKER% exec bia_postgres psql -U odoo -d bia_dev -c "ALTER USER odoo WITH PASSWORD 'odoo_dev_password_change_me';" >> %OUT% 2>&1

echo. >> %OUT%
echo === Sanity: sidecar connects with the new password === >> %OUT%
%DOCKER% run --rm --network ai-bia-erp_default -e PGPASSWORD=odoo_dev_password_change_me postgres:15 psql -h host.docker.internal -p 5432 -U odoo -d bia_dev -c "SELECT 'connected' AS r, COUNT(*) AS partners FROM res_partner;" >> %OUT% 2>&1

echo. >> %OUT%
echo === Run middleware analysis === >> %OUT%
%DOCKER% exec bia_odoo /tmp/direct_run.sh >> %OUT% 2>&1

echo. >> %OUT%
echo === DONE === >> %OUT%
