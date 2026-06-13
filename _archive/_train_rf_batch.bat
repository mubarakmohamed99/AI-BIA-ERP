@echo off
cd /d C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_train_rf.log
echo === Training Random Forest === > %OUT%
.\.venv\Scripts\python.exe -m ml.maintenance_rf.train >> %OUT% 2>&1
echo === DONE === >> %OUT%
