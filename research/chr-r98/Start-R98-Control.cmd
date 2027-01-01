@echo off
setlocal
cd /d "%~dp0"
echo PIXSEL OS / CHROMATIC / R98 ROUTING CONTROL - BUILD ONLY
echo Keep Chromatic disconnected. One full place-and-route test.
where py >nul 2>nul
if not errorlevel 1 (
  py -3 -B "%~dp0build_r98.py"
) else (
  python -B "%~dp0build_r98.py"
)
set "RC=%ERRORLEVEL%"
echo.
echo Close this window, then run Collect-R98-Evidence.cmd.
pause
exit /b %RC%
