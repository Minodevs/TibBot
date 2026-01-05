# ⏱️ Bot Zamanlama Ayarları

## 🎯 Güncel Ayarlar

### Ana Kontrol Döngüsü
```python
CHECK_INTERVAL = 360  # 6 dakika (360 saniye)
```

**Açıklama**: Bot tüm domainleri kontrol ettikten sonra **6 dakika** bekler ve tekrar başlar.

### Domainler Arası Bekleme
```python
delay = random.randint(30, 60)  # 30-60 saniye arası rastgele
```

**Açıklama**: Eğer birden fazla domain varsa, her domain kontrolü arasında **30-60 saniye** rastgele bekler.

## 📊 Örnek Senaryo

### Tek Domain (watchlist.txt'de 1 domain):
```
1. Domain kontrolü (CAPTCHA + BTK sorgusu): ~30-60 saniye
2. Bekleme: 6 dakika
3. Tekrar başa dön
```

**Toplam döngü süresi**: ~6.5-7 dakika

### Çoklu Domain (watchlist.txt'de 3 domain):
```
1. Domain-1 kontrolü: ~30-60 saniye
2. Bekleme: 30-60 saniye
3. Domain-2 kontrolü: ~30-60 saniye
4. Bekleme: 30-60 saniye
5. Domain-3 kontrolü: ~30-60 saniye
6. Ana bekleme: 6 dakika
7. Tekrar başa dön
```

**Toplam döngü süresi**: ~9-12 dakika (3 domain için)

## 🛡️ Güvenlik Özellikleri

### 1. Rastgele Bekleme Süreleri
- Domainler arası: 30-60 saniye (rastgele)
- Form submit sonrası: 3-8 saniye (rastgele)
- İnsan benzeri yazma: 0.05-0.2 saniye/karakter (rastgele)

### 2. İnsan Benzeri Davranış
```python
def human_like_typing(element, text):
    # Her karakter için rastgele gecikme
    for char in text:
        element.send_keys(char)
        time.sleep(random.uniform(0.05, 0.2))
    time.sleep(random.uniform(0.5, 1.5))
```

### 3. Mouse Hareketleri
```python
def human_like_mouse_movement():
    # Rastgele mouse hareketleri
    for _ in range(random.randint(2, 5)):
        # Rastgele koordinatlara hareket
```

## ⚙️ Ayarları Değiştirme

### Ana Bekleme Süresini Değiştir
```python
# btk_chrome_auto_bots.py - Satır 51
CHECK_INTERVAL = 360  # İstediğin saniye sayısı

# Örnekler:
# 5 dakika  = 300
# 6 dakika  = 360  ✅ (mevcut)
# 10 dakika = 600
# 15 dakika = 900
```

### Domainler Arası Beklemeyi Değiştir
```python
# btk_chrome_auto_bots.py - Satır 777
delay = random.randint(30, 60)  # Min ve max saniye

# Örnekler:
# Daha hızlı: random.randint(15, 30)
# Mevcut:     random.randint(30, 60)  ✅
# Daha yavaş: random.randint(60, 120)
```

## 📈 Önerilen Ayarlar

### Agresif (Hızlı Tespit)
```python
CHECK_INTERVAL = 180  # 3 dakika
delay = random.randint(15, 30)  # 15-30 saniye
```
⚠️ **Risk**: BTK tarafından fark edilme riski yüksek

### Dengeli (Önerilen) ✅
```python
CHECK_INTERVAL = 360  # 6 dakika
delay = random.randint(30, 60)  # 30-60 saniye
```
✅ **Önerilen**: Hız ve güvenlik dengesi

### Güvenli (Yavaş ama Güvenli)
```python
CHECK_INTERVAL = 600  # 10 dakika
delay = random.randint(60, 120)  # 60-120 saniye
```
🛡️ **Güvenli**: BTK tarafından fark edilme riski düşük

## 🎲 Rastgelelik Neden Önemli?

### Sabit Zamanlama (KÖTÜ ❌)
```
09:00:00 - Kontrol
09:06:00 - Kontrol
09:12:00 - Kontrol
09:18:00 - Kontrol
```
**Sorun**: Pattern çok belirgin, bot olduğu anlaşılır

### Rastgele Zamanlama (İYİ ✅)
```
09:00:00 - Kontrol
09:06:23 - Kontrol
09:12:47 - Kontrol
09:19:05 - Kontrol
```
**Avantaj**: İnsan gibi görünür, tespit edilmesi zor

## 💡 İpuçları

1. **Tek domain için**: 6 dakika yeterli
2. **Çoklu domain için**: Domainler arası bekleme otomatik ekleniyor
3. **Gece saatlerinde**: Daha uzun bekleme kullanabilirsin
4. **Kritik saatlerde**: Daha kısa bekleme kullanabilirsin
5. **Test ederken**: Kısa süre kullan, sonra normale dön

## 🔄 Mevcut Ayar Özeti

✅ **Ana bekleme**: 6 dakika (360 saniye)
✅ **Domainler arası**: 30-60 saniye (rastgele)
✅ **Form submit sonrası**: 3-8 saniye (rastgele)
✅ **Sayfa değişimi**: Max 15 saniye
✅ **İnsan benzeri yazma**: Aktif
✅ **Rastgele mouse hareketi**: Aktif

**Sonuç**: Bot doğal ve güvenli bir şekilde çalışıyor! 🎯
