@echo off
title BTK Chrome Auto Bot - Stop
color 0C

echo.
echo ========================================
echo    BTK Chrome Auto Bot Stopper
echo ========================================
echo.

echo Stopping BTK Chrome Auto Bot...
echo.

taskkill /f /im python.exe 2>nul
if %errorlevel% equ 0 (
    echo [OK] Bot stopped successfully
) else (
    echo [X] No bot processes found
)

echo.
echo Stopping Chrome processes...
taskkill /f /im chrome.exe 2>nul
if %errorlevel% equ 0 (
    echo [OK] Chrome stopped
) else (
    echo [X] No Chrome processes found
)

echo.
echo Press any key to exit...
pause >nul 