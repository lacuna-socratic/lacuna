@echo off
rem lacuna on Windows: runs bin/lacuna with whichever Python is installed.
setlocal
set "PY=python"
where py >nul 2>nul && set "PY=py -3"
where python3 >nul 2>nul && set "PY=python3"
%PY% "%~dp0lacuna" %*
