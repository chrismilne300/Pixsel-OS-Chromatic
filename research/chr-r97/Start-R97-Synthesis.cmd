@echo off
setlocal
cd /d "%~dp0"
echo PIXSEL OS / CHROMATIC / R97 SYNTHESIS ONLY
echo Keep Chromatic disconnected. Four isolated compile-only cases.
where py >nul 2>nul
if not errorlevel 1 (
  py -3 -B "%~dp0build_r97.py" synth
) else (
  python -B "%~dp0build_r97.py" synth
)
set "RC=%ERRORLEVEL%"
echo.
echo Close this window, then run Collect-R97-Evidence.cmd.
pause
exit /b %RC%
