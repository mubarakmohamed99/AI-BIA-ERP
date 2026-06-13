@echo off
cd /d C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_train_rf.log
echo === Stop python (free memory) === > %OUT%
C:\Windows\System32\taskkill.exe /F /IM python.exe /T >> %OUT% 2>&1
C:\Windows\System32\timeout.exe /t 5 /nobreak > nul

echo. >> %OUT%
echo === Free memory now === >> %OUT%
C:\Windows\System32\systeminfo.exe | C:\Windows\System32\findstr.exe /C:"Available Physical Memory" /C:"Virtual Memory: Available" >> %OUT% 2>&1

echo. >> %OUT%
echo === Train RF === >> %OUT%
.\.venv\Scripts\python.exe -m ml.maintenance_rf.train >> %OUT% 2>&1

echo. >> %OUT%
echo === Artifacts produced === >> %OUT%
dir /B ml\_artifacts\v1\maintenance_rf 2>nul >> %OUT% 2>&1

echo. >> %OUT%
echo === DONE === >> %OUT%
