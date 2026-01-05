# TibBot

An automated bot for BTK (Bahis Tahmin Kuruluşu) betting site operations with Chrome automation.

## Features

- 🤖 Automated betting operations
- 🔄 Auto-switch functionality between domains
- 📊 Smart CAPTCHA handling
- 📱 Telegram notifications
- 🔐 Secure credential management
- 📝 Comprehensive logging

## Files

- `btk_chrome_auto_bot.py` - Main bot script
- `smart_captcha.py` - CAPTCHA solving module
- `add_auto_switch.py` - Domain switching functionality
- `watchlist.txt` - Domain watchlist configuration
- `requirements.txt` - Python dependencies

## Quick Start

1. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Run the bot:
   ```bash
   python btk_chrome_auto_bot.py
   ```

   Or use the batch files:
   - `quick_start.bat` - Quick start
   - `start_btk_bot.bat` - Standard start
   - `restart_btk_bot.bat` - Restart bot
   - `stop_btk_bot.bat` - Stop bot
   - `status_btk_bot.bat` - Check status

## Documentation

- [Installation Instructions (Turkish)](KURULUM_TALIMATLARI.md)
- [How to Add Domains](HOW_TO_ADD_DOMAINS.md)
- [Telegram Chat IDs Info](TELEGRAM_CHAT_IDS_INFO.md)
- [Timing Settings](TIMING_SETTINGS.md)
- [CAPTCHA Retry Fix](CAPTCHA_RETRY_FIX.md)

## Requirements

- Python 3.x
- Chrome/Chromium browser
- Selenium WebDriver
- Telegram Bot (for notifications)

## Configuration

Edit the configuration files to customize:
- Domain watchlist in `watchlist.txt`
- Bot settings in the main script
- Timing parameters as documented

## Logs

Bot activity is logged to `btk_chrome_auto_bot.log`

## License

Private repository - All rights reserved
