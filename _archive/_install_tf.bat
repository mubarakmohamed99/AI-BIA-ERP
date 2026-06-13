@echo off
cd /d C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP
echo Installing tensorflow (this may take 3-5 minutes and ~500 MB)... > _install_tf.log
.\.venv\Scripts\python.exe -m pip install tensorflow-cpu --upgrade --no-cache-dir >> _install_tf.log 2>&1
echo Exit code: %ERRORLEVEL% >> _install_tf.log
