@echo off
REM ===========================================================
REM Post-reboot recovery for AI-BIA-ERP
REM Run after Windows reboot once Docker Desktop is back up.
REM ===========================================================

set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"
set PROJDIR=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP

echo [1/4] Bringing up bia_postgres + bia_odoo via docker compose...
cd /d %PROJDIR%
%DOCKER% compose up -d db odoo
if errorlevel 1 (
    echo Docker compose failed. Make sure Docker Desktop is running.
    pause
    exit /b 1
)
timeout /t 12 /nobreak > nul

echo.
echo [2/4] Pointing Odoo at host.docker.internal:8000 for the middleware...
%DOCKER% exec bia_postgres psql -U odoo -d bia_dev -c "INSERT INTO ir_config_parameter (key, value, create_date, write_date, create_uid, write_uid) VALUES ('ai_bia.middleware_url', 'http://host.docker.internal:8000', NOW(), NOW(), 1, 1) ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value, write_date = NOW();"

echo.
echo [3/4] Starting middleware (uvicorn) in a new window — bound to 0.0.0.0 so the container can reach it...
start "AI-BIA Middleware" cmd /k "cd /d %PROJDIR% && .\.venv\Scripts\python.exe -m uvicorn middleware.main:app --host 0.0.0.0 --port 8000"

echo.
echo [4/4] (Optional) Starting Streamlit dashboard in another window...
start "AI-BIA Streamlit" cmd /k "cd /d %PROJDIR% && .\.venv\Scripts\python.exe -m streamlit run dashboards\streamlit_app.py"

echo.
echo ============================================
echo  All services launched.
echo   Odoo:        http://localhost:8069
echo   Middleware:  http://localhost:8000/docs
echo   Streamlit:   http://localhost:8501
echo ============================================
pause
