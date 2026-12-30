@echo off
setlocal
title MultiMarket - Arret
powershell.exe -NoProfile -File "%~dp0Stop.ps1"
set "RESULTAT=%ERRORLEVEL%"
pause
exit /b %RESULTAT%
