@echo off
set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_pg_trust_out.log

echo === Switching external-connection auth to 'trust' (dev only) === > %OUT%
%DOCKER% exec bia_postgres sed -i "s/^host all all all scram-sha-256/host all all all trust/" /var/lib/postgresql/data/pg_hba.conf >> %OUT% 2>&1

echo. >> %OUT%
echo === Reloading Postgres config === >> %OUT%
%DOCKER% exec bia_postgres psql -U odoo -d bia_dev -c "SELECT pg_reload_conf();" >> %OUT% 2>&1

echo. >> %OUT%
echo === Verifying new rule === >> %OUT%
%DOCKER% exec bia_postgres grep "host all all all" /var/lib/postgresql/data/pg_hba.conf >> %OUT% 2>&1

echo. >> %OUT%
echo === Re-test from host network === >> %OUT%
%DOCKER% run --rm --network ai-bia-erp_default -e PGPASSWORD=anything postgres:15 psql -h host.docker.internal -p 5432 -U odoo -d bia_dev -c "SELECT 'trust_works' AS auth, COUNT(*) AS partners FROM res_partner;" >> %OUT% 2>&1

echo. >> %OUT%
echo === Re-run middleware analysis === >> %OUT%
%DOCKER% exec bia_odoo /tmp/direct_run.sh >> %OUT% 2>&1

echo. >> %OUT%
echo === DONE === >> %OUT%
