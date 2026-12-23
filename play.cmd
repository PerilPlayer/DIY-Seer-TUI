@echo off
setlocal EnableExtensions

set "ROOT=%~dp0"
set "VENV=%ROOT%.venv"
set "PY=%VENV%\Scripts\python.exe"

cd /d "%ROOT%"

rem A copied Windows virtual environment can keep paths from the old computer.
rem Validate it before using it and recreate it when it is unavailable.
if exist "%PY%" (
    "%PY%" -c "import sys, textual" >nul 2>&1
    if not errorlevel 1 goto run_game
    echo Existing virtual environment is unavailable. Recreating it...
)

if exist "%VENV%" rmdir /s /q "%VENV%"

where py >nul 2>&1
if not errorlevel 1 (
    py -3 -m venv "%VENV%"
) else (
    where python >nul 2>&1
    if errorlevel 1 (
        echo Python 3 was not found. Install Python 3 and run this file again.
        pause
        exit /b 1
    )
    python -m venv "%VENV%"
)

if not exist "%PY%" (
    echo Failed to create the virtual environment.
    pause
    exit /b 1
)

echo Installing project dependencies...
"%PY%" -m pip install --disable-pip-version-check -r "%ROOT%requirements.txt"
if errorlevel 1 (
    echo Dependency installation failed. Check the network connection and try again.
    pause
    exit /b 1
)

:run_game
"%PY%" -X utf8 "%ROOT%main.py"
set "EXIT_CODE=%ERRORLEVEL%"
if not "%EXIT_CODE%"=="0" pause
exit /b %EXIT_CODE%
