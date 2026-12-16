import os
import time
import json
import urllib.error
import urllib.request
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By

RENDER_BASE_URL = "https://diabetes-bp-ai-rag-pipeline-h96v.onrender.com"
CAR_URL = "https://endtoendcarpricepredictionpipeline-rb8enhmfsdb352bflp3n7r.streamlit.app/"


def wake_medipulse():
    print("--- 1. Checking MediPulse (Fast HTTP) ---")
    # Step A: Wake Render Server via /health
    try:
        with urllib.request.urlopen(f"{RENDER_BASE_URL}/health", timeout=60) as resp:
            print(f"[MediPulse] /health status: {resp.status}")
    except Exception as e:
        print(f"[MediPulse] /health error: {e}")
        return False

    # Step B: Test /chat endpoint directly (no browser needed)
    try:
        payload = json.dumps({"query": "Hello", "history": []}).encode("utf-8")
        req = urllib.request.Request(
            f"{RENDER_BASE_URL}/chat",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            reply = resp.read().decode("utf-8", errors="replace")[:80]
            print(f"[MediPulse] /chat status: {resp.status} | Reply: {reply.strip()}")
            return True
    except Exception as e:
        print(f"[MediPulse] /chat error: {e}")
        return False


def wake_car_app():
    print("\n--- 2. Checking Car Price App (Streamlit) ---")
    chrome_options = Options()
    chrome_options.add_argument("--headless=new")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--window-size=1920,1080")

    driver = webdriver.Chrome(options=chrome_options)
    try:
        driver.get(CAR_URL)
        time.sleep(8)

        # Check root + iframes for Streamlit wake-up button
        contexts = [None] + driver.find_elements(By.TAG_NAME, "iframe")
        wake_xpath = (
            "//button["
            "contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'wake') "
            "or contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'back up') "
            "or contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'yes')"
            "]"
        )
        for frame in contexts:
            driver.switch_to.default_content()
            if frame is not None:
                driver.switch_to.frame(frame)
            for btn in driver.find_elements(By.XPATH, wake_xpath):
                if btn.is_displayed():
                    print("[Car App] Sleeping! Clicking wake-up button...")
                    driver.execute_script("arguments[0].click();", btn)
                    time.sleep(20)
                    print("[Car App] Wake-up triggered successfully.")
                    return True

        print("[Car App] Already awake and active!")
        return True
    except Exception as e:
        print(f"[Car App] Error: {e}")
        return False
    finally:
        driver.quit()


if __name__ == "__main__":
    medi_ok = wake_medipulse()
    car_ok = wake_car_app()
    print(f"\nSummary -> MediPulse: {medi_ok} | Car App: {car_ok}")
