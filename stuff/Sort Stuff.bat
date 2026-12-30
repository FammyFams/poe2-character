@echo off
cd /d "%~dp0"
echo Path of Exile 2 - Stuff
echo.
echo GGG prohibits automatic sorting. Using game input risks account penalties.
echo Open Stuff at 1920x1080. Use tab order 1 2 3 4 5 6, clear search, empty cursor.
echo Keep mouse and keys clear once started. Hold F12 to stop.
echo.
choice /C SMVC /N /M "[S] Stack and sort   [M] Merge stacks only   [V] Preview   [C] Cancel   "
if errorlevel 4 exit /b
if errorlevel 3 (
    python -u organize.py scan
) else if errorlevel 2 (
    python -u organize.py stack
) else (
    python -u organize.py sort
)
pause
