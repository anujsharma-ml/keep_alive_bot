import time
import urllib.request
from selenium import webdriver
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait

# Apna Render backend URL yahan daalein (jahan FastAPI + static UI hosted hai)
RENDER_BASE_URL = "https://diabetes-bp-ai-rag-pipeline-h96v.onrender.com/"
UI_URL = f"{RENDER_BASE_URL.rstrip('/')}/"
CAR_URL = "https://endtoendcarpricepredictionpipeline-rb8enhmfsdb352bflp3n7r.streamlit.app/"

chrome_options = Options()
chrome_options.add_argument("--headless=new")
chrome_options.add_argument("--no-sandbox")
chrome_options.add_argument("--disable-dev-shm-usage")
chrome_options.add_argument("--window-size=1920,1080")
chrome_options.add_argument(
    "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)

driver = webdriver.Chrome(options=chrome_options)


def ping_render_health(base_url, timeout=25):
    """Pings Render backend first to wake cold-started container quickly."""
    health_url = f"{base_url.rstrip('/')}/health"
    try:
        with urllib.request.urlopen(health_url, timeout=timeout) as resp:
            print(f"[Render Backend] /health status: {resp.status}")
    except Exception as exc:
        print(f"[Render Backend] /health ping notice: {exc}")


def wait_for_element(driver, by, value, timeout=75):
    end_time = time.time() + timeout
    last_exc = None
    while time.time() < end_time:
        try:
            elements = driver.find_elements(by, value)
            for el in elements:
                if el.is_displayed():
                    return el
        except Exception as exc:
            last_exc = exc
        time.sleep(1)
    raise TimeoutException(f"Timed out after {timeout}s looking for {by}='{value}'") from last_exc


def find_element_in_any_frame(driver, by, value, timeout=75):
    """Searches default content and all iframes (for Streamlit apps)."""
    end_time = time.time() + timeout
    last_exc = None

    while time.time() < end_time:
        driver.switch_to.default_content()
        iframes = driver.find_elements(By.TAG_NAME, "iframe")
        contexts = [None] + iframes

        for frame in contexts:
            try:
                driver.switch_to.default_content()
                if frame is not None:
                    driver.switch_to.frame(frame)

                elements = driver.find_elements(by, value)
                for el in elements:
                    if el.is_displayed():
                        return el
            except Exception as exc:
                last_exc = exc

        time.sleep(1)

    driver.switch_to.default_content()
    raise TimeoutException(f"Timed out after {timeout}s looking for {by}='{value}'") from last_exc


def click_wake_button_if_present(driver, app_name):
    """Checks root and iframes for a Streamlit sleep/wake button and clicks it."""
    wake_xpath = (
        "//button["
        "contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'wake') "
        "or contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'back up') "
        "or contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'reboot') "
        "or contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'yes')"
        "]"
    )
    end_time = time.time() + 15
    while time.time() < end_time:
        driver.switch_to.default_content()
        contexts = [None] + driver.find_elements(By.TAG_NAME, "iframe")
        for frame in contexts:
            try:
                driver.switch_to.default_content()
                if frame is not None:
                    driver.switch_to.frame(frame)
                buttons = driver.find_elements(By.XPATH, wake_xpath)
                for btn in buttons:
                    if btn.is_displayed() and btn.is_enabled():
                        print(f"[{app_name}] App was sleeping! Clicking wake-up button...")
                        driver.execute_script("arguments[0].scrollIntoView(true);", btn)
                        driver.execute_script("arguments[0].click();", btn)
                        print(f"[{app_name}] Waiting for app to boot...")
                        time.sleep(25)
                        return True
            except Exception:
                pass
        time.sleep(1)

    print(f"[{app_name}] No wake-up button found or app already awake.")
    return False


def capture_failure_screenshot(filename, app_name):
    try:
        driver.switch_to.default_content()
        driver.save_screenshot(filename)
        print(f"[{app_name}] Saved '{filename}'")
    except Exception as shot_err:
        print(f"[{app_name}] Could not save screenshot '{filename}': {shot_err}")


# ==========================================
# PART 1: MEDIPULSE RENDER BACKEND + NEW STATIC UI
# ==========================================
try:
    ping_render_health(RENDER_BASE_URL)
    print(f"\n--- Checking MediPulse UI ({UI_URL}) ---")
    driver.get(UI_URL)
    time.sleep(3)

    query_input = wait_for_element(driver, By.ID, "queryInput", timeout=75)
    send_btn = wait_for_element(driver, By.ID, "sendBtn", timeout=30)

    driver.execute_script("arguments[0].scrollIntoView(true);", query_input)
    query_input.clear()
    query_input.send_keys("Hello")
    send_btn.click()

    time.sleep(8)
    print("[MediPulse UI] SUCCESS: Page loaded and test query sent.")

except Exception as e:
    print(f"[MediPulse UI] ERROR: {e}")
    capture_failure_screenshot("medipulse_error.png", "MediPulse UI")


# ==========================================
# PART 2: CAR PRICE PREDICTOR AUTOMATION (STREAMLIT)
# ==========================================
try:
    print(f"\n--- Checking Car Price App ({CAR_URL}) ---")
    driver.get(CAR_URL)
    time.sleep(5)

    click_wake_button_if_present(driver, "Car Price App")
    driver.switch_to.default_content()
    find_element_in_any_frame(
        driver,
        By.CSS_SELECTOR,
        '[data-testid="stApp"], [data-testid="stMain"], .stApp',
        timeout=75,
    )

    calc_btn = find_element_in_any_frame(
        driver,
        By.XPATH,
        "//button["
        "contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'calculate') "
        "or contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'predict') "
        "or contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'price')"
        "]",
        timeout=75,
    )

    print("[Car Price App] Clicking action button...")
    driver.execute_script("arguments[0].scrollIntoView(true);", calc_btn)
    driver.execute_script("arguments[0].click();", calc_btn)

    time.sleep(10)
    print("[Car Price App] SUCCESS: Action triggered.")

except Exception as e:
    print(f"[Car Price App] ERROR: {e}")
    capture_failure_screenshot("car_error.png", "Car Price App")

finally:
    driver.quit()
    print("\n--- Automation Script Finished ---")
