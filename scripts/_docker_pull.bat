@echo off
cd /d "%~dp0\.."
echo == docker compose pull ==
docker compose pull > .docker_pull.log 2>&1
echo == DONE exit_code=%ERRORLEVEL% ==
echo == DONE exit_code=%ERRORLEVEL% == >> .docker_pull.log
