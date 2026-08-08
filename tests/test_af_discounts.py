import asyncio
import sys
from scrapers.amazon_flipkart import AmazonFlipkartScraper

# Force UTF-8 output for Windows console
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

async def main():
    af = AmazonFlipkartScraper()
    for disc in [80.0, 50.0]:
        deals = await af.fetch_deals(min_discount=disc)
        print(f"Min Discount {disc}% -> Fetched {len(deals)} tech deals:")
        for d in deals:
            print(f"  [{d.store}] {d.title} | Discount: {d.discount_percent}% | Price: {d.deal_price} (Was: {d.original_price})")
            print(f"   URL: {d.url}")

if __name__ == "__main__":
    asyncio.run(main())
