@echo off
echo Cleaning up unnecessary exe files...
echo.
echo Please close any running CSP applications first, then press any key to continue...
pause

cd dist
if exist "CSP Customer Manager.exe" (
    del "CSP Customer Manager.exe"
    echo Removed: CSP Customer Manager.exe
)

if exist "CSPApp.exe" (
    del "CSPApp.exe"
    echo Removed: CSPApp.exe
)

echo.
echo Cleanup complete! Only CSPAppFixed.exe remains.
echo.
pause
