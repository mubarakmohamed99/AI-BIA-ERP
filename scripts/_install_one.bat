@echo off
cd /d "%~dp0\.."
".venv\Scripts\pip.exe" install --no-cache-dir --default-timeout=300 --retries 10 %*
