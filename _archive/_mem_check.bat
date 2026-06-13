@echo off
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_mem.log
echo === systeminfo memory === > %OUT%
C:\Windows\System32\systeminfo.exe | C:\Windows\System32\findstr.exe /C:"Total Physical Memory" /C:"Available Physical Memory" /C:"Virtual Memory" /C:"Page File" >> %OUT% 2>&1

echo. >> %OUT%
echo === Try a tiny pure python === >> %OUT%
cd /d C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP
.\.venv\Scripts\python.exe -c "print('hello'); import sys; print(sys.version)" >> %OUT% 2>&1

echo. >> %OUT%
echo === Try just numpy === >> %OUT%
.\.venv\Scripts\python.exe -c "import numpy; print('numpy', numpy.__version__)" >> %OUT% 2>&1

echo. >> %OUT%
echo === Try sklearn === >> %OUT%
.\.venv\Scripts\python.exe -c "import sklearn; print('sklearn', sklearn.__version__)" >> %OUT% 2>&1

echo. >> %OUT%
echo === DONE === >> %OUT%
