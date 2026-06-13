@echo off
cd /d "%~dp0\.."
set PIP=.venv\Scripts\pip.exe
set OPTS=--no-cache-dir --default-timeout=120 --retries 5

echo === BATCH 1: numpy/pandas/scipy/scikit ===
"%PIP%" install %OPTS% "numpy==1.26.4" "pandas==2.2.2" "scipy==1.13.1" "scikit-learn==1.5.1" >> .install.log 2>&1
echo BATCH1_EXIT=%ERRORLEVEL% >> .install.log
echo BATCH1_EXIT=%ERRORLEVEL%

echo === BATCH 2: ML (xgboost + lightgbm) ===
"%PIP%" install %OPTS% "xgboost==2.1.1" "lightgbm==4.5.0" >> .install.log 2>&1
echo BATCH2_EXIT=%ERRORLEVEL% >> .install.log
echo BATCH2_EXIT=%ERRORLEVEL%

echo === BATCH 3: FastAPI middleware ===
"%PIP%" install %OPTS% "fastapi==0.115.0" "uvicorn[standard]==0.30.6" "pydantic==2.9.2" "pydantic-settings==2.5.2" "python-dotenv==1.0.1" "python-jose[cryptography]==3.3.0" "passlib[bcrypt]==1.7.4" "httpx==0.27.2" >> .install.log 2>&1
echo BATCH3_EXIT=%ERRORLEVEL% >> .install.log
echo BATCH3_EXIT=%ERRORLEVEL%

echo === BATCH 4: dashboard + viz ===
"%PIP%" install %OPTS% "streamlit==1.38.0" "matplotlib==3.9.2" "seaborn==0.13.2" >> .install.log 2>&1
echo BATCH4_EXIT=%ERRORLEVEL% >> .install.log
echo BATCH4_EXIT=%ERRORLEVEL%

echo === BATCH 5: data + dev ===
"%PIP%" install %OPTS% "kaggle==1.6.17" "requests==2.32.3" "pytest==8.3.3" "pytest-asyncio==0.24.0" "ruff==0.6.8" >> .install.log 2>&1
echo BATCH5_EXIT=%ERRORLEVEL% >> .install.log
echo BATCH5_EXIT=%ERRORLEVEL%

echo === ALL DONE ===
echo ALL_DONE >> .install.log
