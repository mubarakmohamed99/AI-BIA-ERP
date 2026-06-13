@echo off
cd /d "%~dp0\.."
set PIP=.venv\Scripts\pip.exe
set OPTS=--no-cache-dir --default-timeout=300 --retries 10
set LOG=.finish.log

echo === Critical for Step 3 (training) === > %LOG%
"%PIP%" install %OPTS% "pandas==2.2.2" "scikit-learn==1.5.1" >> %LOG% 2>&1
echo PANDAS_SKLEARN_EXIT=%ERRORLEVEL% >> %LOG%

echo === Critical for Step 4 (dashboard) === >> %LOG%
"%PIP%" install %OPTS% "streamlit==1.38.0" "matplotlib==3.9.2" "seaborn==0.13.2" >> %LOG% 2>&1
echo DASHBOARD_EXIT=%ERRORLEVEL% >> %LOG%

echo === Optional (dev) === >> %LOG%
"%PIP%" install %OPTS% "pytest==8.3.3" "pytest-asyncio==0.24.0" "ruff==0.6.8" >> %LOG% 2>&1
echo DEV_EXIT=%ERRORLEVEL% >> %LOG%

echo === ALL DONE === >> %LOG%
echo FINISH_DONE >> %LOG%
