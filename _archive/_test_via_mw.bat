@echo off
set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_mw_test.log

echo === Get token === > %OUT%
%DOCKER% exec bia_odoo curl -sS -m 10 -X POST -d "username=admin&password=admin" http://host.docker.internal:8000/api/v1/auth/token > %OUT%.tok 2>&1
type %OUT%.tok >> %OUT%
echo. >> %OUT%

echo. >> %OUT%
echo === Quick Odoo data audit === >> %OUT%
%DOCKER% exec bia_postgres psql -U odoo -d bia_dev -c "SELECT 'crm_lead' AS t, COUNT(*) FROM crm_lead WHERE active=true UNION ALL SELECT 'pos_order', COUNT(*) FROM pos_order WHERE state IN ('paid','done','invoiced') UNION ALL SELECT 'stock_move (done)', COUNT(*) FROM stock_move WHERE state='done' UNION ALL SELECT 'account_move (posted)', COUNT(*) FROM account_move WHERE state='posted';" >> %OUT% 2>&1

echo. >> %OUT%
echo === Run CRM via middleware === >> %OUT%
%DOCKER% exec bia_odoo /tmp/direct_run.sh >> %OUT% 2>&1
