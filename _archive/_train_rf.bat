@echo off
cd /d C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP
.\.venv\Scripts\python.exe -m ml.maintenance_rf.train > _train_rf.log 2>&1
echo Exit code: %ERRORLEVEL% >> _train_rf.log
