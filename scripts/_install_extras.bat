@echo off
cd /d "%~dp0\.."
set PIP=.venv\Scripts\pip.exe
set OPTS=--no-cache-dir --default-timeout=300 --retries 10
set LOG=.extras.log

echo === kaggle (latest) === > %LOG%
"%PIP%" install %OPTS% kaggle >> %LOG% 2>&1
echo KAGGLE_EXIT=%ERRORLEVEL% >> %LOG%

echo === prophet === >> %LOG%
"%PIP%" install %OPTS% prophet >> %LOG% 2>&1
echo PROPHET_EXIT=%ERRORLEVEL% >> %LOG%

echo === DONE === >> %LOG%
echo EXTRAS_DONE >> %LOG%
