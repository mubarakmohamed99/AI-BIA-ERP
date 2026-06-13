@echo off
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_mw_out.log
echo === Port 8000 listeners on host === > %OUT%
netstat -ano | findstr ":8000" >> %OUT% 2>&1
echo. >> %OUT%
echo === DONE === >> %OUT%
