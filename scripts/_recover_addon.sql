-- Recovery: undo the half-applied ai_bia_connector schema in bia_dev.
-- Cleans up in the dependency order Odoo would do:
--   crons -> server actions -> views -> model fields -> model -> module -> columns/tables

BEGIN;

-- 1. Crons that reference our addon's server actions
DELETE FROM ir_cron
 WHERE ir_actions_server_id IN (
   SELECT res_id FROM ir_model_data
    WHERE module = 'ai_bia_connector' AND model = 'ir.actions.server'
 );

-- 2. ir.actions.* records owned by the addon
DELETE FROM ir_act_server
 WHERE id IN (SELECT res_id FROM ir_model_data
              WHERE module = 'ai_bia_connector' AND model = 'ir.actions.server');

DELETE FROM ir_act_window
 WHERE id IN (SELECT res_id FROM ir_model_data
              WHERE module = 'ai_bia_connector' AND model = 'ir.actions.act_window');

DELETE FROM ir_act_url
 WHERE id IN (SELECT res_id FROM ir_model_data
              WHERE module = 'ai_bia_connector' AND model = 'ir.actions.act_url');

-- 3. Menu items
DELETE FROM ir_ui_menu
 WHERE id IN (SELECT res_id FROM ir_model_data
              WHERE module = 'ai_bia_connector' AND model = 'ir.ui.menu');

-- 4. Views (skip those still referenced — use CASCADE deletes below)
DELETE FROM ir_ui_view
 WHERE id IN (SELECT res_id FROM ir_model_data
              WHERE module = 'ai_bia_connector' AND model = 'ir.ui.view');

-- 5. Model fields and models
DELETE FROM ir_model_fields
 WHERE model IN ('ai.bia.prediction', 'ai.bia.analysis.job', 'ai.bia.analysis.wizard')
    OR (model = 'res.partner'
        AND name IN ('x_ai_segment','x_ai_recency_days','x_ai_frequency','x_ai_monetary'))
    OR (model = 'crm.lead'
        AND name IN ('x_ai_win_probability','x_ai_band'));

DELETE FROM ir_model
 WHERE model IN ('ai.bia.prediction', 'ai.bia.analysis.job', 'ai.bia.analysis.wizard');

-- 6. Wipe all ir_model_data entries for the addon
DELETE FROM ir_model_data WHERE module = 'ai_bia_connector';

-- 7. Drop tables/columns
DROP TABLE IF EXISTS ai_bia_analysis_wizard CASCADE;
DROP TABLE IF EXISTS ai_bia_analysis_job CASCADE;
DROP TABLE IF EXISTS ai_bia_prediction CASCADE;

ALTER TABLE res_partner DROP COLUMN IF EXISTS x_ai_segment;
ALTER TABLE res_partner DROP COLUMN IF EXISTS x_ai_recency_days;
ALTER TABLE res_partner DROP COLUMN IF EXISTS x_ai_frequency;
ALTER TABLE res_partner DROP COLUMN IF EXISTS x_ai_monetary;

ALTER TABLE crm_lead DROP COLUMN IF EXISTS x_ai_win_probability;
ALTER TABLE crm_lead DROP COLUMN IF EXISTS x_ai_band;

-- 8. Reset module to 'uninstalled' so Odoo treats it as new on next start
UPDATE ir_module_module
   SET state = 'uninstalled', latest_version = NULL
 WHERE name = 'ai_bia_connector';

COMMIT;

-- Verification
SELECT 'module_state' AS k, state::text AS v FROM ir_module_module WHERE name = 'ai_bia_connector'
UNION ALL
SELECT 'partner_x_ai_cols', COUNT(*)::text FROM information_schema.columns
  WHERE table_name = 'res_partner' AND column_name LIKE 'x_ai_%'
UNION ALL
SELECT 'crm_x_ai_cols', COUNT(*)::text FROM information_schema.columns
  WHERE table_name = 'crm_lead' AND column_name LIKE 'x_ai_%'
UNION ALL
SELECT 'ai_bia_tables', COUNT(*)::text FROM information_schema.tables
  WHERE table_name LIKE 'ai_bia_%';
