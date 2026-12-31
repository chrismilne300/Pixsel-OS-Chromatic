@echo off
setlocal
title Pixsel Studios - Chromatic Diagnostics R04
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0Scan-R04.ps1"
pause
