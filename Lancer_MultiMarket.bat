@echo off
setlocal
title MultiMarket - Lancement de la demonstration
pushd "%~dp0" || exit /b 1
set "PYTHONUTF8=1"
if exist ".venv\Scripts\python.exe" (
    set "PYTHON=.venv\Scripts\python.exe"
    goto lancer
)
python -B -c "import sys; sys.exit(sys.version_info < (3,10))" >nul 2>&1
if not errorlevel 1 (
    set "PYTHON=python"
    goto lancer
)
py -3 -c "import sys; sys.exit(sys.version_info < (3,10))" >nul 2>&1
if not errorlevel 1 goto py
echo Python 3.10 ou plus recent est requis. Voir la rubrique Depannage du RunBook.
if /i not "%~1"=="--verifier" start "" "RunBook.html"
set "RESULTAT=1"
goto fin

:py
py -3 -B lancer.py %*
goto resultat

:lancer
"%PYTHON%" -B lancer.py %*

:resultat
set "RESULTAT=%ERRORLEVEL%"

:fin
if not "%RESULTAT%"=="0" if /i not "%~1"=="--verifier" pause
popd
exit /b %RESULTAT%
