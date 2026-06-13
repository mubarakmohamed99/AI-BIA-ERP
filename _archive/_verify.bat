@echo off
set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_verify_out.log

echo === container status === > %OUT%
%DOCKER% ps --filter "name=bia_" >> %OUT% 2>&1

echo. >> %OUT%
echo === module status in bia_dev === >> %OUT%
%DOCKER% exec bia_postgres psql -U odoo -d bia_dev -c "SELECT name, state, latest_version FROM ir_module_module WHERE name = 'ai_bia_connector';" >> %OUT% 2>&1

echo. >> %OUT%
echo === schema check === >> %OUT%
%DOCKER% exec bia_postgres psql -U odoo -d bia_dev -c "SELECT 'res_partner.x_ai_*' AS what, COUNT(*) AS n FROM information_schema.columns WHERE table_name = 'res_partner' AND column_name LIKE 'x_ai_%%' UNION ALL SELECT 'crm_lead.x_ai_*', COUNT(*) FROM information_schema.columns WHERE table_name = 'crm_lead' AND column_name LIKE 'x_ai_%%' UNION ALL SELECT 'ai_bia_* tables', COUNT(*) FROM information_schema.tables WHERE table_name LIKE 'ai_bia_%%';" >> %OUT% 2>&1

echo. >> %OUT%
echo === latest bia_odoo log (last 60 lines) === >> %OUT%
%DOCKER% logs --tail 60 bia_odoo >> %OUT% 2>&1

echo. >> %OUT%
echo === HTTP test === >> %OUT%
curl -s -o nul -w "HTTP %%{http_code} (time %%{time_total}s)" http://localhost:8069/web/database/selector >> %OUT% 2>&1

echo. >> %OUT%
echo === DONE === >> %OUT%
