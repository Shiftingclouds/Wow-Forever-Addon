@echo off
rem Look for a newer Forever Compendium once, and install it.
title Forever Compendium
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0updater.ps1" -Mode Now
echo.
pause
