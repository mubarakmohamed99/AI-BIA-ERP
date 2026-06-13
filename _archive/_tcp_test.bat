@echo off
set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_tcp_out.log

echo === TCP test with .env password === > %OUT%
%DOCKER% exec -e PGPASSWORD=odoo_dev_password_change_me bia_postgres psql -h 127.0.0.1 -p 5432 -U odoo -d bia_dev -c "SELECT 'tcp_ok' AS test;" >> %OUT% 2>&1

echo. >> %OUT%
echo === TCP test with 'odoo' password === >> %OUT%
%DOCKER% exec -e PGPASSWORD=odoo bia_postgres psql -h 127.0.0.1 -p 5432 -U odoo -d bia_dev -c "SELECT 'tcp_ok' AS test;" >> %OUT% 2>&1

echo. >> %OUT%
echo === Has admin user in res_users? === >> %OUT%
%DOCKER% exec bia_postgres psql -U odoo -d bia_dev -c "SELECT id, login, active FROM res_users LIMIT 5;" >> %OUT% 2>&1

echo. >> %OUT%
echo === Middleware /api/v1/admin/health (proves Postgres TCP works for middleware) === >> %OUT%
%DOCKER% exec bia_odoo curl -sS -m 10 -X POST -d "username=admin&password=admin" "http://host.docker.internal:8000/api/v1/auth/token" >> %OUT% 2>&1
echo. >> %OUT%

echo. >> %OUT%
echo === DONE === >> %OUT%
