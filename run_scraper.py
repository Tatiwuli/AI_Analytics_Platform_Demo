

from scraper import MarketScraper
import sys
from pathlib import Path


project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))


def main():
   
    home_url = "https://www.dcard.tw/f"
    keyword = "iPhone"
    time_range_days = 3  # Look back 3 days

    print("=" * 60)
    print("🚀 AI Analytics Platform - Web Scraper")
    print("=" * 60)
    print(f"URL: {home_url}")
    print(f"Keyword: {keyword}")
    print(f"Time Range: {time_range_days} days")
    print("=" * 60)
    print()

    
    scraper = MarketScraper(home_url=home_url, keyword=keyword)

    try:
        
        posts_urls = scraper.scrape(time_range_days=time_range_days)

      
        print("\n" + "=" * 60)
        print("✅ Scraping Completed Successfully!")
        print("=" * 60)

        if posts_urls:
            print(f"\n📊 Found {len(posts_urls)} posts:")
            print("-" * 60)
            for idx, url in enumerate(posts_urls, 1):
                print(f"{idx}. {url}")
        else:
            print("\n⚠️  No posts found matching your criteria.")

        print("\n" + "=" * 60)

    except KeyboardInterrupt:
        print("\n\n⚠️  Process interrupted by user.")
        scraper.close_driver()

    except Exception as e:
        print(f"\n❌ Error during scraping: {e}")
        scraper.close_driver()

if __name__ == "__main__":
    main()
