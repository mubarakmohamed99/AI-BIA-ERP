@echo off
echo === kaggle.json location === > C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_kaggle_check.log
if exist "%USERPROFILE%\.kaggle\kaggle.json" (
    echo Found: %USERPROFILE%\.kaggle\kaggle.json >> C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_kaggle_check.log
) else (
    echo MISSING: %USERPROFILE%\.kaggle\kaggle.json >> C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_kaggle_check.log
)
echo. >> C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_kaggle_check.log
echo === kaggle CLI test === >> C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_kaggle_check.log
cd /d C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP
.\.venv\Scripts\python.exe -m kaggle datasets list --search rossmann --max-size 50 >> _kaggle_check.log 2>&1
type _kaggle_check.log
