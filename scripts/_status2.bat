@echo off
cd /d "%~dp0\.."
echo === pip list FULL ===
".venv\Scripts\pip.exe" list
echo.
echo === pip check ===
".venv\Scripts\pip.exe" check
