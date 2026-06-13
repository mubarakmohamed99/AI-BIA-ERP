@echo off
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_pf_out.log

echo === Pagefile (wmic) === > %OUT%
wmic pagefile list /format:list >> %OUT% 2>&1

echo. >> %OUT%
echo === Pagefile setting (wmic) === >> %OUT%
wmic pagefileset list /format:list >> %OUT% 2>&1

echo. >> %OUT%
echo === System info commit === >> %OUT%
systeminfo | findstr /C:"Virtual Memory" /C:"Total Physical Memory" /C:"Available Physical Memory" >> %OUT% 2>&1

echo. >> %OUT%
echo === DONE === >> %OUT%
