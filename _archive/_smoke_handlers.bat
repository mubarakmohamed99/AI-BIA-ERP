@echo off
cd /d C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP
.\.venv\Scripts\python.exe smoke_handlers.py > _smoke.log 2>&1
echo Exit code: %ERRORLEVEL% >> _smoke.log
