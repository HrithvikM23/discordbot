import asyncio
import logging
import sys
from scrapers.epic_games import EpicGamesScraper
from scrapers.steam_games import SteamScraper
from scrapers.amazon_flipkart import AmazonFlipkartScraper

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

logging.basicConfig(level=logging.INFO)

async def main():
    print("--- Testing Epic Games Scraper ---")
    epic = EpicGamesScraper()
    epic_deals = await epic.fetch_deals(min_discount=80.0)
    print(f"Fetched {len(epic_deals)} Epic Games deals:")
    for d in epic_deals[:3]:
        print(f"  [{d.store}] {d.title} | Discount: {d.discount_percent}% | Price: {d.deal_price} (Was: {d.original_price})")
        print(f"   URL: {d.url}")

    print("\n--- Testing Steam Scraper ---")
    steam = SteamScraper()
    steam_deals = await steam.fetch_deals(min_discount=80.0)
    print(f"Fetched {len(steam_deals)} Steam deals:")
    for d in steam_deals[:3]:
        print(f"  [{d.store}] {d.title} | Discount: {d.discount_percent}% | Price: {d.deal_price} (Was: {d.original_price})")
        print(f"   URL: {d.url}")

    print("\n--- Testing Amazon / Flipkart Tech Scraper ---")
    af = AmazonFlipkartScraper()
    af_deals = await af.fetch_deals(min_discount=80.0)
    print(f"Fetched {len(af_deals)} Amazon/Flipkart Tech deals:")
    for d in af_deals[:5]:
        print(f"  [{d.store}] {d.title} | Discount: {d.discount_percent}% | Price: {d.deal_price} (Was: {d.original_price})")
        print(f"   URL: {d.url}")

if __name__ == "__main__":
    asyncio.run(main())
