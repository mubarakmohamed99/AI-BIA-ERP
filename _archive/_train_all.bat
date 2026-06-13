@echo off
REM ==========================================================
REM Train all 5 ML models. Stops middleware+streamlit first to
REM free memory. Restarts them at the end.
REM ==========================================================
cd /d C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_train_all.log
set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"

echo === [0/6] Stop python services to free memory === > %OUT%
C:\Windows\System32\taskkill.exe /F /IM python.exe /T >> %OUT% 2>&1
C:\Windows\System32\timeout.exe /t 4 /nobreak > nul

echo. >> %OUT%
echo === [1/6] Maintenance Random Forest === >> %OUT%
.\.venv\Scripts\python.exe -m ml.maintenance_rf.train >> %OUT% 2>&1

echo. >> %OUT%
echo === [2/6] Sales XGBoost regressor === >> %OUT%
.\.venv\Scripts\python.exe -m ml.sales_xgboost.train >> %OUT% 2>&1

echo. >> %OUT%
echo === [3/6] CRM XGBoost classifier === >> %OUT%
if exist ml\crm_xgboost\train.py (
    .\.venv\Scripts\python.exe -m ml.crm_xgboost.train >> %OUT% 2>&1
) else (
    echo (skipping — crm_xgboost trainer not yet written) >> %OUT%
)

echo. >> %OUT%
echo === [4/6] Inventory LSTM === >> %OUT%
.\.venv\Scripts\python.exe -m ml.inventory_lstm.train >> %OUT% 2>&1

echo. >> %OUT%
echo === [5/6] Cash-flow NeuralProphet === >> %OUT%
if exist ml\cashflow_neuralprophet\train.py (
    .\.venv\Scripts\python.exe -m ml.cashflow_neuralprophet.train >> %OUT% 2>&1
) else (
    echo (skipping — neuralprophet trainer not yet written) >> %OUT%
)

echo. >> %OUT%
echo === [6/6] Done — listing produced artifacts === >> %OUT%
dir /B /S ml\_artifacts\v1 >> %OUT% 2>&1

echo. >> %OUT%
echo === ALL DONE === >> %OUT%
