@echo off
cd /d C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP
set OUT=C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP\_pkg.log

echo === Packages installed === > %OUT%
.\.venv\Scripts\python.exe -m pip list 2>&1 | C:\Windows\System32\findstr.exe /I "xgboost scikit tensorflow keras prophet neural matplotlib seaborn" >> %OUT% 2>&1

echo. >> %OUT%
echo === Dataset previews === >> %OUT%
.\.venv\Scripts\python.exe -c "import pandas as pd; df=pd.read_csv('data/raw/predictive_maintenance/predictive_maintenance.csv'); print('PRED_MAINT:', df.shape); print(df.columns.tolist()); print(df.head(3).to_string()); print()" >> %OUT% 2>&1

.\.venv\Scripts\python.exe -c "import pandas as pd; df=pd.read_csv('data/raw/online_shoppers/online_shoppers_intention.csv'); print('SHOPPERS:', df.shape); print(df.columns.tolist()); print(df.head(3).to_string()); print()" >> %OUT% 2>&1

.\.venv\Scripts\python.exe -c "import pandas as pd; df=pd.read_csv('data/raw/superstore/train.csv', encoding='latin-1'); print('SUPERSTORE:', df.shape); print(df.columns.tolist()); print(df.head(3).to_string())" >> %OUT% 2>&1

echo. >> %OUT%
echo === DONE === >> %OUT%
