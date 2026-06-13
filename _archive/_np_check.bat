@echo off
cd /d C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP
.\.venv\Scripts\python.exe -m pip show neuralprophet 2>&1 > _np.log
echo --- >> _np.log
.\.venv\Scripts\python.exe -c "import prophet; print('prophet OK', prophet.__version__)" 2>&1 >> _np.log
