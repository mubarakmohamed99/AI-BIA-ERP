@echo off
REM Convenience: start middleware and Streamlit in one double-click.
echo === Starting middleware ===
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0start_middleware.ps1"
echo.
echo === Starting Streamlit ===
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0start_streamlit.ps1"
echo.
echo Both services launched. You can close this window.
pause
