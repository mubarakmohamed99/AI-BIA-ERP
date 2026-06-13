@echo off
set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_diag_pwd_out.log

echo === Restart bia_odoo (pick up new wizard code) === > %OUT%
%DOCKER% restart bia_odoo >> %OUT% 2>&1

echo. >> %OUT%
echo === Relevant lines from .env (passwords masked at first 3 chars) === >> %OUT%
findstr /R "DB_USER DB_PASSWORD DB_NAME DB_HOST DB_PORT" C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\.env >> %OUT% 2>&1

echo. >> %OUT%
echo === Try psql with .env-style password 'odoo_dev_password_change_me' === >> %OUT%
%DOCKER% exec -e PGPASSWORD=odoo_dev_password_change_me bia_postgres psql -U odoo -d bia_dev -c "SELECT 'ok' AS result, current_user;" >> %OUT% 2>&1

echo. >> %OUT%
echo === Try psql with compose-default password 'odoo' === >> %OUT%
%DOCKER% exec -e PGPASSWORD=odoo bia_postgres psql -U odoo -d bia_dev -c "SELECT 'ok' AS result, current_user;" >> %OUT% 2>&1

echo. >> %OUT%
echo === Middleware /admin/health (tells us which way it connects) === >> %OUT%
%DOCKER% exec bia_odoo curl -sS -m 8 "http://host.docker.internal:8000/healthz" >> %OUT% 2>&1
echo. >> %OUT%

echo. >> %OUT%
echo === Sample of bia_dev counts (proves data exists) === >> %OUT%
%DOCKER% exec -e PGPASSWORD=odoo bia_postgres psql -U odoo -d bia_dev -c "SELECT 'partners' AS t, COUNT(*) FROM res_partner UNION ALL SELECT 'sale_order', COUNT(*) FROM sale_order UNION ALL SELECT 'pos_order', COUNT(*) FROM pos_order;" >> %OUT% 2>&1

echo. >> %OUT%
echo === DONE === >> %OUT%
