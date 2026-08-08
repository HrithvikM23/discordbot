import aiohttp
import asyncio
from bs4 import BeautifulSoup
import re

async def test_bs4_rss():
    urls = [
        ("Electronics", "https://www.desidime.com/categories/electronics.rss"),
        ("Amazon India", "https://www.desidime.com/stores/amazon-india.rss"),
        ("Flipkart", "https://www.desidime.com/stores/flipkart.rss")
    ]
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    async with aiohttp.ClientSession(headers=headers) as session:
        for name, url in urls:
            try:
                async with session.get(url, timeout=10) as resp:
                    if resp.status == 200:
                        text = await resp.text()
                        soup = BeautifulSoup(text, "html.parser")
                        items = soup.find_all("item")
                        print(f"[{name}] Found {len(items)} items in RSS!")
                        for item in items[:5]:
                            title = item.find("title")
                            title_str = title.get_text() if title else "No Title"
                            link = item.find("link")
                            link_str = link.get_text() if link else "No Link"
                            print(f"  - {title_str[:80]} | {link_str}")
            except Exception as e:
                print(f"Error {name}: {e}")

if __name__ == "__main__":
    asyncio.run(test_bs4_rss())
