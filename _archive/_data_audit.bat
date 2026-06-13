@echo off
set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_data_audit.log

echo === RAW COUNTS in bia_dev === > %OUT%
%DOCKER% exec bia_postgres psql -U odoo -d bia_dev -c "SELECT 'res_partner (all)' AS t, COUNT(*) AS n FROM res_partner UNION ALL SELECT 'res_partner (customer_rank>0)', COUNT(*) FROM res_partner WHERE customer_rank > 0 UNION ALL SELECT 'sale_order (any state)', COUNT(*) FROM sale_order UNION ALL SELECT 'sale_order (sale/done)', COUNT(*) FROM sale_order WHERE state IN ('sale','done') UNION ALL SELECT 'sale_order_line', COUNT(*) FROM sale_order_line UNION ALL SELECT 'pos_order (any)', COUNT(*) FROM pos_order UNION ALL SELECT 'pos_order (paid/done/invoiced)', COUNT(*) FROM pos_order WHERE state IN ('paid','done','invoiced') UNION ALL SELECT 'pos_order_line', COUNT(*) FROM pos_order_line UNION ALL SELECT 'crm_lead (active)', COUNT(*) FROM crm_lead WHERE active = true UNION ALL SELECT 'stock_move (done)', COUNT(*) FROM stock_move WHERE state='done' UNION ALL SELECT 'account_move (posted)', COUNT(*) FROM account_move WHERE state='posted' UNION ALL SELECT 'account_move (out_invoice posted)', COUNT(*) FROM account_move WHERE state='posted' AND move_type='out_invoice';" >> %OUT% 2>&1

echo. >> %OUT%
echo === LAST 5 sale_order rows (date ordered) === >> %OUT%
%DOCKER% exec bia_postgres psql -U odoo -d bia_dev -c "SELECT id, name, partner_id, date_order, state, amount_total FROM sale_order ORDER BY date_order DESC LIMIT 5;" >> %OUT% 2>&1

echo. >> %OUT%
echo === LAST 5 pos_order rows === >> %OUT%
%DOCKER% exec bia_postgres psql -U odoo -d bia_dev -c "SELECT id, partner_id, date_order, state, amount_total FROM pos_order ORDER BY date_order DESC LIMIT 5;" >> %OUT% 2>&1

echo. >> %OUT%
echo === Unique customers seen in sales/pos last 90 days === >> %OUT%
%DOCKER% exec bia_postgres psql -U odoo -d bia_dev -c "WITH txns AS (SELECT partner_id, date_order AS d FROM sale_order WHERE state IN ('sale','done') AND date_order >= NOW() - INTERVAL '90 days' UNION ALL SELECT partner_id, date_order FROM pos_order WHERE state IN ('paid','done','invoiced') AND date_order >= NOW() - INTERVAL '90 days') SELECT COUNT(DISTINCT partner_id) AS unique_customers_last_90d FROM txns WHERE partner_id IS NOT NULL;" >> %OUT% 2>&1

echo. >> %OUT%
echo === Top 5 most-recent stock_move rows === >> %OUT%
%DOCKER% exec bia_postgres psql -U odoo -d bia_dev -c "SELECT id, product_id, product_qty, state, date FROM stock_move ORDER BY date DESC LIMIT 5;" >> %OUT% 2>&1

echo. >> %OUT%
echo === Latest 5 analysis jobs from middleware === >> %OUT%
dir /B /O-D C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\data\jobs 2>nul | C:\Windows\System32\find.exe ".json" >> %OUT% 2>&1

echo. >> %OUT%
echo === DONE === >> %OUT%
