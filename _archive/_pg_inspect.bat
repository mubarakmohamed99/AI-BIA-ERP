@echo off
set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_pg_inspect_out.log

echo === pg_hba.conf === > %OUT%
%DOCKER% exec bia_postgres cat /var/lib/postgresql/data/pg_hba.conf >> %OUT% 2>&1

echo. >> %OUT%
echo === password_encryption setting === >> %OUT%
%DOCKER% exec bia_postgres psql -U odoo -d bia_dev -c "SHOW password_encryption;" >> %OUT% 2>&1

echo. >> %OUT%
echo === pg_authid for odoo user === >> %OUT%
%DOCKER% exec bia_postgres psql -U odoo -d bia_dev -c "SELECT rolname, rolcanlogin, substring(rolpassword, 1, 12) AS pwhash_prefix FROM pg_authid WHERE rolname = 'odoo';" >> %OUT% 2>&1

echo. >> %OUT%
echo === Postgres connection logs (last 30) === >> %OUT%
%DOCKER% logs --tail 30 bia_postgres >> %OUT% 2>&1

echo. >> %OUT%
echo === DONE === >> %OUT%
