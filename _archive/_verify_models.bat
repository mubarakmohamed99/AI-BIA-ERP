@echo off
cd /d C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP
.\.venv\Scripts\python.exe verify_models.py > _verify_models.log 2>&1
echo Exit code: %ERRORLEVEL% >> _verify_models.log
