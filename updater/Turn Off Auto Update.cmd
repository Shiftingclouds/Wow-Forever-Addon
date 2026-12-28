@echo off
rem Stop looking for newer versions.
title Forever Compendium
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0updater.ps1" -Mode Off
echo.
pause
