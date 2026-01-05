@echo off
title BTK Chrome Auto Bot - Status
color 0E

echo.
echo ========================================
echo    BTK Chrome Auto Bot Status
echo ========================================
echo.

echo Checking Python processes...
tasklist /fi "imagename eq python.exe" 2>nul | find "python.exe" >nul
if %errorlevel% equ 0 (
    echo [OK] Bot is RUNNING
    echo.
    echo Active Python processes:
    tasklist /fi "imagename eq python.exe" /fo table
) else (
    echo [X] Bot is NOT RUNNING
)

echo.
echo Checking Chrome processes...
tasklist /fi "imagename eq chrome.exe" 2>nul | find "chrome.exe" >nul
if %errorlevel% equ 0 (
    echo [OK] Chrome browser is running
) else (
    echo [X] Chrome browser is not running
)

echo.
echo Checking watchlist.txt...
if exist "watchlist.txt" (
    echo [OK] watchlist.txt found
    echo Domains in watchlist:
    type watchlist.txt
) else (
    echo [X] watchlist.txt not found
)

echo.
echo Checking log file...
if exist "btk_chrome_auto_bot.log" (
    echo [OK] Log file found
    echo Last 5 log entries:
    echo ----------------------------------------
    powershell "Get-Content 'btk_chrome_auto_bot.log' -Tail 5"
    echo ----------------------------------------
) else (
    echo [X] Log file not found
)

echo.
echo Press any key to exit...
pause >nul 