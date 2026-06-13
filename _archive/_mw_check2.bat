@echo off
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_mw_out.log
echo === Waiting 8 seconds for middleware to boot... === > %OUT%
timeout /t 8 /nobreak > nul

echo. >> %OUT%
echo === Port 8000 listeners === >> %OUT%
netstat -ano | findstr ":8000" >> %OUT% 2>&1

echo. >> %OUT%
echo === Hitting middleware /healthz from host === >> %OUT%
powershell -Command "try { (Invoke-WebRequest -Uri http://localhost:8000/healthz -UseBasicParsing -TimeoutSec 5).Content } catch { Write-Host ('ERROR: ' + $_.Exception.Message) }" >> %OUT% 2>&1

echo. >> %OUT%
echo === Hitting middleware /healthz from INSIDE odoo container === >> %OUT%
"C:\Program Files\Docker\Docker\resources\bin\docker.exe" exec bia_odoo curl -s -o - -w "HTTP %%{http_code}" http://host.docker.internal:8000/healthz >> %OUT% 2>&1

echo. >> %OUT%
echo === DONE === >> %OUT%
