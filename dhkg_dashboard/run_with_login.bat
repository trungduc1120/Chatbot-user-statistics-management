@echo off
cd /d "C:\Users\trung\Downloads\dhkg_dashboard\dhkg_dashboard"
"C:\Users\trung\Downloads\dhkg_dashboard\venv\Scripts\python.exe" -m streamlit run login.py --server.headless true --server.port 8506 --server.address 0.0.0.0
pause
