@echo off
REM Double-click launcher — calls the PowerShell script.
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0start_streamlit.ps1"
pause
