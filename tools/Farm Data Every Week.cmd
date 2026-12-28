@echo off
rem From now on, fetch fresh farm spots and drops once a week.
title Forever Compendium farm data
cd /d "%~dp0.."
.venv\Scripts\python.exe -m fc_tools.refresh --on weekly
echo.
pause
