# How to Add New Domains to BTK Checker Bot

## Method 1: Edit config.json (Recommended)

1. Open `config.json` file
2. Find the `"domains"` section
3. Add new domains to the list

### Example:
```json
"domains": [
    "casinofelix3.co",
    "Nycbahis587.com",
    "Nycbahis585.com",
    "Nycbahis584.com",
    "nycbahis588.com",
    "Nycbahis555.com",
    "Nycbahis583.com",
    "newdomain1.com",    // Add new domain here
    "newdomain2.com"     // Add another domain here
],
```

**Important:** 
- Add a comma after each domain except the last one
- Domain names are case-insensitive
- Don't include `https://` or `http://`

4. Save the file
5. Restart the bot:
   ```
   .\stop.bat
   py btk_official_checker_fixed.py
   ```

## Method 2: Quick Add Script

Create this simple script to add domains:

```python
# add_domain.py
import json

def add_domain(domain):
    with open('config.json', 'r', encoding='utf-8') as f:
        config = json.load(f)
    
    if domain not in config['domains']:
        config['domains'].append(domain)
        
        with open('config.json', 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=4, ensure_ascii=False)
        print(f"✅ Added: {domain}")
    else:
        print(f"⚠️ Already exists: {domain}")

# Usage
domain = input("Enter domain to add: ")
add_domain(domain)
```

## Current Domains Being Monitored:

1. casinofelix3.co
2. Nycbahis587.com
3. Nycbahis585.com
4. Nycbahis584.com
5. nycbahis588.com
6. Nycbahis555.com
7. Nycbahis583.com

## Bot Status Commands:

- **Start bot:** `py btk_official_checker_fixed.py`
- **Stop bot:** `.\stop.bat` or Ctrl+C
- **Check logs:** `Get-Content btk_official_checker.log -Tail 50`

## Notes:
- Bot checks every 3 minutes (configurable in `check_interval_minutes`)
- New domains are checked immediately after restart
- Bot sends Telegram notifications when domain status changes 