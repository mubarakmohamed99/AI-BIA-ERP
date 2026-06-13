@echo off
set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_dump_pwd.log

echo === Full hash of odoo === > %OUT%
%DOCKER% exec bia_postgres psql -U odoo -d bia_dev -c "SELECT rolname, rolpassword FROM pg_authid WHERE rolname='odoo';" >> %OUT% 2>&1

echo. >> %OUT%
echo === pg_hba.conf full === >> %OUT%
%DOCKER% exec bia_postgres cat /var/lib/postgresql/data/pg_hba.conf >> %OUT% 2>&1

echo. >> %OUT%
echo === Try with very simple short password === >> %OUT%
%DOCKER% exec bia_postgres psql -U odoo -d bia_dev -c "ALTER USER odoo WITH PASSWORD 'a';" >> %OUT% 2>&1
%DOCKER% run --rm --network ai-bia-erp_default -e PGPASSWORD=a postgres:15 psql -h host.docker.internal -p 5432 -U odoo -d bia_dev -c "SELECT 'works' AS r;" >> %OUT% 2>&1

echo. >> %OUT%
echo === Try with simple password 'odoo' (was previous default) === >> %OUT%
%DOCKER% exec bia_postgres psql -U odoo -d bia_dev -c "ALTER USER odoo WITH PASSWORD 'odoo';" >> %OUT% 2>&1
%DOCKER% run --rm --network ai-bia-erp_default -e PGPASSWORD=odoo postgres:15 psql -h host.docker.internal -p 5432 -U odoo -d bia_dev -c "SELECT 'works_too' AS r;" >> %OUT% 2>&1

echo. >> %OUT%
echo === DONE === >> %OUT%
