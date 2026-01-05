#!/usr/bin/env python3
"""
BTK Chrome Auto Bot - Clean implementation with watchlist.txt integration
Uses undetected_chromedriver for stealth mode
Automatically solves CAPTCHAs using 2captcha.com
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

# Fix SSL certificate issues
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

# Configuration
TELEGRAM_BOT_TOKEN = "8436306211:AAHxqNKbIoNCHYCDvECkF_3fX1bP-8C1f9c"
TELEGRAM_CHAT_IDS = ["6116484308", "7650014971", "5815545620", "6139194868", "7402119721", "7569355354", "7720437100", "7088842126", "6882718092", "7205466244", "8124135901", "7007506160", "7624017221"]
TWOCAPTCHA_API_KEY = "269fd983b48afbcd3d5386dd14f7db34"
BTK_URL = "https://internet.btk.gov.tr/sitesorgu/"
WATCHLIST_FILE = "watchlist.txt"
CHECK_INTERVAL = 900  # 15 minutes

# Hybrid CAPTCHA Configuration
CAPMONSTER_KEY = os.getenv("CAPMONSTER_KEY", "")   # CapMonster Cloud
CAPSOLVER_KEY = os.getenv("CAPSOLVER_KEY", "")     # CapSolver (opsiyonel)
USE_LOCAL_OCR = True                               # Tesseract varsa True

class BTKChromeAutoBot:
    def __init__(self):
        self.driver = None
        self.w = None
        self.setup_chrome()
        
        # Initialize Smart CAPTCHA system
        self.captcha_iq = SmartCaptcha(
            two_api_key=TWOCAPTCHA_API_KEY,
            capmonster_key=os.getenv("CAPMONSTER_KEY", ""),  # yoksa boş
            use_local_ocr=True,               # Tesseract yoksa otomatik kapanır
            manual_review_seconds=0,          # TXT override beklemek istersen >0 yap
            store_dir="captchas",
            db_path="captcha_store.db",
            logger=logger.info
        )
        
        self.send_telegram_message("🤖 BTK Chrome Auto Bot Started\n🌐 Undetected Chrome + Smart CAPTCHA\n🧩 Smart IQ Implementation\n📱 Telegram Notifications Enabled")
        
    def local_ocr_guess(self, image_b64: str) -> str | None:
        """Yerel OCR ile hızlı tahmin"""
        try:
            # Tesseract kontrolü
            try:
                import pytesseract
            except ImportError:
                logger.info("    (local OCR skip) pytesseract not installed")
                return None
            
            img_bytes = base64.b64decode(image_b64)
            img = Image.open(io.BytesIO(img_bytes)).convert("L")

            # Hafif büyüt + keskinleştir (insan gözüne yakın)
            if img.width < 160:
                img = img.resize((img.width*2, img.height*2), Image.Resampling.LANCZOS)
            img = ImageOps.autocontrast(img, cutoff=2)
            img = img.filter(ImageFilter.SHARPEN)

            cfg = (
                "--psm 7 --oem 3 "
                "-c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
            )
            raw = pytesseract.image_to_string(img, config=cfg)
            # Case'i koru - sadece boşlukları temizle
            guess = raw.strip()

            # Basit validasyon: uzunluk 5-6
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

            # 0.3s aralıkla max 20 sn bekle
            for _ in range(70):
                time.sleep(0.3)
                rr = requests.post("https://api.capmonster.cloud/getTaskResult",
                    json={"clientKey": CAPMONSTER_KEY, "taskId": task_id}, timeout=15)
                jj = rr.json()
                if jj.get("status") == "ready":
                    text = jj.get("solution", {}).get("text", "")
                    # Case'i koru - sadece boşlukları temizle
                    sol = text.strip()
                    logger.info(f"    ⚡ CapMonster solved: {sol!r}")
                    return sol
            logger.warning("    ⏳ CapMonster timeout")
            return None
        except Exception as e:
            logger.error(f"    ❌ CapMonster error: {e}")
            return None

    def setup_chrome(self):
        """Setup Chrome browser with basic stealth options"""
        try:
            # Create Chrome options with basic stealth
            opt = uc.ChromeOptions()
            
            # Basic stealth arguments only
            opt.add_argument("--disable-blink-features=AutomationControlled")
            opt.add_argument("--no-sandbox")
            opt.add_argument("--disable-dev-shm-usage")
            opt.add_argument("--disable-gpu")
            
            # SSL certificate fixes
            opt.add_argument("--ignore-certificate-errors")
            opt.add_argument("--ignore-ssl-errors")
            
            # User agent
            opt.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
            
            # Window size
            opt.add_argument("--window-size=1366,768")
            
            # Try undetected Chrome first
            try:
                # Force version 141 to match installed Chrome
                self.driver = uc.Chrome(options=opt, version_main=141)
                logger.info("✅ Undetected Chrome browser started successfully")
            except Exception as e:
                logger.warning(f"⚠️ Undetected Chrome failed: {e}")
                logger.info("🔄 Falling back to regular Chrome...")
                
                # Fallback to regular Chrome
                from selenium import webdriver
                from selenium.webdriver.chrome.options import Options
                
                # Convert to regular Chrome options
                regular_opt = Options()
                for arg in opt.arguments:
                    regular_opt.add_argument(arg)
                
                self.driver = webdriver.Chrome(options=regular_opt)
                logger.info("✅ Regular Chrome browser started successfully (fallback)")
            
            # Apply basic stealth patches
            self.driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
                "source": """
                    Object.defineProperty(navigator, 'webdriver', {
                        get: () => undefined,
                    });
                """
            })
            
            # Set window size
            self.driver.set_window_size(1366, 768)
            
            # Set timeouts
            self.driver.set_page_load_timeout(30)
            self.driver.set_script_timeout(30)
            
        except Exception as e:
            logger.error(f"❌ Failed to start Chrome: {e}")
            raise

    def send_telegram_message(self, message: str):
        """Send message to Telegram"""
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
                    logger.info("✅ Telegram message sent")
                else:
                    logger.error(f"❌ Telegram error: {response.text}")
        except Exception as e:
            logger.error(f"❌ Telegram error: {e}")

    def wait_element(self, by, selector):
        """Wait for element to be present"""
        return self.w.until(EC.presence_of_element_located((by, selector)))

    def get_captcha_b64(self, img_el):
        """Get CAPTCHA image as base64"""
        try:
            png = img_el.screenshot_as_png
            img = Image.open(io.BytesIO(png)).convert("L")
            img = ImageOps.autocontrast(img, cutoff=2)
            buf = io.BytesIO()
            img.save(buf, format="PNG")
            return base64.b64encode(buf.getvalue()).decode()
        except Exception as e:
            logger.error(f"   ❌ Failed to get CAPTCHA base64: {e}")
            return None

    def check_session(self) -> bool:
        """Check if browser session is still valid"""
        try:
            # Try to get current URL to test session
            current_url = self.driver.current_url
            return True
        except Exception:
            return False
    
    def restart_chrome(self):
        """Restart Chrome browser when session is lost"""
        try:
            logger.info("    🔄 Restarting Chrome browser...")
            if self.driver:
                self.driver.quit()
            time.sleep(2)
            self.setup_chrome()
            logger.info("    ✅ Chrome browser restarted successfully")
        except Exception as e:
            logger.error(f"    ❌ Failed to restart Chrome: {e}")

    def get_captcha_image(self) -> str:
        """Get CAPTCHA image as base64 string"""
        try:
            # Always navigate to BTK website first
            logger.info("    🌐 Navigating to BTK website...")
            self.driver.get("https://internet.btk.gov.tr/sitesorgu/")
            time.sleep(5)
            
            # Wait for page to load completely
            WebDriverWait(self.driver, 20).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            logger.info("    ✅ BTK website loaded")
            
            # Find CAPTCHA image element with multiple selectors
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
                logger.error("    ❌ Could not find CAPTCHA image element")
                # Debug: Save page source
                self.debug_page("captcha_not_found", "captcha_not_found")
                return None
            
            # Wait for image to be visible and loaded
            WebDriverWait(self.driver, 10).until(
                lambda d: captcha_img.size['width'] > 50 and captcha_img.size['height'] > 20
            )
            
            # Take screenshot of only the CAPTCHA element
            png = captcha_img.screenshot_as_png
            img = Image.open(io.BytesIO(png)).convert("L")
            if img.width < 160:
                img = img.resize((img.width*2, img.height*2), Image.Resampling.LANCZOS)
            buf = io.BytesIO(); img.save(buf, format="PNG")
            captcha_b64 = base64.b64encode(buf.getvalue()).decode()
            
            logger.info(f"    📸 CAPTCHA element screenshot taken")
            return captcha_b64
            
        except Exception as e:
            logger.error(f"    ❌ Could not get CAPTCHA image: {e}")
            # Debug: Save page source on error
            try:
                self.debug_page("captcha_error", "captcha_error")
            except:
                pass
            return None

    def solve_captcha_2captcha_json(self, image_b64: str):
        """
        2captcha JSON API (createTask/getTaskResult)
        Dönüş: (task_id, solution) — case KORUNUR
        """
        try:
            # 1) Gönder
            create = requests.post(
                "https://api.2captcha.com/createTask",
                json={
                    "clientKey": TWOCAPTCHA_API_KEY,
                    "task": {
                        "type": "ImageToTextTask",
                        "body": image_b64,            # data:... prefix gerekmez
                        "phrase": False,
                        "case": True,                  # <<< kritik
                        "numeric": 0,                  # 0 = tercih yok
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

            # 2) Sonucu bekle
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
                    # harf/rakam dışını at ama CASE'i KORU
                    sol = re.sub(r'[^A-Za-z0-9]', '', raw).strip()
                    logger.info(f"    ✅ 2captcha (JSON) solved: {sol!r}")
                    return task_id, sol

            logger.error("    ❌ 2captcha (JSON) timeout")
            return task_id, None

        except Exception as e:
            logger.error(f"    ❌ 2captcha (JSON) failed: {e}")
            return None, None

    def fix_captcha_case(self, text: str) -> str:
        """BTK CAPTCHA case pattern'lerine göre düzeltme"""
        if len(text) < 5:
            return text
            
        # BTK CAPTCHA pattern'leri:
        # 1. İlk harf büyük, gerisi küçük (örn: Qhxuf3)
        # 2. Son harf büyük, gerisi küçük (örn: qhxuF3)
        # 3. Ortada bir harf büyük (örn: qhXuf3)
        
        # Pattern 1: İlk harf büyük
        if text[0].isalpha():
            corrected = text[0].upper() + text[1:].lower()
            logger.info(f"    🔧 Pattern 1 applied: {text} -> {corrected}")
            return corrected
            
        # Pattern 2: Son harf büyük
        if text[-1].isalpha():
            corrected = text[:-1].lower() + text[-1].upper()
            logger.info(f"    🔧 Pattern 2 applied: {text} -> {corrected}")
            return corrected
            
        # Pattern 3: Ortada bir harf büyük (3. pozisyon)
        if len(text) >= 5 and text[2].isalpha():
            corrected = text[:2].lower() + text[2].upper() + text[3:].lower()
            logger.info(f"    🔧 Pattern 3 applied: {text} -> {corrected}")
            return corrected
            
        return text

    def solve_captcha_smart(self, image_b64: str) -> tuple[str, str|None, str|None]:
        """
        Dönenler: (provider, captcha_id, solution)
        provider ∈ {"LOCAL","CAPMONSTER","CAPSOLVER","2CAPTCHA","NONE"}
        """
        # 1) çok hızlı yerel OCR
        if USE_LOCAL_OCR:
            sol = self.local_ocr_guess(image_b64)
            if sol: 
                return ("LOCAL", None, sol)

        # 2) AI servisleri paralel
        futures = []
        with ThreadPoolExecutor(max_workers=2) as ex:
            if CAPMONSTER_KEY:
                futures.append(("CAPMONSTER", ex.submit(self.capmonster_solve, image_b64)))
            # CapSolver kullanıyorsan benzer submit ekle:
            # if CAPSOLVER_KEY:
            #     futures.append(("CAPSOLVER", ex.submit(self.capsolver_solve, image_b64)))

            # 2–3 sn içinde gelirse al
            deadline = time.time() + 3.0
            while time.time() < deadline and futures:
                for name, fut in list(futures):
                    if fut.done():
                        sol = fut.result()
                        if sol:
                            return (name, None, sol)
                        else:
                            futures.remove((name, fut))
                time.sleep(0.05)

        # 3) son çare: 2captcha (insan)
        cap_id, sol = self.solve_captcha_2captcha(image_b64)
        if sol:
            return ("2CAPTCHA", cap_id, sol)
        return ("NONE", None, None)

    def solve_captcha(self, image_b64: str) -> str:
        """Solve CAPTCHA using 2captcha API with improved parameters"""
        try:
            # Try with different 2captcha parameters for better accuracy
            r = requests.post(
                "https://2captcha.com/in.php",  # https
                data={
                    "key": TWOCAPTCHA_API_KEY,
                    "method": "base64",
                    "body": image_b64,
                    "case": 1,        # <-- ekle
                    "regsense": 1,    # <-- kalsın
                    "numeric": 0,
                    "min_len": 5,
                    "max_len": 6,
                    "phrase": 0,
                    "calc": 0,
                    "json": 1
                },
                timeout=30
            )
            
            if r.status_code != 200:
                logger.error(f"    ❌ 2captcha upload failed: {r.text}")
                return None
            
            result = r.json()
            if result.get("status") != 1:
                logger.error(f"    ❌ 2captcha upload error: {result}")
                return None, None
            
            captcha_id = result["request"]
            logger.info(f"    📤 CAPTCHA uploaded, ID: {captcha_id}")
            
            # Wait for solution with longer timeout
            for i in range(30):  # Increased to 30 attempts (60 seconds)
                time.sleep(2)
                
                r = requests.get("https://2captcha.com/res.php", params={
                    "key": TWOCAPTCHA_API_KEY,
                    "action": "get",
                    "id": captcha_id,
                    "json": 1
                }, timeout=30)
                
                if r.status_code != 200:
                    logger.error(f"    ❌ 2captcha result check failed: {r.text}")
                    return captcha_id, None
                
                result = r.json()
                
                if result.get("status") == 1:
                    raw_solution = result["request"]
                    logger.info(f"    🔍 Raw solver response: {raw_solution!r}")
                    
                    # Case'i koru - sadece boşlukları temizle
                    solution = raw_solution.strip()
                    logger.info(f"    ✅ CAPTCHA solved: {solution} (len={len(solution)})")
                    logger.info(f"    🔍 Case check - Original: '{raw_solution}', Cleaned: '{solution}'")
                    
                    # Eğer solver küçük harf döndürdüyse, case'i düzelt
                    if solution.islower() and len(solution) >= 5:
                        corrected = self.fix_captcha_case(solution)
                        if corrected != solution:
                            logger.info(f"    🔧 Case corrected: {solution} -> {corrected}")
                            solution = corrected
                    
                    return captcha_id, solution
                elif result.get("request") == "CAPCHA_NOT_READY":
                    logger.info(f"    ⏳ CAPTCHA not ready yet... ({i*2}s)")
                    continue
                elif result.get("request") == "ERROR_CAPTCHA_UNSOLVABLE":
                    logger.warning(f"    ⚠️ CAPTCHA unsolvable by 2captcha")
                    return captcha_id, None
                else:
                    logger.error(f"    ❌ 2captcha error: {result}")
                    return captcha_id, None
            
            logger.error("    ❌ CAPTCHA solution timeout")
            return captcha_id, None
            
        except Exception as e:
            logger.error(f"    ❌ CAPTCHA solving failed: {e}")
            return None, None

    def report_bad_captcha(self, cap_id: str):
        if not cap_id: return
        try:
            requests.get("https://2captcha.com/res.php",
                params={"key": TWOCAPTCHA_API_KEY, "action": "reportbad", "id": cap_id}, timeout=15)
            logger.info(f"    🚩 reportbad sent for {cap_id}")
        except Exception as e:
            logger.warning(f"    ⚠️ reportbad failed: {e}")

    def report_good_captcha(self, cap_id: str):
        if not cap_id: return
        try:
            requests.get("https://2captcha.com/res.php",
                params={"key": TWOCAPTCHA_API_KEY, "action": "reportgood", "id": cap_id}, timeout=15)
            logger.info(f"    ✅ reportgood sent for {cap_id}")
        except Exception as e:
            logger.warning(f"    ⚠️ reportgood failed: {e}")

    def report_good_captcha_json(self, task_id: str):
        """Report good CAPTCHA using JSON API"""
        if not task_id: return
        try:
            requests.post("https://api.2captcha.com/reportCorrect",
                json={"clientKey": TWOCAPTCHA_API_KEY, "taskId": task_id}, timeout=15)
            logger.info(f"    ✅ reportCorrect sent for {task_id}")
        except Exception as e:
            logger.warning(f"    ⚠️ reportCorrect failed: {e}")

    def report_bad_captcha_json(self, task_id: str):
        """Report bad CAPTCHA using JSON API"""
        if not task_id: return
        try:
            requests.post("https://api.2captcha.com/reportIncorrect",
                json={"clientKey": TWOCAPTCHA_API_KEY, "taskId": task_id}, timeout=15)
            logger.info(f"    🚩 reportIncorrect sent for {task_id}")
        except Exception as e:
            logger.warning(f"    ⚠️ reportIncorrect failed: {e}")

    def human_like_typing(self, element, text):
        """Type text like a human with random delays"""
        element.clear()
        for char in text:
            element.send_keys(char)
            time.sleep(random.uniform(0.05, 0.15))  # Human typing speed
        time.sleep(random.uniform(0.5, 1.5))

    def debug_page(self, domain: str, step: str):
        """Debug function to save page source and screenshot"""
        try:
            # Save page source
            with open(f"debug_{domain}_{step}.html", "w", encoding="utf-8") as f:
                f.write(self.driver.page_source)
            
            # Save screenshot
            self.driver.save_screenshot(f"debug_{domain}_{step}.png")
            
            logger.info(f"    🔍 Debug saved: debug_{domain}_{step}.html and debug_{domain}_{step}.png")
        except Exception as e:
            logger.error(f"    ❌ Debug save failed: {e}")

    def submit_form(self, domain: str, captcha_text: str) -> bool:
        """Submit the form with domain and CAPTCHA solution"""
        try:
            # Always navigate to BTK website
            logger.info("    🌐 Navigating to BTK website for form submission...")
            self.driver.get("https://internet.btk.gov.tr/sitesorgu/")
            time.sleep(5)
            
            # Wait for page to load completely
            WebDriverWait(self.driver, 20).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            logger.info(f"    📝 Filling form for domain: {domain}")
            
            # Find form elements with multiple selectors
            domain_input = None
            captcha_input = None
            submit_button = None
            
            # Try different selectors for domain input
            domain_selectors = [
                "input[name='deger']",
                "input[placeholder*='IP/Domain']",
                "input[type='text']",
                "input[name='domain']"
            ]
            
            for selector in domain_selectors:
                try:
                    domain_input = WebDriverWait(self.driver, 10).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, selector))
                    )
                    logger.info(f"    ✅ Found domain input with selector: {selector}")
                    break
                except:
                    continue
            
            # Try different selectors for CAPTCHA input
            captcha_selectors = [
                "#security_code",
                "input#security_code",
                "input[name='security_code']",
                "input[placeholder='Güvenlik Kodu']",
                "input[name='captcha']",
                "input[placeholder*='Güvenlik']",
                "input[aria-label*='Güvenlik']",
                "input[type='text']:not([name='deger'])"
            ]
            
            for selector in captcha_selectors:
                try:
                    captcha_input = WebDriverWait(self.driver, 10).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, selector))
                    )
                    logger.info(f"    ✅ Found CAPTCHA input with selector: {selector}")
                    break
                except:
                    continue
            
            # Try different selectors for submit button
            submit_selectors = [
                "#submit1",
                "input#submit1",
                "input[name='submit1']",
                "input[value='Sorgula']",
                "input.submit",
                "//input[@id='submit1']",
                "//input[@value='Sorgula']",
                "//input[@name='submit1']",
                "//button[contains(., 'Sorgula')]",
                "//input[@type='button' and @value='Sorgula']"
            ]
            
            for selector in submit_selectors:
                try:
                    if selector.startswith("//"):
                        submit_button = WebDriverWait(self.driver, 10).until(
                            EC.element_to_be_clickable((By.XPATH, selector))
                        )
                    else:
                        submit_button = WebDriverWait(self.driver, 10).until(
                            EC.element_to_be_clickable((By.CSS_SELECTOR, selector))
                        )
                    logger.info(f"    ✅ Found submit button with selector: {selector}")
                    break
                except:
                    continue
            
            if not all([domain_input, captcha_input, submit_button]):
                logger.error("    ❌ Could not find all form elements")
                logger.error(f"    Domain input: {domain_input is not None}")
                logger.error(f"    CAPTCHA input: {captcha_input is not None}")
                logger.error(f"    Submit button: {submit_button is not None}")
                
                # Debug: Save page source and screenshot
                self.debug_page(domain, "submit_button_not_found")
                
                # Try to find any button or input that might be submit
                try:
                    all_buttons = self.driver.find_elements(By.TAG_NAME, "button")
                    all_inputs = self.driver.find_elements(By.TAG_NAME, "input")
                    
                    logger.info(f"    🔍 Found {len(all_buttons)} buttons and {len(all_inputs)} inputs")
                    
                    for i, btn in enumerate(all_buttons):
                        try:
                            text = btn.text
                            btn_type = btn.get_attribute("type")
                            logger.info(f"    Button {i}: text='{text}', type='{btn_type}'")
                        except:
                            pass
                    
                    for i, inp in enumerate(all_inputs):
                        try:
                            inp_type = inp.get_attribute("type")
                            inp_value = inp.get_attribute("value")
                            logger.info(f"    Input {i}: type='{inp_type}', value='{inp_value}'")
                        except:
                            pass
                            
                except Exception as e:
                    logger.error(f"    ❌ Could not analyze form elements: {e}")
                
                return False
            
            # Clear and fill domain input
            try:
                domain_input.clear()
                time.sleep(1)
                domain_input.send_keys(domain)
                time.sleep(1)
                logger.info(f"    ✅ Domain filled: {domain}")
            except Exception as e:
                logger.error(f"    ❌ Could not fill domain input: {e}")
                return False
            
            # Clear and fill CAPTCHA input - IMPROVED VERSION
            try:
                # 1) normal yaz
                captcha_input.clear()
                self.human_like_typing(captcha_input, captcha_text)

                final_val = self.driver.execute_script("return arguments[0].value;", captcha_input)
                logger.info(f"    🔎 DOM final after typing: {final_val!r}")

                if final_val != captcha_text:
                    logger.warning("    ⚠️ Page JS modified case; stripping handlers & forcing exact value")
                    # 2) text-transform vb. görsel zorlamaları kaldır
                    self.driver.execute_script("arguments[0].style.textTransform='none';", captcha_input)
                    # 3) tüm event listener'ları atmak için node'u klonla
                    captcha_input = self.driver.execute_script("""
                      const el = arguments[0];
                      const clone = el.cloneNode(true);
                      el.parentNode.replaceChild(clone, el);
                      return clone;
                    """, captcha_input)
                    # 4) değeri direkt set et + events
                    self.driver.execute_script("arguments[0].value = arguments[1];", captcha_input, captcha_text)
                    self.driver.execute_script("""
                      arguments[0].dispatchEvent(new Event('input', {bubbles:true}));
                      arguments[0].dispatchEvent(new Event('change', {bubbles:true}));
                    """, captcha_input)

                    final_val = self.driver.execute_script("return arguments[0].value;", captcha_input)
                    logger.info(f"    🔎 DOM forced final: {final_val!r}")

                logger.info(f"    ✅ CAPTCHA filled (original case): {captcha_text}")
                
            except Exception as e:
                logger.error(f"    ❌ Could not fill CAPTCHA input: {e}")
                return False
            
            # Submit form using JavaScript
            try:
                # Try JavaScript click first
                self.driver.execute_script("arguments[0].click();", submit_button)
                time.sleep(3)
                
                logger.info(f"    ✅ Submit button clicked")
                
                # Check if form was submitted successfully
                page_source = self.driver.page_source
                
                # Wait a bit longer for BTK to process and show results
                time.sleep(3)
                
                # Get current URL after submission
                current_url = self.driver.current_url
                
                # DEBUG: Log what we see
                logger.info(f"    🔍 DEBUG: Current URL: {current_url}")
                logger.info(f"    🔍 DEBUG: Page contains 'İlgili Kararlar': {'İlgili Kararlar' in page_source}")
                logger.info(f"    🔍 DEBUG: Page contains 'Site Bilgileri': {'Site Bilgileri' in page_source}")
                logger.info(f"    🔍 DEBUG: Page contains 'Güvenlik Kodu': {'Güvenlik Kodu' in page_source}")
                logger.info(f"    🔍 DEBUG: Page contains domain '{domain}': {domain.lower() in page_source.lower()}")
                
                # Check if we got redirected away from BTK
                if "internet.btk.gov.tr" not in current_url:
                    logger.warning(f"    ⚠️ Redirected away from BTK website")
                    return False
                
                # Check for results page indicators - these indicate successful submission
                if "İlgili Kararlar" in page_source:
                    logger.info(f"    ✅ Results page detected - form submitted successfully")
                    return True
                
                if "Site Bilgileri" in page_source and domain.lower() in page_source.lower():
                    logger.info(f"    ✅ Domain found in results - form submitted successfully")
                    return True
                
                # Check if we're still on the form page
                if "Güvenlik Kodu" in page_source and "IP/Domain giriniz" in page_source:
                    # Check if the form still has our input (CAPTCHA was wrong)
                    try:
                        domain_input = self.driver.find_element(By.CSS_SELECTOR, "input[name='deger']")
                        domain_value = domain_input.get_attribute("value")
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
                
                # If we're still on BTK but not on form, assume success
                logger.info(f"    ✅ Form submitted successfully (CAPTCHA: {captcha_text})")
                return True
                    
            except Exception as e:
                logger.error(f"    ❌ Could not submit form: {e}")
                return False
                
        except Exception as e:
            logger.error(f"    ❌ Form submission failed: {e}")
            return False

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

    def solve_captcha_with_retry(self, domain: str) -> bool:
        """Solve CAPTCHA with retry logic - UNTIL SUCCESS"""
        attempt = 0
        
        # Navigate to BTK website once at the beginning
        logger.info("    🌐 Navigating to BTK website...")
        self.driver.get("https://internet.btk.gov.tr/sitesorgu/")
        time.sleep(5)
        
        # Wait for page to load completely
        WebDriverWait(self.driver, 20).until(
            EC.presence_of_element_located((By.TAG_NAME, "body"))
        )
        logger.info("    ✅ BTK website loaded")
        
        while True:  # Keep trying until success
            attempt += 1
            try:
                logger.info(f"    🔐 CAPTCHA attempt {attempt} for {domain}")
                
                # Get CAPTCHA image (without navigating again)
                captcha_b64 = self.get_captcha_image_from_current_page()
                if not captcha_b64:
                    logger.error(f"    ❌ Could not get CAPTCHA image")
                    time.sleep(2)
                    continue
                
                # Solve CAPTCHA with JSON API
                task_id, solution = self.solve_captcha_2captcha_json(captcha_b64)
                if not solution:
                    # yeni görsel ve tekrar
                    try:
                        self.find_element_with_selectors(['img[src*="captcha"]']).click()
                    except: pass
                    continue

                success = self.submit_form_on_current_page(domain, solution)

                # İyileştirme (opsiyonel kalite bildirimi):
                # 2captcha JSON API'de doğru/yanlış bildirmek için report endpoint'lerini kullan.
                if task_id:
                    try:
                        if success:
                            self.report_good_captcha_json(task_id)
                        else:
                            self.report_bad_captcha_json(task_id)
                    except Exception:
                        pass

                if success:
                    logger.info(f"    ✅ CAPTCHA solved successfully for {domain}, moving to next domain")
                    # Navigate away from BTK to avoid sticking on the same page
                    try:
                        self.driver.get("about:blank")
                        time.sleep(2)
                    except:
                        pass
                    return True
                else:
                    # görseli tıkla, hemen yeni deneme
                    try:
                        self.find_element_with_selectors(['img[src*="captcha"]']).click()
                    except: pass
                    continue
                    
            except Exception as e:
                logger.error(f"    ❌ Attempt {attempt} failed: {e}")
                time.sleep(2)
                continue

    def get_captcha_image_from_current_page(self) -> str:
        """Get CAPTCHA image as base64 string from the current page"""
        try:
            # Find CAPTCHA image element with multiple selectors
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
            
            # Wait for image to be visible and loaded
            WebDriverWait(self.driver, 10).until(
                lambda d: captcha_img.size['width'] > 50 and captcha_img.size['height'] > 20
            )
            
            # Take screenshot of only the CAPTCHA element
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
        """Submit the form with domain and CAPTCHA solution on the current page"""
        try:
            # Find form elements using helper function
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
                "button:contains('Sorgula')",
                "//button[contains(text(), 'Sorgula')]"
            ])
            
            if not all([domain_input, captcha_input, submit_button]):
                logger.error("    ❌ Could not find all form elements on current page")
                logger.error(f"    Domain input: {domain_input is not None}")
                logger.error(f"    CAPTCHA input: {captcha_input is not None}")
                logger.error(f"    Submit button: {submit_button is not None}")
                
                # Debug: Save page source and screenshot
                self.debug_page(domain, "submit_button_not_found_current_page")
                
                # Try to find any button or input that might be submit
                try:
                    all_buttons = self.driver.find_elements(By.TAG_NAME, "button")
                    all_inputs = self.driver.find_elements(By.TAG_NAME, "input")
                    
                    logger.info(f"    🔍 Found {len(all_buttons)} buttons and {len(all_inputs)} inputs on current page")
                    
                    for i, btn in enumerate(all_buttons):
                        try:
                            text = btn.text
                            btn_type = btn.get_attribute("type")
                            logger.info(f"    Button {i}: text='{text}', type='{btn_type}'")
                        except:
                            pass
                    
                    for i, inp in enumerate(all_inputs):
                        try:
                            inp_type = inp.get_attribute("type")
                            inp_value = inp.get_attribute("value")
                            logger.info(f"    Input {i}: type='{inp_type}', value='{inp_value}'")
                        except:
                            pass
                            
                except Exception as e:
                    logger.error(f"    ❌ Could not analyze form elements on current page: {e}")
                
                return False
            
            # Clear and fill domain input
            try:
                domain_input.clear()
                time.sleep(1)
                domain_input.send_keys(domain)
                time.sleep(1)
                logger.info(f"    ✅ Domain filled: {domain}")
            except Exception as e:
                logger.error(f"    ❌ Could not fill domain input on current page: {e}")
                return False
            
            # Clear and fill CAPTCHA input using SmartCaptcha helper
            try:
                final_val = SmartCaptcha.fill_captcha_preserving_case(self.driver, captcha_input, captcha_text, logger.info)
                logger.info(f"    ✅ CAPTCHA filled (original case): {captcha_text}")
                
            except Exception as e:
                logger.error(f"    ❌ Could not fill CAPTCHA input on current page: {e}")
                return False
            
            # Submit form using JavaScript
            try:
                # Try JavaScript click first
                self.driver.execute_script("arguments[0].click();", submit_button)
                time.sleep(3)
                
                logger.info(f"    ✅ Submit button clicked on current page")
                
                # Add human-like delay after form submission
                submission_delay = random.randint(3, 8)  # Random delay between 3-8 seconds
                logger.info(f"    ⏳ Waiting {submission_delay} seconds for BTK to process...")
                time.sleep(submission_delay)
                
                # Check if form was submitted successfully
                page_source = self.driver.page_source
                
                # Wait a bit longer for BTK to process and show results
                time.sleep(3)
                
                # Get current URL after submission
                current_url = self.driver.current_url
                
                # DEBUG: Log what we see
                logger.info(f"    🔍 DEBUG: Current URL: {current_url}")
                logger.info(f"    🔍 DEBUG: Page contains 'İlgili Kararlar': {'İlgili Kararlar' in page_source}")
                logger.info(f"    🔍 DEBUG: Page contains 'Site Bilgileri': {'Site Bilgileri' in page_source}")
                logger.info(f"    🔍 DEBUG: Page contains 'Güvenlik Kodu': {'Güvenlik Kodu' in page_source}")
                logger.info(f"    🔍 DEBUG: Page contains domain '{domain}': {domain.lower() in page_source.lower()}")
                
                # Check if we got redirected away from BTK
                if "internet.btk.gov.tr" not in current_url:
                    logger.warning(f"    ⚠️ Redirected away from BTK website")
                    return False
                
                # Check for results page indicators - these indicate successful submission
                if "İlgili Kararlar" in page_source:
                    logger.info(f"    ✅ Results page detected - form submitted successfully")
                    return True
                
                if "Site Bilgileri" in page_source and domain.lower() in page_source.lower():
                    logger.info(f"    ✅ Domain found in results - form submitted successfully")
                    return True
                
                # Check if we're still on the form page
                if "Güvenlik Kodu" in page_source and "IP/Domain giriniz" in page_source:
                    # Check if the form still has our input (CAPTCHA was wrong)
                    try:
                        domain_input = self.driver.find_element(By.CSS_SELECTOR, "input[name='deger']")
                        domain_value = domain_input.get_attribute("value")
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
                
                # If we're still on BTK but not on form, assume success
                logger.info(f"    ✅ Form submitted successfully (CAPTCHA: {captcha_text})")
                return True
                    
            except Exception as e:
                logger.error(f"    ❌ Could not submit form on current page: {e}")
                return False
                
        except Exception as e:
            logger.error(f"    ❌ Form submission failed on current page: {e}")
            return False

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

    def check_domain_status(self, domain: str) -> str:
        """Check if domain is blocked by trying to access it"""
        try:
            logger.info(f"   🌐 Checking direct access: {domain}")
            self.driver.get(f"https://{domain}")
            time.sleep(3)
            
            current_url = self.driver.current_url
            page_content = self.driver.page_source.lower()
            
            # Check for block indicators
            block_indicators = [
                "sayılı bilgi teknolojileri ve iletişim kurumu kararıyla erişime engellenmiştir",
                "access to this site has been blocked",
                "this site has been blocked",
                "erişim engellendi",
                "access denied",
                "blocked by",
                "tib engelleme",
                "btk engelleme"
            ]
            
            for indicator in block_indicators:
                if indicator in page_content:
                    logger.info(f"   🚫 Block indicator found: {indicator}")
                    return "BLOCKED"
            
            # Check for redirects to block pages
            if domain not in current_url and any(block_word in current_url.lower() for block_word in ["block", "engelleme", "tib", "btk"]):
                logger.info(f"   🚫 Redirected to block page: {current_url}")
                return "BLOCKED"
            
            # If domain is in URL and no block indicators, it's accessible
            if domain in current_url:
                logger.info(f"   ✅ Direct access successful")
                return "ACCESSIBLE"
            else:
                logger.info(f"   🔄 Redirect detected to: {current_url}")
                return "ACCESSIBLE"
                
        except Exception as e:
            logger.error(f"   ❌ Direct access check failed: {e}")
            return "ERROR"

    def check_btk_result(self, domain: str) -> str:
        """Check BTK website result for domain blocking status"""
        try:
            # Wait for results to load - longer wait for BTK processing
            logger.info("    ⏳ Waiting for BTK results to load...")
            time.sleep(5)
            
            # Check if we're still on the BTK website
            current_url = self.driver.current_url
            if "internet.btk.gov.tr" not in current_url:
                logger.warning("    ⚠️ Redirected away from BTK website")
                return "UNKNOWN"
            
            page_source = self.driver.page_source
            
            # Debug: Log what we found
            logger.info("    🔍 Analyzing BTK result page...")
            
            # Check for BLOCKED indicators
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
            
            # Check for UNBLOCKED indicators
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
            
            # Check for "İlgili Kararlar" section
            if "İlgili Kararlar" in page_source:
                logger.info("    🔍 'İlgili Kararlar' section found, checking content...")
                
                # Look for the specific text in the results section
                if "bulunamadı" in page_source.lower():
                    logger.info("    ✅ No blocking decision found - ACCESSIBLE")
                    return "ACCESSIBLE"
                elif "engellenmiştir" in page_source.lower():
                    logger.info("    🚫 Blocking decision found - BLOCKED")
                    return "BLOCKED"
                else:
                    logger.info("    🔍 Checking for other patterns...")
                    # Look for domain information which indicates successful query
                    if domain.lower() in page_source.lower():
                        logger.info("    ✅ Domain found in results - likely ACCESSIBLE")
                        return "ACCESSIBLE"
            
            # If we see the form again, CAPTCHA was wrong
            if "Güvenlik Kodu" in page_source and "IP/Domain giriniz" in page_source:
                logger.warning("    ⚠️ Still on form page - CAPTCHA was incorrect")
                return "CAPTCHA_WRONG"
            
            # Check if we got redirected to a different page
            if "internet.btk.gov.tr" not in current_url:
                logger.warning("    ⚠️ Redirected to different page")
                return "UNKNOWN"
            
            logger.warning("    ⚠️ Could not determine status from BTK result")
            logger.info(f"    📄 Current URL: {current_url}")
            logger.info(f"    📄 Page contains 'Güvenlik': {'Güvenlik' in page_source}")
            logger.info(f"    📄 Page contains 'Domain': {'Domain' in page_source}")
            
            return "UNKNOWN"
            
        except Exception as e:
            logger.error(f"    ❌ Error checking BTK result: {e}")
            return "ERROR"

    def run(self):
        """Main bot loop"""
        logger.info("🤖 BTK Chrome Auto Bot Started")
        logger.info("🌐 Using undetected Chrome for stealth mode")
        logger.info("🧩 Clean CAPTCHA solving implementation")
        logger.info("📱 Telegram notifications enabled")
        
        while True:
            try:
                domains = self.load_domains()
                if not domains:
                    logger.error("❌ No domains to check")
                    time.sleep(CHECK_INTERVAL)
                    continue
                
                logger.info(f"\n============================================================")
                logger.info(f"Checking {len(domains)} domains with BTK Website + Direct Access")
                logger.info(f"============================================================\n")
                
                for domain in domains:
                    logger.info(f"🔍 Checking {domains.index(domain) + 1}/{len(domains)}: {domain}")
                    
                    # Add delay between domain checks to avoid rate limiting
                    if domains.index(domain) > 0:  # Skip delay for first domain
                        delay = random.randint(20, 40)  # Random delay between 2-3 minutes
                        logger.info(f"⏳ Waiting {delay} seconds before next domain check...")
                        time.sleep(delay)
                    
                    # Try BTK website first
                    btk_status = self.solve_captcha_with_retry(domain)
                    if btk_status:
                        logger.info(f"✅ BTK website query successful for {domain}")
                        
                        # Check BTK result
                        btk_status = self.check_btk_result(domain)
                        
                        if btk_status == "BLOCKED":
                            logger.info(f"🚫 BLOCKED: {domain} (BTK Confirmed)")
                            self.send_telegram_message(f"🚨 BTK Block Alert\n\n🚫 {domain}\nMethod: BTK Website Confirmed\n\n⏰ Time: {datetime.now().strftime('%H:%M:%S')}")
                        elif btk_status == "ACCESSIBLE":
                            logger.info(f"✅ ACCESSIBLE: {domain} (BTK)")
                        elif btk_status == "CAPTCHA_WRONG":
                            logger.warning(f"⚠️ CAPTCHA was incorrect for {domain}, retrying...")
                            # If CAPTCHA was wrong, we need to restart the solve_captcha_with_retry loop
                            # This requires a more complex state management, but for now,
                            # we'll just log and continue, as the retry logic handles it.
                            pass
                        else:
                            logger.warning(f"⚠️ UNKNOWN: {domain} (BTK) - trying direct access")
                            # Fallback to direct access check
                            status = self.check_domain_status(domain)
                            if status == "BLOCKED":
                                logger.info(f"🚫 BLOCKED: {domain} (Direct Access)")
                                self.send_telegram_message(f"🚨 BTK Block Alert\n\n🚫 {domain}\nMethod: Direct Access Detection\n\n⏰ Time: {datetime.now().strftime('%H:%M:%S')}")
                            elif status == "ACCESSIBLE":
                                logger.info(f"✅ ACCESSIBLE: {domain} (Direct Access)")
                            else:
                                logger.error(f"❌ ERROR: {domain} (Check Failed)")
                    else:
                        logger.warning(f"⚠️ BTK website failed for {domain}, trying direct access")
                        
                        # Fallback to direct access check
                        status = self.check_domain_status(domain)
                        if status == "BLOCKED":
                            logger.info(f"🚫 BLOCKED: {domain} (Direct Access)")
                            self.send_telegram_message(f"🚨 BTK Block Alert\n\n🚫 {domain}\nMethod: Direct Access Detection\n\n⏰ Time: {datetime.now().strftime('%H:%M:%S')}")
                        elif status == "ACCESSIBLE":
                            logger.info(f"✅ ACCESSIBLE: {domain} (Direct Access)")
                        else:
                            logger.error(f"❌ ERROR: {domain} (Check Failed)")
                    
                    # Wait between domains to avoid rate limiting
                    time.sleep(2)
                
                logger.info(f"\n📊 Summary: {len(domains)} domains checked")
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

    def human_like_delay(self, min_seconds=1, max_seconds=3):
        """Add random human-like delays"""
        delay = random.uniform(min_seconds, max_seconds)
        time.sleep(delay)
        return delay

    def human_like_typing(self, element, text):
        """Type text like a human with random delays between characters"""
        element.clear()
        for char in text:
            element.send_keys(char)
            # Random delay between characters (0.05 to 0.2 seconds)
            time.sleep(random.uniform(0.05, 0.2))
        
        # Small delay after typing
        time.sleep(random.uniform(0.5, 1.5))

    def human_like_mouse_movement(self):
        """Simulate human-like mouse movements"""
        try:
            # Get current window size
            window_size = self.driver.get_window_size()
            width = window_size['width']
            height = window_size['height']
            
            # Generate random mouse movements
            for _ in range(random.randint(2, 5)):
                x = random.randint(100, width - 100)
                y = random.randint(100, height - 100)
                
                # Use JavaScript to move mouse
                self.driver.execute_script(f"""
                    var event = new MouseEvent('mousemove', {{
                        'view': window,
                        'bubbles': true,
                        'cancelable': true,
                        'clientX': {x},
                        'clientY': {y}
                    }});
                    document.dispatchEvent(event);
                """)
                
                time.sleep(random.uniform(0.1, 0.3))
        except:
            pass  # Ignore mouse movement errors

if __name__ == "__main__":
    bot = BTKChromeAutoBot()
    bot.run() 