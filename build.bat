@echo off
REM Build script for Windows
pip install -r requirements.txt
pyinstaller --onefile --noconsole --name "CSP Customer Manager" main.py
echo.
echo Build finished. Check the dist\ folder for CSP Customer Manager.exe
pause
