@echo off
cd /d "%~dp0\.."
echo === training sales XGBoost === > .train.log
".venv\Scripts\python.exe" -m ml.sales_xgboost.train >> .train.log 2>&1
echo XGB_EXIT=%ERRORLEVEL% >> .train.log

echo === training maintenance Random Forest === >> .train.log
".venv\Scripts\python.exe" -m ml.maintenance_rf.train >> .train.log 2>&1
echo RF_EXIT=%ERRORLEVEL% >> .train.log

echo === DONE === >> .train.log
dir ml\_artifacts\v1 >> .train.log 2>&1
