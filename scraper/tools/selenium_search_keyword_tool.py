from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
from typing import Tuple


class SeleniumSearchKeywordTool():
    """
    Selenium tool to search for keywords on a website.
    Locates the search bar, enters the keyword, and submits the search.
    """

    def __init__(self, selectors):
        self.selectors = selectors

    def __call__(self, driver, keyword) -> Tuple[str, str]:
        """
        Perform a keyword search on the website.

      
        """
        self.driver = driver
        current_url = driver.current_url  # Store the current URL before search

        search_bar_selector = self.selectors['search_bar']['selector']
        search_bar_value = self.selectors['search_bar']['value']

        try:
            print(
                f"\n🔎 Locating search bar with selector: {search_bar_selector}, value: {search_bar_value}")

            search_bar = self.driver.find_element(
                by=search_bar_selector, value=search_bar_value)

            print(f"🔎 Typing '{keyword}' into search bar...")
            search_bar.clear()
            search_bar.send_keys(keyword)

            print("🔎 Submitting search...")
            search_bar.send_keys(Keys.RETURN)

            print("✅ Submitted search")

            # Wait for the URL to change (indicating navigation to results page)
            print("⏳ Waiting for results page to load...")
            time.sleep(3)  # Give the page time to navigate

            result_page_url = self.driver.current_url

            return result_page_url, ""

        except Exception as e:
            error_msg = f"Failed to perform search: {e}"
            print(f"⚠️ {error_msg}")
            return None, error_msg
