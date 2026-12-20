@echo off
cd /d "%~dp0"
echo Path of Exile 2 - Stuff
echo.
echo GGG prohibits automatic sorting. Using game input risks account penalties.
echo Open Stuff at 1920x1080. Use tab order 1 2 3 4, clear search, empty cursor.
echo Keep mouse and keys clear once started. Hold F12 to stop.
echo.
choice /C SVC /N /M "[S] Scan and sort   [V] Scan and preview only   [C] Cancel   "
if errorlevel 3 exit /b
if errorlevel 2 (
    python -u organize.py scan
) else (
    python -u organize.py sort
)
pause
