# BTK Bot Kurulum Talimatları

## Gerekli Yazılımlar

1. **Python 3.8+** kurulmuş olmalı
   - https://python.org adresinden indirin
   - Kurulum sırasında "Add to PATH" seçeneğini işaretleyin

2. **Google Chrome** tarayıcısı kurulmuş olmalı

## Kurulum Adımları

### 1. Dosyaları Çıkarın
- BTK_Bot_Package.zip dosyasını istediğiniz klasöre çıkarın

### 2. Python Kütüphanelerini Kurun
Komut satırını açın ve bot klasörüne gidin, sonra:
```bash
pip install -r requirements.txt
```

### 3. API Anahtarlarını Ayarlayın
`btk_chrome_auto_bot_backup.py` dosyasını not defteri ile açın ve şu değerleri güncelleyin:

```python
# 2captcha API key (zorunlu)
TWOCAPTCHA_API_KEY = "BURAYA_2CAPTCHA_API_ANAHTARINIZI_YAZIN"

# Telegram Bot Token ve Chat ID (isteğe bağlı)
TELEGRAM_BOT_TOKEN = "BURAYA_TELEGRAM_BOT_TOKENINIZI_YAZIN"
TELEGRAM_CHAT_ID = "BURAYA_TELEGRAM_CHAT_ID_YAZIN"
```

**2captcha API Key Alma:**
1. https://2captcha.com sitesine kayıt olun
2. Hesabınıza para yükleyin (minimum $1-2 yeterli)
3. API anahtarınızı alın ve koda yapıştırın

**Telegram Kurulumu (İsteğe Bağlı):**
1. @BotFather'a mesaj atın
2. /newbot komutunu kullanın
3. Bot tokenini alın
4. Botunuza mesaj atın
5. https://api.telegram.org/bot<TOKEN>/getUpdates adresine giderek chat ID'nizi bulun

### 4. Domain Listesi
`watchlist.txt` dosyasını açın ve kontrol etmek istediğiniz domainleri ekleyin:
```
nycbahis703.com
casinofelix3.co
```

### 5. Botu Başlatın
```bash
py btk_chrome_auto_bot_backup.py
```

veya

```bash
quick_start.bat
```

## Bot Komutları

- **Başlat:** `start_btk_bot.bat`
- **Durdur:** `stop_btk_bot.bat`
- **Durum:** `status_btk_bot.bat`
- **Yeniden Başlat:** `restart_btk_bot.bat`

## Ayarlar

Bot dosyasında değiştirebileceğiniz ayarlar:

```python
CHECK_INTERVAL = 60  # Kontrol aralığı (saniye)
MAX_CAPTCHA_RETRIES = 5  # CAPTCHA deneme sayısı
```

## Sorun Giderme

1. **CAPTCHA çözülmüyor:** 2captcha hesabında bakiye kontrol edin
2. **Chrome açılmıyor:** Chrome güncel versiyona güncelleyin
3. **Python modül hatası:** `pip install -r requirements.txt` komutunu tekrar çalıştırın

## Özellikler

✅ Otomatik CAPTCHA çözme (2captcha ile)
✅ Case-sensitive CAPTCHA desteği
✅ Telegram bildirimleri
✅ Detaylı log sistemi
✅ Otomatik yeniden deneme
✅ Human-like davranış
✅ Rate limiting koruması

## İletişim

Herhangi bir sorun yaşarsanız log dosyalarını (`btk_chrome_auto_bot.log`) kontrol edin.

Bot 1 dakikada bir kontrol yapar ve sonuçları hem ekrana hem de log dosyasına yazar. 