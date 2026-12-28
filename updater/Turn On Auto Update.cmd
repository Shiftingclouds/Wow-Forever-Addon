@echo off
rem From now on, look for a newer Forever Compendium once an hour.
title Forever Compendium
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0updater.ps1" -Mode On
echo.
pause
