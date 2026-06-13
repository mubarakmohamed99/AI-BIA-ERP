@echo off
cd /d "%~dp0\.."
".venv\Scripts\python.exe" -m streamlit run dashboards\streamlit_app.py --server.port 8501 --server.headless true > .dashboard.log 2>&1
