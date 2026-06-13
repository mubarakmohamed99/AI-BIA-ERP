@echo off
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_streamlit_out.log
set PROJDIR=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP
set SLOG=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_streamlit_boot.log
set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"

echo === Launching Streamlit in detached window === > %OUT%
cd /d %PROJDIR%
set MIDDLEWARE_BASE_URL=http://localhost:8000
set MIDDLEWARE_USER=admin
set MIDDLEWARE_PASS=admin
start "AI-BIA Streamlit" cmd /c ".\.venv\Scripts\python.exe -m streamlit run dashboards\streamlit_app.py --server.port 8501 --server.headless true --browser.gatherUsageStats false > %SLOG% 2>&1"
C:\Windows\System32\timeout.exe /t 15 /nobreak > nul

echo. >> %OUT%
echo === Port 8501 listeners === >> %OUT%
C:\Windows\System32\netstat.exe -ano | C:\Windows\System32\findstr.exe ":8501" >> %OUT% 2>&1

echo. >> %OUT%
echo === First 50 lines of streamlit boot log === >> %OUT%
C:\Windows\System32\more.com +0 < %SLOG% >> %OUT% 2>&1

echo. >> %OUT%
echo === DONE === >> %OUT%
