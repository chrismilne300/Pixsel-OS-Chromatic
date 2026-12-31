@echo off
setlocal
title Pixsel Studios - Chromatic Reference Build R05
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0Build-Gowin-R05.ps1"
pause
