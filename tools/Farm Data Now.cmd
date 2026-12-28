@echo off
rem Fetch fresh farm spots and drops now.
title Forever Compendium farm data
cd /d "%~dp0.."
.venv\Scripts\python.exe -m fc_tools.refresh 
echo.
pause
