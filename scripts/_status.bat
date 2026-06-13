@echo off
cd /d "%~dp0\.."
echo === installed packages count ===
".venv\Scripts\pip.exe" list --format=freeze > .status_pip.txt 2>&1
for /f %%C in ('type .status_pip.txt ^| find /c /v ""') do echo TOTAL_PACKAGES=%%C
echo.
echo === key packages ===
".venv\Scripts\pip.exe" show tensorflow fastapi streamlit xgboost pandas numpy 2>nul | findstr /B "Name: Version:"
echo.
echo === docker images ===
docker images --format "{{.Repository}}:{{.Tag}} {{.Size}}"
echo.
echo === docker containers ===
docker ps -a --format "{{.Names}} {{.Status}}"
del .status_pip.txt 2>nul
