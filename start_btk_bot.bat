@echo off
title BTK Chrome Auto Bot - Start
color 0A

echo.
echo ========================================
echo    BTK Chrome Auto Bot Starter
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
echo Starting BTK Chrome Auto Bot...
echo.

py btk_chrome_auto_bots.py

if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Bot failed to start!
    echo Check the log file: btk_chrome_auto_bot.log
) else (
    echo.
    echo [OK] Bot started successfully!
)

echo.
echo Bot stopped. Press any key to exit...
pause >nul 