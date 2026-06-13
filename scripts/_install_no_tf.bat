@echo off
cd /d "%~dp0\.."
echo == installing everything except tensorflow ==
".venv\Scripts\python.exe" -m pip install --default-timeout=180 --retries 5 numpy==1.26.4 pandas==2.2.2 scipy==1.13.1 scikit-learn==1.5.1 joblib==1.4.2 xgboost==2.1.1 lightgbm==4.5.0 psycopg2-binary==2.9.9 SQLAlchemy==2.0.32 odoorpc==0.9.0 fastapi==0.115.0 "uvicorn[standard]==0.30.6" pydantic==2.9.2 pydantic-settings==2.5.2 python-dotenv==1.0.1 "python-jose[cryptography]==3.3.0" "passlib[bcrypt]==1.7.4" httpx==0.27.2 streamlit==1.38.0 plotly==5.24.0 matplotlib==3.9.2 seaborn==0.13.2 kaggle==1.6.17 requests==2.32.3 pytest==8.3.3 pytest-asyncio==0.24.0 ruff==0.6.8 ipykernel==6.29.5 jupyter==1.1.1 > .install.log 2>&1
echo == DONE exit_code=%ERRORLEVEL% ==
echo == DONE exit_code=%ERRORLEVEL% == >> .install.log
