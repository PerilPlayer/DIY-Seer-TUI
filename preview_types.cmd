@echo off
cd /d "%~dp0"
".venv\Scripts\python.exe" preview_types.py
if errorlevel 1 pause
