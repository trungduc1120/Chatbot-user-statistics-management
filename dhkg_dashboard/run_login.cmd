@echo off
setlocal
cd /d "C:\Users\trung\Downloads\dhkg_dashboard\dhkg_dashboard"

if "%~1"=="" (
    set "TARGET=app.py"
) else (
    set "TARGET=%~1"
)

echo Starting %TARGET%...
"C:\Users\trung\Downloads\dhkg_dashboard\venv\Scripts\python.exe" -m streamlit run "%TARGET%" --server.headless true --server.port 8506 --server.address 0.0.0.0
pause

cd /d "C:\Users\trung\Downloads\dhkg_dashboard\dhkg_dashboard"
"C:\Users\trung\Downloads\dhkg_dashboard\venv\Scripts\python.exe" -m streamlit run app.py --server.headless true --server.port 8507 --server.address 0.0.0.0

cd /d "C:\Users\trung\Downloads\dhkg_dashboard\dhkg_dashboard"
"C:\Users\trung\Downloads\dhkg_dashboard\venv\Scripts\python.exe" -m streamlit run login.py --server.headless true --server.port 8506 --server.address 0.0.0.0