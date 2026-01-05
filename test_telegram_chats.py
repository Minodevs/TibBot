#!/usr/bin/env python3
"""
Test Telegram Chat IDs
Bu script hangi chat ID'lerin çalıştığını kontrol eder
"""

import requests

TELEGRAM_BOT_TOKEN = "8479930127:AAEvTUfvgJH2_WroA66RRHeVLxoS6Kkcs_g"
TELEGRAM_CHAT_IDS = [
    "6116484308", 
    "7650014971", 
    "5815545620", 
    "6139194868", 
    "7402119721", 
    "7569355354", 
    "7720437100", 
    "7088842126", 
    "6882718092", 
    "7205466244", 
    "8124135901", 
    "7007506160", 
    "7624017221", 
    "7830979195"
]

def test_chat_id(chat_id):
    """Test if a chat ID is valid"""
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    data = {
        "chat_id": chat_id,
        "text": "🧪 Test message - Bot connection check",
        "parse_mode": "HTML"
    }
    
    try:
        response = requests.post(url, data=data, timeout=10)
        if response.status_code == 200:
            return True, "✅ OK"
        else:
            error_msg = response.json().get("description", "Unknown error")
            return False, f"❌ {error_msg}"
    except Exception as e:
        return False, f"❌ Exception: {e}"

def main():
    print("=" * 60)
    print("🧪 Testing Telegram Chat IDs")
    print("=" * 60)
    print()
    
    valid_chats = []
    invalid_chats = []
    
    for idx, chat_id in enumerate(TELEGRAM_CHAT_IDS, 1):
        print(f"Testing {idx}/{len(TELEGRAM_CHAT_IDS)}: {chat_id}...", end=" ")
        is_valid, message = test_chat_id(chat_id)
        print(message)
        
        if is_valid:
            valid_chats.append(chat_id)
        else:
            invalid_chats.append((chat_id, message))
    
    print()
    print("=" * 60)
    print("📊 SUMMARY")
    print("=" * 60)
    print(f"✅ Valid chats: {len(valid_chats)}/{len(TELEGRAM_CHAT_IDS)}")
    print(f"❌ Invalid chats: {len(invalid_chats)}/{len(TELEGRAM_CHAT_IDS)}")
    print()
    
    if valid_chats:
        print("✅ VALID CHAT IDs:")
        for chat_id in valid_chats:
            print(f"   - {chat_id}")
        print()
    
    if invalid_chats:
        print("❌ INVALID CHAT IDs (users need to /start the bot):")
        for chat_id, error in invalid_chats:
            print(f"   - {chat_id}: {error}")
        print()
        print("💡 To fix: Each user must:")
        print("   1. Open Telegram")
        print("   2. Search for your bot")
        print("   3. Click 'Start' or send /start")

if __name__ == "__main__":
    main()
