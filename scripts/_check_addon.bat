@echo off
docker exec bia_postgres psql -U odoo -d bia_dev -c "select name, state from ir_module_module where name='ai_bia_connector';"
echo.
docker exec bia_postgres psql -U odoo -d bia_dev -c "select count(*) as predictions from ai_bia_prediction;" 2>&1
