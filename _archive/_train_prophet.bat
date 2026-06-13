@echo off
cd /d C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP
.\.venv\Scripts\python.exe -m ml.cashflow_neuralprophet.train > _train_prophet.log 2>&1
echo Exit code: %ERRORLEVEL% >> _train_prophet.log
