@echo off
REM Double-click launcher — just calls the PowerShell script.
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0start_middleware.ps1"
pause
