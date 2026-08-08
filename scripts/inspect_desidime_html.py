import aiohttp
import asyncio
from bs4 import BeautifulSoup
import re

async def parse_desidime_deals():
    urls = [
        ("Electronics", "https://www.desidime.com/categories/electronics"),
        ("Amazon", "https://www.desidime.com/stores/amazon-india"),
        ("Flipkart", "https://www.desidime.com/stores/flipkart")
    ]
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"
    }

    async with aiohttp.ClientSession(headers=headers) as session:
        for name, url in urls:
            try:
                async with session.get(url, timeout=10) as resp:
                    print(f"\n--- {name} (Status: {resp.status}) ---")
                    if resp.status == 200:
                        html = await resp.text()
                        soup = BeautifulSoup(html, "html.parser")

                        # Look for deal cards or list items
                        deal_cards = soup.find_all("div", class_=lambda c: c and ("deal" in c or "card" in c or "grid" in c))
                        links = soup.find_all("a", href=re.compile(r'/deals/'))
                        print(f"Found {len(links)} deal links on page!")

                        unique_deals = set()
                        for a in links[:15]:
                            title = a.get_text(strip=True)
                            href = a.get("href")
                            if href and title and len(title) > 10 and href not in unique_deals:
                                unique_deals.add(href)
                                print(f"  Deal: {title} -> https://www.desidime.com{href}")
            except Exception as e:
                print(f"Error {name}: {e}")

if __name__ == "__main__":
    asyncio.run(parse_desidime_deals())
