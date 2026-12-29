@echo off
:: find_game_main.bat - Run as Administrator
:: Finds game_main address for Prominence Standalone POV feature

net session >nul 2>&1
if %errorLevel% neq 0 (
    echo Requesting Administrator privileges...
    powershell -Command "Start-Process '%~f0' -Verb RunAs"
    exit /b
)

cd /d "%~dp0"
powershell.exe -ExecutionPolicy Bypass -NoProfile -File "%~dp0find_game_main.ps1"
