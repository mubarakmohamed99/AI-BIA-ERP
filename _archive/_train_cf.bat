@echo off
cd /d C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP
.\.venv\Scripts\python.exe -m ml.cashflow_prophet.train > _train_cf.log 2>&1
echo Exit code: %ERRORLEVEL% >> _train_cf.log
