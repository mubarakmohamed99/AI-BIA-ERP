@echo off
cd /d C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP
.\.venv\Scripts\python.exe -m ml.crm_xgboost.train > _train_crm.log 2>&1
echo Exit code: %ERRORLEVEL% >> _train_crm.log
