@echo off
setlocal
title Pixsel Studios - Chromatic USB Diagnostics R02
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0Scan-R02.ps1"
pause
