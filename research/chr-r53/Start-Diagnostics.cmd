@echo off
setlocal
title Pixsel Studios - Chromatic USB Diagnostics R01
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0PixselChromaticDiagnostics.ps1"
if errorlevel 1 (
  echo.
  echo Diagnostic stopped with an error. Please send a screenshot.
)
pause
