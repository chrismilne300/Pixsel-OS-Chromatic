@echo off
setlocal
cd /d "%~dp0"
set "EXP=%~1"
if not defined EXP set "EXP=A"
echo PIXSEL OS / CHROMATIC / R96 BUILD ONLY
echo Keep the Chromatic disconnected. No hardware programming.
echo Experiment %EXP% - run A first. B only after reviewing A.
where py >nul 2>nul
if not errorlevel 1 (
  py -3 -B "%~dp0build_r96.py" "%EXP%"
) else (
  python -B "%~dp0build_r96.py" "%EXP%"
)
set "RC=%ERRORLEVEL%"
echo.
echo Build attempt finished. Close this window, then run Collect-R96-Evidence.cmd.
pause
exit /b %RC%
