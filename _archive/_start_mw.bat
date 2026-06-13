@echo off
cd /d C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP
powershell -NoProfile -Command "Start-Process -FilePath '.\.venv\Scripts\python.exe' -ArgumentList '-m','uvicorn','middleware.main:app','--host','0.0.0.0','--port','8000' -WorkingDirectory 'C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP' -WindowStyle Minimized"
echo Middleware launch requested.
