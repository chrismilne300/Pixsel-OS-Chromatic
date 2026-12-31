@echo off
setlocal
title Pixsel Studios - Chromatic Identity Build R09
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0Build-Gowin-R09.ps1"
pause
