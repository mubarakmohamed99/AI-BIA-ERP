@echo off
set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_fix_pwd_out.log

echo === Setting odoo password to match .env === > %OUT%
%DOCKER% exec bia_postgres psql -U odoo -d bia_dev -c "ALTER USER odoo WITH PASSWORD 'odoo_dev_password_change_me';" >> %OUT% 2>&1

echo. >> %OUT%
echo === Re-running direct /run test === >> %OUT%
%DOCKER% exec bia_odoo /tmp/direct_run.sh >> %OUT% 2>&1

echo. >> %OUT%
echo === DONE === >> %OUT%
