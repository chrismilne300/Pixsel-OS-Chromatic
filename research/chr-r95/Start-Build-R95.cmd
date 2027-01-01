@echo off
setlocal
cd /d "%~dp0"
set "STAGE=%~1"
if not defined STAGE set "STAGE=fpga"
echo PIXSEL OS / CHROMATIC / R95 BUILD ONLY
echo Keep the Chromatic disconnected. No device programming.
where py >nul 2>nul
if not errorlevel 1 (
  py -3 -B "%~dp0build_r95.py" "%STAGE%"
) else (
  python -B "%~dp0build_r95.py" "%STAGE%"
)
set "RC=%ERRORLEVEL%"
echo.
echo Finished. Return the printed R95-build-report.json path and report.
pause
exit /b %RC%
