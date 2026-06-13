@echo off
cd /d "%~dp0\.."
echo == installing requirements (extended timeouts for slow connection) ==
".venv\Scripts\python.exe" -m pip install --default-timeout=120 --retries 5 -r requirements.txt > .install.log 2>&1
echo == DONE exit_code=%ERRORLEVEL% ==
echo == DONE exit_code=%ERRORLEVEL% == >> .install.log
