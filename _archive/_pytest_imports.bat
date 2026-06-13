@echo off
cd /d C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_pytest_imports.log
echo === python version === > %OUT%
.\.venv\Scripts\python.exe --version >> %OUT% 2>&1
echo. >> %OUT%
echo === import test === >> %OUT%
.\.venv\Scripts\python.exe scripts\_import_test.py >> %OUT% 2>&1
echo. >> %OUT%
echo === DONE === >> %OUT%
