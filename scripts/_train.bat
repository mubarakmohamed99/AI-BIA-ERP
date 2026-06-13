@echo off
cd /d "%~dp0\.."
set PY=.venv\Scripts\python.exe
set LOG=.train.log

echo === XGBoost (sales) === > %LOG%
"%PY%" -m ml.sales_xgboost.train >> %LOG% 2>&1
echo SALES_EXIT=%ERRORLEVEL% >> %LOG%

echo === Random Forest (maintenance) === >> %LOG%
"%PY%" -m ml.maintenance_rf.train >> %LOG% 2>&1
echo MAINT_EXIT=%ERRORLEVEL% >> %LOG%

echo === DONE === >> %LOG%
echo TRAIN_DONE >> %LOG%
