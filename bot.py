import time
from selenium import webdriver
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

RAG_URL = "https://diabetesbpairagpipeline-egnh5crjjtbher5eczhmwx.streamlit.app/"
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


def find_element_in_any_frame(driver, by, value, timeout=75):
    """Searches default content and all iframes until a matching visible element is found."""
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
                        print(f"[{app_name}] Waiting for Streamlit app to boot...")
                        time.sleep(25)
                        return True
            except Exception:
                pass
        time.sleep(1)

    print(f"[{app_name}] No wake-up button found or app already awake.")
    return False


def wait_for_streamlit_shell(driver, app_name, timeout=75):
    """Waits until Streamlit renders its main app container in root or any iframe."""
    print(f"[{app_name}] Waiting for Streamlit app container...")
    find_element_in_any_frame(
        driver,
        By.CSS_SELECTOR,
        '[data-testid="stApp"], [data-testid="stMain"], .stApp',
        timeout=timeout,
    )
    print(f"[{app_name}] Streamlit shell is ready.")


def wake_up_app_if_needed(url, app_name):
    print(f"\n--- Checking {app_name} ---")
    print(f"Opening URL: {url}")
    driver.get(url)
    time.sleep(5)

    click_wake_button_if_present(driver, app_name)
    wait_for_streamlit_shell(driver, app_name, timeout=75)


def capture_failure_screenshot(filename, app_name):
    try:
        driver.switch_to.default_content()
        driver.save_screenshot(filename)
        print(f"[{app_name}] Saved '{filename}'")
    except Exception as shot_err:
        print(f"[{app_name}] Could not save screenshot '{filename}': {shot_err}")


# ==========================================
# PART 1: RAG BOT AUTOMATION
# ==========================================
try:
    wake_up_app_if_needed(RAG_URL, "RAG Bot")

    print("[RAG Bot] Searching for chat input box...")
    input_box = find_element_in_any_frame(
        driver,
        By.CSS_SELECTOR,
        'textarea[data-testid="stChatInputTextArea"], [data-testid="stChatInput"] textarea, textarea',
        timeout=75,
    )

    print("[RAG Bot] Typing message and sending...")
    driver.execute_script("arguments[0].scrollIntoView(true);", input_box)
    try:
        input_box.click()
    except Exception:
        driver.execute_script("arguments[0].click();", input_box)

    input_box.send_keys("Hello")
    input_box.send_keys(Keys.RETURN)

    time.sleep(10)
    print("[RAG Bot] SUCCESS: Message sent successfully.")

except Exception as e:
    print(f"[RAG Bot] ERROR: {e}")
    capture_failure_screenshot("rag_error.png", "RAG Bot")


# ==========================================
# PART 2: CAR PRICE PREDICTOR AUTOMATION
# ==========================================
try:
    wake_up_app_if_needed(CAR_URL, "Car Price App")

    print("[Car Price App] Searching for button...")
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
