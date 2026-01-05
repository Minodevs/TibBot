@echo off
title BTK Chrome Auto Bot - Restart
color 0E

echo.
echo ========================================
echo    BTK Chrome Auto Bot Restarter
echo ========================================
echo.
echo Features:
echo - Chrome browser automation
echo - BTK website queries
echo - Automatic CAPTCHA solving
echo - Telegram notifications
echo - 100%% Automatic detection
echo - Stealth mode enabled
echo.
echo Domains in watchlist: 
if exist "watchlist.txt" (
    type watchlist.txt
) else (
    echo [ERROR] watchlist.txt not found!
)
echo.
echo Check interval: 10 minutes (600 seconds)
echo.
echo Stopping existing bot...
taskkill /f /im python.exe 2>nul
taskkill /f /im chrome.exe 2>nul
echo [OK] Existing processes stopped
echo.
echo Waiting 3 seconds...
timeout /t 3 /nobreak >nul
echo.
echo Starting BTK Chrome Auto Bot...
echo.

py btk_chrome_auto_bots.py

if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Bot failed to restart!
    echo Check the log file: btk_chrome_auto_bot.log
) else (
    echo.
    echo [OK] Bot restarted successfully!
)

echo.
echo Bot stopped. Press any key to exit...
pause >nul 