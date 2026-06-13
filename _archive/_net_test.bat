@echo off
set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_net_out.log

echo === Port 8000 listeners on host === > %OUT%
C:\Windows\System32\netstat.exe -ano | C:\Windows\System32\findstr.exe ":8000" >> %OUT% 2>&1

echo. >> %OUT%
echo === host.docker.internal IP as seen from bia_odoo === >> %OUT%
%DOCKER% exec bia_odoo getent hosts host.docker.internal >> %OUT% 2>&1

echo. >> %OUT%
echo === Try /healthz from bia_odoo (15s timeout) === >> %OUT%
%DOCKER% exec bia_odoo curl -sS -v -m 15 http://host.docker.internal:8000/healthz >> %OUT% 2>&1

echo. >> %OUT%
echo === Try /healthz from bia_postgres (different container, same network) === >> %OUT%
%DOCKER% exec bia_postgres curl -sS -v -m 15 http://host.docker.internal:8000/healthz >> %OUT% 2>&1

echo. >> %OUT%
echo === Try /healthz with explicit docker gateway IP === >> %OUT%
for /f "delims=" %%g in ('%DOCKER% exec bia_odoo sh -c "ip route | awk '/default/ { print $3 }'"') do (
    echo Gateway: %%g >> %OUT%
    %DOCKER% exec bia_odoo curl -sS -v -m 15 http://%%g:8000/healthz >> %OUT% 2>&1
)

echo. >> %OUT%
echo === DONE === >> %OUT%
