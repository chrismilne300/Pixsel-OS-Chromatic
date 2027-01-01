@echo off
setlocal
title Pixsel OS - Cartridge Manager R92
pushd "%~dp0" || exit /b 1
py -3 -c "import sys;sys.exit(sys.version_info < (3,10))" >nul 2>&1
if not errorlevel 1 (
  py -3 -B manager.py
  goto done
)
python -c "import sys;sys.exit(sys.version_info < (3,10))" >nul 2>&1
if not errorlevel 1 (
  python -B manager.py
  goto done
)
echo This manager needs Python 3.10 or newer with the standard Windows launcher.
echo Install from https://www.python.org/downloads/windows/ and then reopen this file.
pause
goto finish
:done
if errorlevel 1 pause
:finish
popd
endlocal
