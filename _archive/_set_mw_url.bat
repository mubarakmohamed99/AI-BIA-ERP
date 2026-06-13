@echo off
set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_set_mw_url_out.log

echo === Setting ai_bia.middleware_url in bia_dev === > %OUT%
%DOCKER% exec bia_postgres psql -U odoo -d bia_dev -c "INSERT INTO ir_config_parameter (key, value, create_date, write_date, create_uid, write_uid) VALUES ('ai_bia.middleware_url', 'http://host.docker.internal:8000', NOW(), NOW(), 1, 1) ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value, write_date = NOW();" >> %OUT% 2>&1

echo. >> %OUT%
echo === Verify === >> %OUT%
%DOCKER% exec bia_postgres psql -U odoo -d bia_dev -c "SELECT key, value FROM ir_config_parameter WHERE key LIKE 'ai_bia.%%';" >> %OUT% 2>&1

echo. >> %OUT%
echo === DONE === >> %OUT%
