from selenium.webdriver.common.by import By
from selenium.common.exceptions import NoSuchElementException
from datetime import datetime, timedelta
from typing import Tuple, List, Optional
import time
import re


class SeleniumExtractPostsTool():
    def __init__(self, selectors):
        self.selectors = selectors

    def extract_one_page_urls(self, driver, max_scrolls=100) -> Tuple[bool, str]:
        """
        Extract blog posts' URL and date from a single page with infinite scroll.
    """
        self.driver = driver
        posts_data = []  # Collect data across all pages

        unique_urls = set()
        n_scroll = 0
        n_scrolls_no_new_content = 0  # Track consecutive scrolls with no new content

        print("🔎 Starting infinite scroll extraction...")

        while n_scroll < max_scrolls:
            try:
                # Locate all blog items currently on the page
                blog_items = driver.find_elements(
                    by=self.selectors['blog_item']['selector'],
                    value=self.selectors['blog_item']['value']
                )

                if not blog_items and n_scroll == 0:
                    error_msg = "No blog items found on the page."
                    print(f"⚠️ {error_msg}")
                    return posts_data, error_msg

                # Track how many new posts we find in this iteration
                initial_count = len(unique_urls)

                # Process all blog items
                for blog_item in blog_items:
                    try:
                        blog_url_element = blog_item.find_element(
                            by=self.selectors['blog_url']['selector'],
                            value=self.selectors['blog_url']['value']
                        )
                        blog_url = blog_url_element.get_attribute('href')

                        # Skip if URL is empty or already processed
                        if not blog_url or blog_url in unique_urls:
                            continue

                        unique_urls.add(blog_url)

                        blog_date_element = blog_item.find_element(
                            by=self.selectors['blog_date']['selector'],
                            value=self.selectors['blog_date']['value']
                        )
                        blog_date_text = blog_date_element.text.strip()
                        blog_date = self.process_date(blog_date_text)

                        posts_data.append({
                            "url": blog_url,
                            "date": blog_date
                        })
                        print(
                            f"🔗 Collected blog: {blog_url}, Date: {blog_date}")

                    except Exception as e:
                        print(f"⚠️ Error processing blog item: {e}")
                        continue

                # Check if we found any new posts in this iteration (after processing all items)
                new_posts_found = len(unique_urls) - initial_count

                if new_posts_found == 0:
                    n_scrolls_no_new_content += 1
                    print(f"⚠️ No new posts found after scroll {n_scroll + 1}")

                    # If we haven't found new content in 2 consecutive scrolls, stop
                    if n_scrolls_no_new_content >= 2:
                        print(
                            f"✅ Reached end of content after {n_scroll + 1} scrolls")
                        break
                else:
                    n_scrolls_no_new_content = 0  # Reset counter when we find new content
                    print(
                        f"✅ Found {new_posts_found} new posts in this scroll")

                # Scroll down to load more content
                print(
                    f"📜 Scrolling down (scroll {n_scroll + 1}/{max_scrolls})...")
                driver.execute_script(
                    "window.scrollTo(0, document.body.scrollHeight);")

                # Wait for new content to load
                time.sleep(3)

                n_scroll += 1

            except Exception as e:
                print(f"⚠️ Error during scroll iteration {n_scroll + 1}: {e}")
                n_scroll += 1
                continue

        if n_scroll >= max_scrolls:  # a fallback in case previous conditions don't met.
            print(f"⚠️ Reached maximum scroll limit ({max_scrolls})")

        print(
            f"\n🎉 Extraction complete! Total posts collected: {len(posts_data)}")
        return posts_data, ""

    def change_page(self, next_page_button_dict, page_num, driver) -> Tuple[bool, str]:
        success = False

        next_page_selector_template = next_page_button_dict["value"]
        next_page_selector_value = next_page_selector_template.format(
            page_num=str(page_num))

        try:

            next_page_button = driver.find_element(
                by=next_page_button_dict["selector"], value=next_page_selector_value)
            print("\n🎉 Located the button to change to next page")

            time.sleep(5)

            next_page_button.click()
            print("\n🎉 Changed to next page")

            time.sleep(1)
            success = True
            return success, ""

        except Exception as e:
            print(f"⚠️ Error navigating to page {page_num}: {e}")
            return success, e

    def __call__(self, driver, time_range_days=None) -> List[str]:
        """
        Extract URLs from pages while ensuring only posts within the time_range_days are collected.

        Handles two scenarios:
        1. Single page with infinite scroll (no next_page_button)
        2. Multiple pages with pagination (has next_page_button)
        """
        all_data = []  # Collect valid data across all pages
        page_num = 1

        threshold_date = datetime.now() - timedelta(days=time_range_days if time_range_days else 1)
        has_pagination = self.selectors.get("next_page_button") is not None

        # Scenario 1: Single page with infinite scroll
        if not has_pagination:
            print("📄 Single page mode: Using infinite scroll...\n")
            all_data = self._extract_and_filter(
                driver, threshold_date, time_range_days)

        # Scenario 2: Multiple pages with pagination
        else:
            print("📚 Multi-page mode: Using pagination...\n")
            next_page_button_dict = self.selectors.get("next_page_button")

            while True:
                print(f"\n📖 Scraping Page {page_num}...")

                # Extract and filter data from the current page
                page_data = self._extract_and_filter(
                    driver, threshold_date, time_range_days)

                if not page_data and time_range_days:
                    print(
                        f"\n⛔ No valid posts found on page {page_num}. Stopping scraping.")
                    break

                all_data.extend(page_data)

                # Try to move to the next page
                success, error = self.change_page(
                    next_page_button_dict, page_num + 1, driver)
                if not success:
                    print(
                        f"\n✅ No more pages available. Completed at page {page_num}.")
                    break  # Exit if no more pages

                page_num += 1

        print(f"\n🎉 Scraping completed. Total pages scraped: {page_num}")
        print(f"📊 Total blogs collected: {len(all_data)}")

        return all_data

    def _extract_and_filter(self, driver, threshold_date, time_range_days) -> List[str]:
        """
        Helper method to extract posts and filter by date.
        Reduces code duplication between single-page and multi-page scenarios.

        Returns:
            List of filtered post data
        """
        # Extract data from the current page
        page_data, error = self.extract_one_page_urls(driver)

        if error:
            print(f"⚠️ Error during extraction: {error}")
            return []

        # Filter posts based on time_range_days if provided
        if time_range_days:
            page_data = [
                post for post in page_data
                if post.get("date") and post["date"] >= threshold_date
            ]

        return page_data

    @staticmethod
    def process_date(date_text: str) -> Optional[datetime]:
        """
        Convert raw date text into a datetime object.


        """
        if not date_text:
            return None

        date_text = date_text.strip().lower()
        now = datetime.now()

        # Parse using multiple strategies
        parsers = [
            SeleniumExtractPostsTool._parse_relative_chinese,
            SeleniumExtractPostsTool._parse_relative_english_short,
            SeleniumExtractPostsTool._parse_relative_english_long,
            SeleniumExtractPostsTool._parse_absolute_chinese,
            SeleniumExtractPostsTool._parse_absolute_iso,
            SeleniumExtractPostsTool._parse_absolute_short_date,
        ]

        for parser in parsers:
            result = parser(date_text, now)
            if result:
                return result

        return None

    @staticmethod
    def _parse_relative_chinese(date_text: str, now: datetime) -> Optional[datetime]:

        # Just now
        if date_text in ['剛剛', '刚刚']:
            return now

        patterns = [
            (r'(\d+)\s*秒[鐘钟]?前', 'seconds'),
            (r'(\d+)\s*分[鐘钟]?前', 'minutes'),
            (r'(\d+)\s*小[时時]前', 'hours'),
            (r'(\d+)\s*天前', 'days'),
            (r'(\d+)\s*[週周]前', 'weeks'),
            (r'(\d+)\s*月前', 'months'),
            (r'(\d+)\s*年前', 'years'),
        ]

        for pattern, unit in patterns:
            match = re.search(pattern, date_text)
            if match:
                value = int(match.group(1))
                return SeleniumExtractPostsTool._subtract_time(now, value, unit)

        return None

    @staticmethod
    def _parse_relative_english_short(date_text: str, now: datetime) -> Optional[datetime]:
        """Parse English short relative time: '3d', '2h', '5m', '1w', '2mo', '1y'"""

        match = re.search(r'(\d+)\s*([smhdwMy]|mo)', date_text)
        if not match:
            return None

        value = int(match.group(1))
        unit = match.group(2)

        unit_mapping = {
            's': 'seconds',
            'm': 'minutes',
            'h': 'hours',
            'd': 'days',
            'w': 'weeks',
            'mo': 'months',
            'M': 'months',
            'y': 'years',
        }

        time_unit = unit_mapping.get(unit)
        if time_unit:
            return SeleniumExtractPostsTool._subtract_time(now, value, time_unit)

        return None

    @staticmethod
    def _parse_relative_english_long(date_text: str, now: datetime) -> Optional[datetime]:
        """Parse English long relative time: '3 days ago', '2 hours ago', 'just now'"""
        # Just now variations
        if any(phrase in date_text for phrase in ['just now', 'moments ago', 'a moment ago']):
            return now

        patterns = [
            (r'(\d+)\s*seconds?\s+ago', 'seconds'),
            (r'(\d+)\s*mins?\s+ago', 'minutes'),
            (r'(\d+)\s*minutes?\s+ago', 'minutes'),
            (r'(\d+)\s*hrs?\s+ago', 'hours'),
            (r'(\d+)\s*hours?\s+ago', 'hours'),
            (r'(\d+)\s*days?\s+ago', 'days'),
            (r'(\d+)\s*weeks?\s+ago', 'weeks'),
            (r'(\d+)\s*months?\s+ago', 'months'),
            (r'(\d+)\s*years?\s+ago', 'years'),
        ]

        for pattern, unit in patterns:
            match = re.search(pattern, date_text)
            if match:
                value = int(match.group(1))
                return SeleniumExtractPostsTool._subtract_time(now, value, unit)

        return None

    @staticmethod
    def _parse_absolute_chinese(date_text: str, now: datetime) -> Optional[datetime]:
        """Parse Chinese absolute date: '2024年1月15日'"""
        match = re.search(r'(\d{4})年(\d{1,2})月(\d{1,2})日', date_text)
        if match:
            try:
                year = int(match.group(1))
                month = int(match.group(2))
                day = int(match.group(3))
                return datetime(year, month, day)
            except ValueError:
                return None
        return None

    @staticmethod
    def _parse_absolute_iso(date_text: str, now: datetime) -> Optional[datetime]:
        """Parse  common date formats: '2024-01-15', '2024/01/15'"""

        match = re.search(r'(\d{4})[-/](\d{1,2})[-/](\d{1,2})', date_text)
        if match:
            try:
                year = int(match.group(1))
                month = int(match.group(2))
                day = int(match.group(3))
                return datetime(year, month, day)
            except ValueError:
                return None

        # Try DD-MM-YYYY or DD/MM/YYYY
        match = re.search(r'(\d{1,2})[-/](\d{1,2})[-/](\d{4})', date_text)
        if match:
            try:
                day = int(match.group(1))
                month = int(match.group(2))
                year = int(match.group(3))
                return datetime(year, month, day)
            except ValueError:
                return None

        return None

    @staticmethod
    def _parse_absolute_short_date(date_text: str, now: datetime) -> Optional[datetime]:
        """Parse short absolute date format: 'MM/DD HH:MM' or 'M/D HH:MM' """

        match = re.search(
            r'(\d{1,2})/(\d{1,2})\s+(\d{1,2}):(\d{2})', date_text)
        if match:
            try:
                month = int(match.group(1))
                day = int(match.group(2))
                hour = int(match.group(3))
                minute = int(match.group(4))

                # Determine the year (assumes current or previous year)
                current_year = now.year
                current_month = now.month
                current_day = now.day

                # If the date is in the future, assume it's from last year
                if month > current_month or (month == current_month and day > current_day):
                    year = current_year - 1
                else:
                    year = current_year

                return datetime(year, month, day, hour, minute)
            except ValueError:
                return None

        return None

    @staticmethod
    def _subtract_time(base_time: datetime, value: int, unit: str) -> datetime:
        if unit == 'seconds':
            return base_time - timedelta(seconds=value)
        elif unit == 'minutes':
            return base_time - timedelta(minutes=value)
        elif unit == 'hours':
            return base_time - timedelta(hours=value)
        elif unit == 'days':
            return base_time - timedelta(days=value)
        elif unit == 'weeks':
            return base_time - timedelta(weeks=value)
        elif unit == 'months':
            return base_time - timedelta(days=value * 30)
        elif unit == 'years':
            return base_time - timedelta(days=value * 365)
        else:
            return base_time
