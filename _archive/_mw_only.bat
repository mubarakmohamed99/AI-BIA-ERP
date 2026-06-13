@echo off
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_mw_only.log
set PROJDIR=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP
set MWLOG=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_mw_boot.log

echo === Kill python === > %OUT%
C:\Windows\System32\taskkill.exe /F /IM python.exe /T >> %OUT% 2>&1
C:\Windows\System32\timeout.exe /t 3 /nobreak > nul

echo. >> %OUT%
echo === Launch middleware === >> %OUT%
cd /d %PROJDIR%
set DB_HOST=127.0.0.1
set DB_PORT=5432
set DB_USER=odoo
set DB_PASSWORD=odoo_dev_password_change_me
set DB_NAME=bia_dev
start "AI-BIA Middleware" cmd /c ".\.venv\Scripts\python.exe -m uvicorn middleware.main:app --host 0.0.0.0 --port 8000 > %MWLOG% 2>&1"
C:\Windows\System32\timeout.exe /t 15 /nobreak > nul

echo. >> %OUT%
echo === Launch Streamlit too === >> %OUT%
set MIDDLEWARE_BASE_URL=http://localhost:8000
set MIDDLEWARE_USER=admin
set MIDDLEWARE_PASS=admin
start "AI-BIA Streamlit" cmd /c ".\.venv\Scripts\python.exe -m streamlit run dashboards\streamlit_app.py --server.port 8501 --server.headless true --browser.gatherUsageStats false"
C:\Windows\System32\timeout.exe /t 10 /nobreak > nul

echo. >> %OUT%
echo === Port check === >> %OUT%
C:\Windows\System32\netstat.exe -ano | C:\Windows\System32\findstr.exe ":8000 :8501" >> %OUT% 2>&1

echo. >> %OUT%
echo === DONE === >> %OUT%
