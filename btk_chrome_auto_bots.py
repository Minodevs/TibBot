#!/usr/bin/env python3
"""
BTK Chrome Auto Bot - BTK-Only sürüm
- Sadece BTK sorgusu ile engel tespiti (Direct Access tamamen KAPALI)
- watchlist.txt içindeki domaini, BLOCKED bulunursa otomatik +1 arttırır (nycbahis710 -> nycbahis711)
- Undetected Chrome + 2captcha JSON API + (opsiyonel) yerel OCR/CapMonster
"""

import io
import time
import base64
import requests
import re
import logging
import os
import ssl
from datetime import datetime
from typing import List
import random

# SSL fix
os.environ['REQUESTS_CA_BUNDLE'] = ''
ssl._create_default_https_context = ssl._create_unverified_context

from PIL import Image, ImageOps, ImageFilter
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import StaleElementReferenceException
from concurrent.futures import ThreadPoolExecutor, as_completed
from smart_captcha import SmartCaptcha

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('btk_chrome_auto_bot.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# ====== AYARLAR ======
TELEGRAM_BOT_TOKEN = "8479930127:AAEvTUfvgJH2_WroA66RRHeVLxoS6Kkcs_g"
TELEGRAM_CHAT_IDS = ["6116484308", "7650014971", "5815545620", "6139194868", "7402119721", "7569355354", "7720437100", "7088842126", "6882718092", "7205466244", "8124135901", "7007506160", "7624017221", "7830979195"]
TWOCAPTCHA_API_KEY = "269fd983b48afbcd3d5386dd14f7db34"
BTK_URL = "https://internet.btk.gov.tr/sitesorgu/"
WATCHLIST_FILE = "watchlist.txt"
CHECK_INTERVAL = 360  # 6 dakika (daha doğal görünmesi için)

# Hybrid CAPTCHA Configuration
CAPMONSTER_KEY = os.getenv("CAPMONSTER_KEY", "")   # CapMonster Cloud (opsiyonel)
CAPSOLVER_KEY = os.getenv("CAPSOLVER_KEY", "")     # CapSolver (opsiyonel)
USE_LOCAL_OCR = True                               # Tesseract varsa True

class BTKChromeAutoBot:
    def __init__(self):
        self.driver = None
        self.w = None
        self.setup_chrome()

        # Smart CAPTCHA helper (kendi modülün)
        self.captcha_iq = SmartCaptcha(
            two_api_key=TWOCAPTCHA_API_KEY,
            capmonster_key=os.getenv("CAPMONSTER_KEY", ""),
            use_local_ocr=True,
            manual_review_seconds=0,
            store_dir="captchas",
            db_path="captcha_store.db",
            logger=logger.info
        )

        self.send_telegram_message(
            "🤖 BTK Chrome Auto Bot Started (BTK-Only)\n"
            "🌐 Undetected Chrome + Smart CAPTCHA\n"
            "🧩 Smart IQ Implementation\n"
            "📱 Telegram Notifications Enabled\n"
            "⛔ Direct Access: DISABLED"
        )

    # --------- Genel yardımcılar ---------
    def setup_chrome(self):
        """Setup Chrome browser with basic stealth options"""
        try:
            opt = uc.ChromeOptions()
            opt.add_argument("--disable-blink-features=AutomationControlled")
            opt.add_argument("--no-sandbox")
            opt.add_argument("--disable-dev-shm-usage")
            opt.add_argument("--disable-gpu")
            opt.add_argument("--ignore-certificate-errors")
            opt.add_argument("--ignore-ssl-errors")
            opt.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
            opt.add_argument("--window-size=1366,768")

            try:
                # Force version 141 to match installed Chrome
                self.driver = uc.Chrome(options=opt, version_main=141)
                logger.info("✅ Undetected Chrome browser started successfully")
            except Exception as e:
                logger.warning(f"⚠️ Undetected Chrome failed: {e}")
                logger.info("🔄 Falling back to regular Chrome...")
                from selenium import webdriver
                from selenium.webdriver.chrome.options import Options
                
                # Convert to regular Chrome options
                regular_opt = Options()
                for arg in opt.arguments:
                    regular_opt.add_argument(arg)
                
                self.driver = webdriver.Chrome(options=regular_opt)
                logger.info("✅ Regular Chrome browser started successfully (fallback)")

            self.driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
                "source": "Object.defineProperty(navigator, 'webdriver', {get: () => undefined,});"
            })
            self.driver.set_window_size(1366, 768)
            self.driver.set_page_load_timeout(30)
            self.driver.set_script_timeout(30)

            # WebDriverWait kısa adı
            self.w = WebDriverWait(self.driver, 20)

        except Exception as e:
            logger.error(f"❌ Failed to start Chrome: {e}")
            raise

    def send_telegram_message(self, message: str):
        """Send message to Telegram"""
        success_count = 0
        failed_count = 0
        try:
            for chat_id in TELEGRAM_CHAT_IDS:
                url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
                data = {
                    "chat_id": chat_id,
                    "text": message,
                    "parse_mode": "HTML"
                }
                response = requests.post(url, data=data, timeout=10)
                if response.status_code == 200:
                    success_count += 1
                else:
                    failed_count += 1
                    # Only log chat not found as warning, not error
                    if "chat not found" in response.text.lower():
                        logger.warning(f"⚠️ Chat {chat_id} not found (user needs to /start the bot)")
                    else:
                        logger.error(f"❌ Telegram error for {chat_id}: {response.text}")
            
            if success_count > 0:
                logger.info(f"✅ Telegram message sent to {success_count}/{len(TELEGRAM_CHAT_IDS)} chats")
            if failed_count > 0:
                logger.warning(f"⚠️ {failed_count} chats failed (users need to /start the bot)")
        except Exception as e:
            logger.error(f"❌ Telegram error: {e}")

    def find_element_with_selectors(self, selectors):
        """Find element using multiple selectors"""
        for selector in selectors:
            try:
                if selector.startswith("//"):
                    element = WebDriverWait(self.driver, 10).until(
                        EC.presence_of_element_located((By.XPATH, selector))
                    )
                else:
                    element = WebDriverWait(self.driver, 10).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, selector))
                    )
                logger.info(f"    ✅ Found element with selector: {selector}")
                return element
            except:
                continue
        return None

    def human_like_typing(self, element, text):
        """Type text like a human with random delays between characters"""
        element.clear()
        for char in text:
            element.send_keys(char)
            time.sleep(random.uniform(0.05, 0.2))
        time.sleep(random.uniform(0.5, 1.5))

    def human_like_delay(self, min_seconds=1, max_seconds=3):
        delay = random.uniform(min_seconds, max_seconds)
        time.sleep(delay)
        return delay

    def human_like_mouse_movement(self):
        """Simulate human-like mouse movements (opsiyonel)"""
        try:
            window_size = self.driver.get_window_size()
            width = window_size['width']
            height = window_size['height']
            for _ in range(random.randint(2, 5)):
                x = random.randint(100, width - 100)
                y = random.randint(100, height - 100)
                self.driver.execute_script(f"""
                    var event = new MouseEvent('mousemove', {{
                        'view': window, 'bubbles': true, 'cancelable': true,
                        'clientX': {x}, 'clientY': {y}
                    }});
                    document.dispatchEvent(event);
                """)
                time.sleep(random.uniform(0.1, 0.3))
        except:
            pass

    def debug_page(self, domain: str, step: str):
        """Debug function to save page source and screenshot"""
        try:
            with open(f"debug_{domain}_{step}.html", "w", encoding="utf-8") as f:
                f.write(self.driver.page_source)
            self.driver.save_screenshot(f"debug_{domain}_{step}.png")
            logger.info(f"    🔍 Debug saved: debug_{domain}_{step}.html and debug_{domain}_{step}.png")
        except Exception as e:
            logger.error(f"    ❌ Debug save failed: {e}")

    # --------- CAPTCHA yardımcıları ---------
    def local_ocr_guess(self, image_b64: str) -> str | None:
        """Yerel OCR ile hızlı tahmin"""
        try:
            try:
                import pytesseract
            except ImportError:
                logger.info("    (local OCR skip) pytesseract not installed")
                return None

            img_bytes = base64.b64decode(image_b64)
            img = Image.open(io.BytesIO(img_bytes)).convert("L")
            if img.width < 160:
                img = img.resize((img.width*2, img.height*2), Image.Resampling.LANCZOS)
            img = ImageOps.autocontrast(img, cutoff=2)
            img = img.filter(ImageFilter.SHARPEN)

            cfg = "--psm 7 --oem 3 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
            raw = pytesseract.image_to_string(img, config=cfg)
            guess = raw.strip()
            if 5 <= len(guess) <= 6:
                logger.info(f"    ⚡ Local OCR guess: {guess!r}")
                return guess
            return None
        except Exception as e:
            logger.info(f"    (local OCR skip) {e}")
            return None

    def capmonster_solve(self, image_b64: str) -> str | None:
        """CapMonster Cloud ile AI çözüm"""
        if not CAPMONSTER_KEY:
            return None
        try:
            r = requests.post(
                "https://api.capmonster.cloud/createTask", json={
                    "clientKey": CAPMONSTER_KEY,
                    "task": {
                        "type": "ImageToTextTask",
                        "body": image_b64,
                        "recognitionLanguages": ["en"],
                        "isCaseSensitive": True
                    }
                }, timeout=15
            )
            task_id = r.json().get("taskId")
            if not task_id:
                logger.error(f"    ❌ CapMonster createTask: {r.text}")
                return None

            for _ in range(70):  # ~21 sn
                time.sleep(0.3)
                rr = requests.post("https://api.capmonster.cloud/getTaskResult",
                    json={"clientKey": CAPMONSTER_KEY, "taskId": task_id}, timeout=15)
                jj = rr.json()
                if jj.get("status") == "ready":
                    text = jj.get("solution", {}).get("text", "")
                    sol = text.strip()
                    logger.info(f"    ⚡ CapMonster solved: {sol!r}")
                    return sol
            logger.warning("    ⏳ CapMonster timeout")
            return None
        except Exception as e:
            logger.error(f"    ❌ CapMonster error: {e}")
            return None

    def solve_captcha_2captcha_json(self, image_b64: str):
        """
        2captcha JSON API (createTask/getTaskResult)
        Dönüş: (task_id, solution) — case KORUNUR
        """
        try:
            create = requests.post(
                "https://api.2captcha.com/createTask",
                json={
                    "clientKey": TWOCAPTCHA_API_KEY,
                    "task": {
                        "type": "ImageToTextTask",
                        "body": image_b64,
                        "phrase": False,
                        "case": True,
                        "numeric": 0,
                        "math": False,
                        "minLength": 5,
                        "maxLength": 6,
                        "comment": "Enter exactly as shown (case sensitive)."
                    },
                    "languagePool": "en"
                },
                timeout=30
            )
            cj = create.json()
            if cj.get("errorId"):
                logger.error(f"    ❌ 2captcha createTask error: {cj}")
                return None, None

            task_id = cj.get("taskId")
            logger.info(f"    📤 2captcha createTask ok, taskId={task_id}")

            deadline = time.time() + 60
            while time.time() < deadline:
                time.sleep(1)
                res = requests.post(
                    "https://api.2captcha.com/getTaskResult",
                    json={"clientKey": TWOCAPTCHA_API_KEY, "taskId": task_id},
                    timeout=30
                ).json()

                if res.get("errorId"):
                    logger.error(f"    ❌ getTaskResult error: {res}")
                    return task_id, None

                if res.get("status") == "ready":
                    raw = (res.get("solution") or {}).get("text", "")
                    sol = re.sub(r'[^A-Za-z0-9]', '', raw).strip()
                    logger.info(f"    ✅ 2captcha (JSON) solved: {sol!r}")
                    return task_id, sol

            logger.error("    ❌ 2captcha (JSON) timeout")
            return task_id, None

        except Exception as e:
            logger.error(f"    ❌ 2captcha (JSON) failed: {e}")
            return None, None

    def report_good_captcha_json(self, task_id: str):
        if not task_id: return
        try:
            requests.post("https://api.2captcha.com/reportCorrect",
                json={"clientKey": TWOCAPTCHA_API_KEY, "taskId": task_id}, timeout=15)
            logger.info(f"    ✅ reportCorrect sent for {task_id}")
        except Exception as e:
            logger.warning(f"    ⚠️ reportCorrect failed: {e}")

    def report_bad_captcha_json(self, task_id: str):
        if not task_id: return
        try:
            requests.post("https://api.2captcha.com/reportIncorrect",
                json={"clientKey": TWOCAPTCHA_API_KEY, "taskId": task_id}, timeout=15)
            logger.info(f"    🚩 reportIncorrect sent for {task_id}")
        except Exception as e:
            logger.warning(f"    ⚠️ reportIncorrect failed: {e}")

    # --------- BTK sayfası ile etkileşim ---------
    def get_captcha_image_from_current_page(self) -> str | None:
        """Sayfadan CAPTCHA görselini alır (base64)"""
        try:
            captcha_img = None
            captcha_selectors = [
                'img[src*="captcha"]',
                'img[alt*="Güvenlik"]',
                'img[alt*="Captcha"]',
                'img[src*="güvenlik"]',
                'img[alt*="Security"]'
            ]
            for selector in captcha_selectors:
                try:
                    captcha_img = WebDriverWait(self.driver, 10).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, selector))
                    )
                    logger.info(f"    ✅ Found CAPTCHA image with selector: {selector}")
                    break
                except:
                    continue

            if not captcha_img:
                logger.error("    ❌ Could not find CAPTCHA image element on current page")
                return None

            WebDriverWait(self.driver, 10).until(
                lambda d: captcha_img.size['width'] > 50 and captcha_img.size['height'] > 20
            )

            png = captcha_img.screenshot_as_png
            img = Image.open(io.BytesIO(png)).convert("L")
            if img.width < 160:
                img = img.resize((img.width*2, img.height*2), Image.Resampling.LANCZOS)
            buf = io.BytesIO(); img.save(buf, format="PNG")
            captcha_b64 = base64.b64encode(buf.getvalue()).decode()

            logger.info(f"    📸 CAPTCHA element screenshot taken and processed")
            return captcha_b64

        except Exception as e:
            logger.error(f"    ❌ Could not get CAPTCHA image from current page: {e}")
            return None

    def submit_form_on_current_page(self, domain: str, captcha_text: str) -> bool:
        """BTK formunu (aynı sayfada) doldurup gönderir"""
        try:
            domain_input = self.find_element_with_selectors([
                "input[name='deger']",
                "input[type='text']",
                "#domain",
                "input[placeholder*='domain']"
            ])
            captcha_input = self.find_element_with_selectors([
                "#security_code",
                "input[placeholder*='Güvenlik']",
                "input[aria-label*='Güvenlik']",
                "input[name*='captcha']"
            ])
            submit_button = self.find_element_with_selectors([
                "#submit1",
                "button[type='submit']",
                "input[type='submit']",
                "//button[contains(text(), 'Sorgula')]"
            ])

            if not all([domain_input, captcha_input, submit_button]):
                logger.error("    ❌ Could not find all form elements on current page")
                self.debug_page(domain, "submit_button_not_found_current_page")
                return False

            # Domain doldur
            try:
                domain_input.clear()
                time.sleep(1)
                domain_input.send_keys(domain)
                time.sleep(1)
                logger.info(f"    ✅ Domain filled: {domain}")
            except Exception as e:
                logger.error(f"    ❌ Could not fill domain input on current page: {e}")
                return False

            # CAPTCHA doldur (SmartCaptcha helper case preservation)
            try:
                SmartCaptcha.fill_captcha_preserving_case(self.driver, captcha_input, captcha_text, logger.info)
                logger.info(f"    ✅ CAPTCHA filled (original case): {captcha_text}")
            except Exception as e:
                logger.error(f"    ❌ Could not fill CAPTCHA input on current page: {e}")
                return False

            # Gönder
            try:
                # Sayfa değişimini izlemek için önceki URL'yi kaydet
                old_page_source = self.driver.page_source
                
                self.driver.execute_script("arguments[0].click();", submit_button)
                logger.info(f"    ✅ Submit button clicked on current page")

                # Sayfa değişimini bekle
                logger.info(f"    ⏳ Waiting for page to change...")
                time.sleep(2)
                
                # Sayfa değişene kadar bekle (max 15 saniye)
                for i in range(15):
                    time.sleep(1)
                    new_page_source = self.driver.page_source
                    if new_page_source != old_page_source:
                        logger.info(f"    ✅ Page changed after {i+3} seconds")
                        break
                    if i == 14:
                        logger.warning(f"    ⚠️ Page did not change after 15 seconds")
                
                # Ek bekleme süresi
                time.sleep(3)

                page_source = self.driver.page_source
                current_url = self.driver.current_url

                logger.info(f"    🔍 DEBUG: Current URL: {current_url}")
                logger.info(f"    🔍 DEBUG: Page contains 'İlgili Kararlar': {'İlgili Kararlar' in page_source}")
                logger.info(f"    🔍 DEBUG: Page contains 'Site Bilgileri': {'Site Bilgileri' in page_source}")
                logger.info(f"    🔍 DEBUG: Page contains 'Güvenlik Kodu': {'Güvenlik Kodu' in page_source}")
                logger.info(f"    🔍 DEBUG: Page contains domain '{domain}': {domain.lower() in page_source.lower()}")

                if "internet.btk.gov.tr" not in current_url:
                    logger.warning(f"    ⚠️ Redirected away from BTK website")
                    return False

                # Önce form sayfasında olup olmadığımızı kontrol et
                if "Güvenlik Kodu" in page_source and "IP/Domain giriniz" in page_source:
                    try:
                        domain_value = self.driver.find_element(By.CSS_SELECTOR, "input[name='deger']").get_attribute("value")
                        logger.info(f"    🔍 DEBUG: Domain field value: '{domain_value}'")
                        if domain_value == domain:
                            logger.warning(f"    ⚠️ Still on form page with domain - CAPTCHA incorrect ({captcha_text})")
                            return False
                        else:
                            logger.info(f"    ✅ Form submitted successfully - domain field cleared")
                            return True
                    except:
                        logger.warning(f"    ⚠️ Still on form page - CAPTCHA incorrect ({captcha_text})")
                        return False

                # Sonuç sayfası kontrolü
                if "İlgili Kararlar" in page_source:
                    logger.info(f"    ✅ Results page detected - form submitted successfully")
                    return True

                # Eğer domain sonuçlarda varsa ve form sayfası değilse
                if domain.lower() in page_source.lower():
                    logger.info(f"    ✅ Domain found in results - form submitted successfully")
                    return True

                logger.info(f"    ✅ Form submitted successfully (CAPTCHA: {captcha_text})")
                return True

            except Exception as e:
                logger.error(f"    ❌ Could not submit form on current page: {e}")
                return False

        except Exception as e:
            logger.error(f"    ❌ Form submission failed on current page: {e}")
            return False

    def solve_captcha_with_retry(self, domain: str) -> bool:
        """CAPTCHA çöz ve BTK formunu başarıyla submit edene kadar dene (max 3 deneme)"""
        logger.info("    🌐 Navigating to BTK website...")
        self.driver.get(BTK_URL)
        time.sleep(5)
        WebDriverWait(self.driver, 20).until(EC.presence_of_element_located((By.TAG_NAME, "body")))
        logger.info("    ✅ BTK website loaded")

        MAX_ATTEMPTS = 3  # Maksimum 3 deneme
        attempt = 0
        while attempt < MAX_ATTEMPTS:
            attempt += 1
            try:
                logger.info(f"    🔐 CAPTCHA attempt {attempt}/{MAX_ATTEMPTS} for {domain}")

                captcha_b64 = self.get_captcha_image_from_current_page()
                if not captcha_b64:
                    logger.error("    ❌ Could not get CAPTCHA image")
                    time.sleep(2)
                    continue

                # 1) hızlı yerel OCR
                solution = None
                if USE_LOCAL_OCR:
                    solution = self.local_ocr_guess(captcha_b64)

                # 2) CapMonster hızlı dönüş olursa
                if not solution and CAPMONSTER_KEY:
                    solution = self.capmonster_solve(captcha_b64)

                # 3) 2captcha JSON
                task_id = None
                if not solution:
                    task_id, solution = self.solve_captcha_2captcha_json(captcha_b64)

                if not solution:
                    # yeni görsel ve tekrar
                    try:
                        self.find_element_with_selectors(['img[src*="captcha"]']).click()
                    except:
                        pass
                    continue

                success = self.submit_form_on_current_page(domain, solution)

                if task_id:
                    try:
                        if success:
                            self.report_good_captcha_json(task_id)
                        else:
                            self.report_bad_captcha_json(task_id)
                    except Exception:
                        pass

                if success:
                    return True
                else:
                    # görseli tıkla, yeni deneme (sadece son deneme değilse)
                    if attempt < MAX_ATTEMPTS:
                        try:
                            self.find_element_with_selectors(['img[src*="captcha"]']).click()
                            time.sleep(1)
                        except:
                            pass
                    continue

            except Exception as e:
                logger.error(f"    ❌ Attempt {attempt} failed: {e}")
                time.sleep(2)
                continue
        
        # Tüm denemeler başarısız oldu
        logger.warning(f"    ⚠️ CAPTCHA incorrect for {domain} after {MAX_ATTEMPTS} attempts, will retry on next cycle")
        return False

    # --------- BTK sonuç analizi ---------
    def check_btk_result(self, domain: str) -> str:
        """BTK sonuç sayfasını analiz et ve durum döndür: BLOCKED / ACCESSIBLE / CAPTCHA_WRONG / UNKNOWN / ERROR"""
        try:
            logger.info("    ⏳ Waiting for BTK results to load...")
            time.sleep(3)

            current_url = self.driver.current_url
            if "internet.btk.gov.tr" not in current_url:
                logger.warning("    ⚠️ Redirected away from BTK website")
                return "UNKNOWN"

            page_source = self.driver.page_source
            logger.info("    🔍 Analyzing BTK result page...")
            
            # Debug bilgileri
            logger.info(f"    🔍 DEBUG check_btk_result: Current URL: {current_url}")
            logger.info(f"    🔍 DEBUG check_btk_result: Page contains 'İlgili Kararlar': {'İlgili Kararlar' in page_source}")
            logger.info(f"    🔍 DEBUG check_btk_result: Page contains 'Güvenlik Kodu': {'Güvenlik Kodu' in page_source}")
            logger.info(f"    🔍 DEBUG check_btk_result: Page contains 'IP/Domain giriniz': {'IP/Domain giriniz' in page_source}")

            blocked_indicators = [
                "sayılı Bilgi Teknolojileri ve İletişim Kurumu kararıyla erişime engellenmiştir",
                "bilgi teknolojileri ve iletişim kurumu kararıyla erişime engellenmiştir",
                "erişime engellenmiştir",
                "engellenmiştir"
            ]
            for indicator in blocked_indicators:
                if indicator.lower() in page_source.lower():
                    logger.info(f"    🚫 BLOCKED indicator found: {indicator}")
                    return "BLOCKED"

            unblocked_indicators = [
                "bir karar bulunamadı",
                "karar bulunamadı",
                "uygulanan bir karar bulunamadı",
                "bulunamadı"
            ]
            for indicator in unblocked_indicators:
                if indicator.lower() in page_source.lower():
                    logger.info(f"    ✅ UNBLOCKED indicator found: {indicator}")
                    return "ACCESSIBLE"

            if "İlgili Kararlar" in page_source:
                logger.info("    🔍 'İlgili Kararlar' section found, checking content...")
                if "bulunamadı" in page_source.lower():
                    logger.info("    ✅ No blocking decision found - ACCESSIBLE")
                    return "ACCESSIBLE"
                elif "engellenmiştir" in page_source.lower():
                    logger.info("    🚫 Blocking decision found - BLOCKED")
                    return "BLOCKED"
                else:
                    if domain.lower() in page_source.lower():
                        logger.info("    ✅ Domain found in results - likely ACCESSIBLE")
                        return "ACCESSIBLE"

            # Form sayfası kontrolü - daha sağlam
            if "Güvenlik Kodu" in page_source and "IP/Domain giriniz" in page_source:
                # Input alanının varlığını kontrol et
                try:
                    domain_input = self.driver.find_element(By.CSS_SELECTOR, "input[name='deger']")
                    if domain_input:
                        logger.warning("    ⚠️ Still on form page - CAPTCHA was incorrect")
                        # Debug için sayfayı kaydet
                        self.debug_page(domain, "captcha_wrong")
                        return "CAPTCHA_WRONG"
                except:
                    pass

            if "internet.btk.gov.tr" not in current_url:
                logger.warning("    ⚠️ Redirected to different page")
                return "UNKNOWN"

            logger.warning("    ⚠️ Could not determine status from BTK result")
            return "UNKNOWN"

        except Exception as e:
            logger.error(f"    ❌ Error checking BTK result: {e}")
            return "ERROR"

    # --------- watchlist yönetimi ---------
    def load_domains(self) -> List[str]:
        """Load domains from watchlist.txt"""
        try:
            with open(WATCHLIST_FILE, 'r', encoding='utf-8') as f:
                domains = [line.strip() for line in f if line.strip()]
            logger.info(f"Loaded {len(domains)} domains from {WATCHLIST_FILE}")
            return domains
        except FileNotFoundError:
            logger.error(f"❌ {WATCHLIST_FILE} not found")
            return []
        except Exception as e:
            logger.error(f"❌ Error loading domains: {e}")
            return []

    def increment_watchlist_domain(self, domain: str) -> str | None:
        """
        watchlist.txt içinde `domain` satırını bulur ve son rakamsal eki 1 artırır.
        - Örnek: nycbahis710 -> nycbahis711
        - Eğer domain bulunamazsa, yeni_domain'i dosyaya ekler.
        - Eğer domain'de rakam yoksa sonuna '1' ekler.
        Döndürür: yeni_domain veya None (hata).
        """
        try:
            try:
                with open(WATCHLIST_FILE, "r", encoding="utf-8") as f:
                    lines = [ln.rstrip("\n") for ln in f]
            except FileNotFoundError:
                lines = []

            m = re.match(r'^(?P<pre>.*?)(?P<num>\d+)(?P<suf>(?:\..*)?)$', domain)
            if m:
                pre = m.group("pre"); num = int(m.group("num")); suf = m.group("suf") or ""
                new_domain = f"{pre}{num+1}{suf}"
            else:
                m2 = re.match(r'^(?P<name>[^.]+)(?P<suf>(?:\..*)?)$', domain)
                if m2:
                    name = m2.group("name"); suf = m2.group("suf") or ""
                    new_domain = f"{name}1{suf}"
                else:
                    new_domain = domain + "1"

            updated = False
            new_lines = []
            for ln in lines:
                if ln.strip() == domain:
                    new_lines.append(new_domain); updated = True
                else:
                    new_lines.append(ln)

            if not updated:
                base_match = re.match(r'^(?P<base>.*?)(?P<digits>\d+)?(?P<suf>(?:\..*)?)$', domain)
                base = base_match.group("base") if base_match else domain
                replaced_any = False
                for i, ln in enumerate(new_lines):
                    if ln.startswith(base) and ln != "":
                        mm = re.match(r'^(?P<pre>.*?)(?P<num>\d+)(?P<suf>(?:\..*)?)$', ln)
                        if mm:
                            pre = mm.group("pre"); num = int(mm.group("num")); suf = mm.group("suf") or ""
                            candidate = f"{pre}{num+1}{suf}"
                            new_lines[i] = candidate
                            replaced_any = True; updated = True
                            break
                if not replaced_any:
                    new_lines.append(new_domain); updated = True

            tmpfile = WATCHLIST_FILE + ".tmp"
            with open(tmpfile, "w", encoding="utf-8") as f:
                for ln in new_lines:
                    f.write(ln.rstrip("\n") + "\n")
            os.replace(tmpfile, WATCHLIST_FILE)

            logger.info(f"    🔁 watchlist updated: {domain} -> {new_domain}")
            return new_domain
        except Exception as e:
            logger.error(f"    ❌ Failed to increment watchlist domain: {e}")
            return None

    # --------- Ana döngü ---------
    def run(self):
        """Main bot loop (BTK-only)"""
        logger.info("🤖 BTK Chrome Auto Bot Started (BTK-Only)")
        logger.info("🌐 Using undetected Chrome for stealth mode")
        logger.info("🧩 Clean CAPTCHA solving implementation")
        logger.info("📱 Telegram notifications enabled")
        logger.info("⛔ Direct Access: DISABLED")

        while True:
            try:
                domains = self.load_domains()
                if not domains:
                    logger.error("❌ No domains to check")
                    time.sleep(CHECK_INTERVAL)
                    continue

                logger.info("\n============================================================")
                logger.info(f"Checking {len(domains)} domains via BTK Website ONLY")
                logger.info("============================================================\n")

                for idx, domain in enumerate(domains, start=1):
                    logger.info(f"🔍 Checking {idx}/{len(domains)}: {domain}")

                    if idx > 1:
                        delay = random.randint(30, 60)
                        logger.info(f"⏳ Waiting {delay} seconds before next domain check...")
                        time.sleep(delay)

                    # BTK'ya gir, captcha çöz ve formu submit et
                    submitted = self.solve_captcha_with_retry(domain)
                    if not submitted:
                        logger.warning(f"⚠️ BTK website submit failed for {domain}")
                        continue

                    # BTK sonucu oku
                    result = self.check_btk_result(domain)

                    if result == "BLOCKED":
                        logger.info(f"🚫 BLOCKED: {domain} (BTK Confirmed)")
                        self.send_telegram_message(
                            f"🚨 BTK Block Alert\n\n🚫 {domain}\nMethod: BTK Website Confirmed\n\n⏰ Time: {datetime.now().strftime('%H:%M:%S')}"
                        )
                        newd = self.increment_watchlist_domain(domain)
                        if newd:
                            logger.info(f"    ✅ watchlist auto-incremented: {domain} -> {newd}")
                            self.send_telegram_message(f"🔁 Watchlist updated automatically:\n{domain} -> {newd}")
                        else:
                            logger.warning("    ⚠️ watchlist update failed")

                    elif result == "ACCESSIBLE":
                        logger.info(f"✅ ACCESSIBLE: {domain} (BTK)")

                    elif result == "CAPTCHA_WRONG":
                        logger.warning(f"⚠️ CAPTCHA incorrect for {domain}, will retry on next cycle")

                    elif result in ("UNKNOWN", "ERROR"):
                        logger.warning(f"⚠️ {result}: {domain} (BTK). Direct access is DISABLED; skipping fallback.")

                    # Domainler arası kısa bekleme
                    time.sleep(2)

                logger.info(f"\n📊 Summary: {len(domains)} domains checked (BTK-Only)")
                logger.info(f"Next check in {CHECK_INTERVAL} seconds\n")
                time.sleep(CHECK_INTERVAL)

            except KeyboardInterrupt:
                logger.info("🛑 Bot stopped by user")
                break
            except Exception as e:
                logger.error(f"❌ Bot error: {e}")
                time.sleep(CHECK_INTERVAL)

        if self.driver:
            self.driver.quit()


if __name__ == "__main__":
    bot = BTKChromeAutoBot()
    bot.run()
