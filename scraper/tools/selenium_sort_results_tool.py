from selenium.webdriver.common.keys import Keys
import time
from typing import Tuple


# This class use Selenium to click on a drop down menu and sort by Date

class SeleniumSortResultsTool():
    """
    Selenium tool to sort search results by date.

    Handles two scenarios:
    1. Simple button click (only sort_date_option needed)
    2. Multi-step sorting (sort_menu + sort_date_option)
    """

    def __init__(self, selectors):
        self.selectors = selectors

    def __call__(self, driver) -> Tuple[bool, str]:
        """Output the sorted searched page's URL."""
        self.driver = driver
        success = False

        if "sort_menu" in self.selectors:
            try:
                print("\n🔎 Locating the menu menu for sorting...")
                menu_menu = self.driver.find_element(

                    by=self.selectors['sort_menu']['selector'], value=self.selectors['sort_menu']['value'])

                print("\n 🎉 Located the menu!")
                menu_menu.click()
                print("✅ Clicked on menu menu")

                time.sleep(1)  # Wait for menu to open

            except Exception as e:
                error_msg = f"Failed to locate or click menu menu: {e}"
                print(f"⚠️ {error_msg}")
                return success, error_msg

        # Click the sort option (required for both scenarios)
        try:
            print("\n🔎 Locating the sort option...")
            time.sleep(2)  # Wait for page/menu to be ready

            date_sort_option = self.driver.find_element(
                by=self.selectors['sort_date_option']['selector'],
                value=self.selectors['sort_date_option']['value']
            )

            print("🎉 Located the sort option!")
            date_sort_option.click()
            print("✅ Clicked on sort option")

            # Wait for results to be sorted
            time.sleep(3)
            success = True
            return success, ""

        except Exception as e:
            error_msg = f"Failed to locate or click sort option: {e}"
            print(f"⚠️ {error_msg}")
            return success, error_msg
