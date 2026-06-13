@echo off
set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_status_out.log

echo === docker ps === > %OUT%
%DOCKER% ps >> %OUT% 2>&1

echo. >> %OUT%
echo === port 8000 listeners === >> %OUT%
netstat -ano | findstr ":8000" >> %OUT% 2>&1

echo. >> %OUT%
echo === port 8501 listeners === >> %OUT%
netstat -ano | findstr ":8501" >> %OUT% 2>&1

echo. >> %OUT%
echo === port 8069 listeners === >> %OUT%
netstat -ano | findstr ":8069" >> %OUT% 2>&1

echo. >> %OUT%
echo === DONE === >> %OUT%
