@echo off
chcp 65001 >nul
title C Drive Cleaner
cd /d "%~dp0"

echo ========================================
echo       C Drive Cleaner Tool
echo ========================================
echo.
echo Starting...
echo.

start "" "C:\Users\Administrator\AppData\Local\Programs\Python\Python310\pythonw.exe" "%~dp0main.py"

echo.
echo Done! Application window should open now.
echo Tip: For full cleanup access, right-click this file
echo      and select "Run as administrator".
echo.
timeout /t 3 /nobreak >nul
