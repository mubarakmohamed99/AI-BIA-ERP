@echo off
cd /d "%~dp0\.."
echo == docker compose up -d ==
docker compose up -d
echo.
echo == sleeping 25s for services ==
timeout /t 25 /nobreak >nul
echo.
echo == status ==
docker compose ps
