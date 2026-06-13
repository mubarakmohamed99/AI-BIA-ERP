@echo off
cd /d C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP
.\.venv\Scripts\python.exe _check_packages.py > _packages.log 2>&1
type _packages.log
