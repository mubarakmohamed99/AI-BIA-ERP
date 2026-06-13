@echo off
cd /d "%~dp0\.."
set KAGGLE=.venv\Scripts\kaggle.exe
set LOG=.kaggle.log

mkdir data\raw\rossmann 2>nul

echo === Rossmann Store Sales (download zip) === >> %LOG%
"%KAGGLE%" competitions download -c rossmann-store-sales -p data/raw/rossmann >> %LOG% 2>&1
echo ROSS_DL_EXIT=%ERRORLEVEL% >> %LOG%

echo === Unzip === >> %LOG%
powershell -Command "Get-ChildItem 'data/raw/rossmann/*.zip' | ForEach-Object { Expand-Archive -Path $_.FullName -DestinationPath 'data/raw/rossmann' -Force; Remove-Item $_.FullName }" >> %LOG% 2>&1
echo UNZIP_EXIT=%ERRORLEVEL% >> %LOG%

echo === Files === >> %LOG%
dir /b data\raw\rossmann >> %LOG%
echo ROSS_DONE >> %LOG%

echo.
echo === files in data/raw/rossmann ===
dir /b data\raw\rossmann
