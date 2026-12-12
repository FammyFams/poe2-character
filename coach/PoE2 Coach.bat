@echo off
rem PoE2 Coach - stand in town with the game open, then double-click this.
rem It reads your gear/skills/character sheet from the game, Claude writes a "what to improve" report,
rem and the report is pushed to the GitHub Pages site (docs\).
rem   "PoE2 Coach.bat" -Force     skip the must-be-in-town check
rem   "PoE2 Coach.bat" analyze    re-run only the advice on the last capture (no game input)
cd /d "%~dp0"
if /i "%~1"=="analyze" goto analyze
powershell -NoProfile -STA -ExecutionPolicy Bypass -File "%~dp0capture.ps1" %*
if errorlevel 1 goto fail
:analyze
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0analyze.ps1"
if errorlevel 1 goto fail
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0publish.ps1"
if errorlevel 1 goto fail
exit /b 0
:fail
echo.
echo Something went wrong (see above).
pause
