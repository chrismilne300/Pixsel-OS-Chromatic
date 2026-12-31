@echo off
setlocal
title Pixsel Studios - Chromatic Stock Build R04A
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0Build-Gowin-R04A.ps1"
pause
