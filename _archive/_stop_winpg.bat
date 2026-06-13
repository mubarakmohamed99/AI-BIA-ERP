@echo off
set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_stop_winpg.log

echo === Stop PostgreSQL_For_Odoo (requires admin) === > %OUT%
C:\Windows\System32\sc.exe stop PostgreSQL_For_Odoo >> %OUT% 2>&1

echo. >> %OUT%
echo === Wait 5s for port to release === >> %OUT%
C:\Windows\System32\timeout.exe /t 5 /nobreak > nul

echo. >> %OUT%
echo === Restart bia_postgres so it can claim port 5432 === >> %OUT%
%DOCKER% restart bia_postgres >> %OUT% 2>&1
C:\Windows\System32\timeout.exe /t 12 /nobreak > nul

echo. >> %OUT%
echo === Confirm only Docker's listener on 5432 === >> %OUT%
C:\Windows\System32\netstat.exe -ano | C:\Windows\System32\findstr.exe ":5432" >> %OUT% 2>&1

echo. >> %OUT%
echo === Re-test from sidecar - should now reach bia_postgres === >> %OUT%
%DOCKER% run --rm --network ai-bia-erp_default -e PGPASSWORD=odoo_dev_password_change_me postgres:15 psql -h host.docker.internal -p 5432 -U odoo -d bia_dev -c "SELECT 'bia_postgres_finally' AS r, COUNT(*) AS partners FROM res_partner;" >> %OUT% 2>&1

echo. >> %OUT%
echo === Run middleware analysis === >> %OUT%
%DOCKER% exec bia_odoo /tmp/direct_run.sh >> %OUT% 2>&1

echo. >> %OUT%
echo === DONE === >> %OUT%
