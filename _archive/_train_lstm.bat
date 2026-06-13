@echo off
cd /d C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP
.\.venv\Scripts\python.exe -m ml.inventory_lstm.train > _train_lstm.log 2>&1
echo Exit code: %ERRORLEVEL% >> _train_lstm.log
