@echo off
setlocal
title Pixsel Studios - Chromatic FPGA programmer inventory
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0Collect-Programmer-Inventory.ps1"
pause
