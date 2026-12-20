@echo off
setlocal
chcp 65001 >nul
set "PYTHONUTF8=1"
set "PYTHONPATH=%~dp0;%PYTHONPATH%"
if defined PYTHON_BIN goto configured
py -3 --version >nul 2>nul
if not errorlevel 1 goto launcher
set "PYTHON_BIN=python"
goto configured
:launcher
if "%~1"=="" (py -3 -m kampus.gui) else (py -3 -m kampus.cli %*)
exit /b %errorlevel%
:configured
if "%~1"=="" ("%PYTHON_BIN%" -m kampus.gui) else ("%PYTHON_BIN%" -m kampus.cli %*)
exit /b %errorlevel%
