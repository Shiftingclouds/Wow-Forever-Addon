@echo off
rem Stop fetching farm spots and drops.
title Forever Compendium farm data
cd /d "%~dp0.."
.venv\Scripts\python.exe -m fc_tools.refresh --off
echo.
pause
