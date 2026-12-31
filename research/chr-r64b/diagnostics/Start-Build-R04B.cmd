@echo off
setlocal
title Pixsel Studios - Chromatic Stock Build R04B
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0Build-Gowin-R04B.ps1"
pause
