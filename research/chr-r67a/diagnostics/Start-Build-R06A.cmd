@echo off
setlocal
title Pixsel Studios - Chromatic Identity Build R06A
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0Build-Gowin-R06A.ps1"
pause
