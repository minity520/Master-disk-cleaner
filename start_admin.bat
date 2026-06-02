@echo off
chcp 65001 >nul
title C Drive Cleaner (Admin)
cd /d "%~dp0"

echo ========================================
echo    C Drive Cleaner (Admin Mode)
echo ========================================
echo.
echo Requesting admin privileges...
echo.

powershell.exe -Command "Start-Process -FilePath 'C:\Users\Administrator\AppData\Local\Programs\Python\Python310\pythonw.exe' -ArgumentList '%~dp0main.py' -Verb RunAs"

echo.
echo If a UAC prompt appeared, click "Yes" to proceed.
echo.
timeout /t 2 /nobreak >nul
