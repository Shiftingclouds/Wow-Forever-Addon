@echo off
rem Starts the Wowhead opener for Forever Compendium. Close the window it opens to stop it.
title Wowhead opener (Forever Compendium)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0wowhead-opener.ps1"
