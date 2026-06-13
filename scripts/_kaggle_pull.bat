@echo off
cd /d "%~dp0\.."
set KAGGLE=.venv\Scripts\kaggle.exe
set LOG=.kaggle.log

mkdir data\raw\rossmann 2>nul
mkdir data\raw\predictive_maintenance 2>nul

echo === AI4I 2020 Predictive Maintenance === > %LOG%
"%KAGGLE%" datasets download -d shivamb/machine-predictive-maintenance-classification -p data/raw/predictive_maintenance --unzip >> %LOG% 2>&1
echo MAINT_EXIT=%ERRORLEVEL% >> %LOG%

echo === Rossmann Store Sales === >> %LOG%
"%KAGGLE%" competitions download -c rossmann-store-sales -p data/raw/rossmann --unzip >> %LOG% 2>&1
echo ROSS_EXIT=%ERRORLEVEL% >> %LOG%

echo === DONE === >> %LOG%
echo KAGGLE_DONE >> %LOG%

echo.
echo === files in data/raw/predictive_maintenance ===
dir /b data\raw\predictive_maintenance
echo.
echo === files in data/raw/rossmann ===
dir /b data\raw\rossmann
