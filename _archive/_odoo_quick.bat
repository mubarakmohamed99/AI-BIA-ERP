@echo off
set DOCKER="C:\Program Files\Docker\Docker\resources\bin\docker.exe"
%DOCKER% restart bia_odoo
C:\Windows\System32\timeout.exe /t 12 /nobreak > nul
echo done
