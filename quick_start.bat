@echo off
title BTK Bot - Quick Start
color 0A

echo.
echo ========================================
echo    BTK Chrome Auto Bot - Quick Start
echo ========================================
echo.
echo Starting bot in background...
echo.
echo [TIP] Use status_btk_bot.bat to check status
echo [TIP] Use stop_btk_bot.bat to stop bot
echo [TIP] Use restart_btk_bot.bat to restart
echo.

start /min py btk_chrome_auto_bots.py

echo [OK] Bot started in background!
echo.
echo Press any key to exit...
pause >nul 