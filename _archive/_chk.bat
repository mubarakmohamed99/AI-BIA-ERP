@echo off
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_chk.log
echo === Python processes === > %OUT%
C:\Windows\System32\tasklist.exe /FI "IMAGENAME eq python.exe" >> %OUT% 2>&1
echo. >> %OUT%
echo === Pip log size and last few lines === >> %OUT%
C:\Windows\System32\find.exe /C /V "" C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_install_tf.log >> %OUT% 2>&1
echo --- last 5 lines --- >> %OUT%
C:\Windows\System32\more.com +50 < C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_install_tf.log >> %OUT% 2>&1
echo. >> %OUT%
echo === Test if TF is importable === >> %OUT%
cd /d C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP
.\.venv\Scripts\python.exe -c "import tensorflow; print('TF', tensorflow.__version__)" >> %OUT% 2>&1
echo === DONE === >> %OUT%
