@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if not errorlevel 1 (
  if "%~1"=="" (
    py -3 -B "%~dp0collect_r97_evidence.py"
  ) else (
    py -3 -B "%~dp0collect_r97_evidence.py" --session-path "%~1"
  )
) else (
  if "%~1"=="" (
    python -B "%~dp0collect_r97_evidence.py"
  ) else (
    python -B "%~dp0collect_r97_evidence.py" --session-path "%~1"
  )
)
set "result=%errorlevel%"
if not "%result%"=="0" (
  echo.
  echo Collector did not complete. Read the error above.
  echo If access is denied, use Run as administrator with the SAME Windows account as the build.
  echo Do not change file permissions or security policy to collect evidence.
)
pause
exit /b %result%
