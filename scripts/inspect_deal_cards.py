import aiohttp
import asyncio
from bs4 import BeautifulSoup
import re
import json

async def inspect_cards():
    url = "https://www.desidime.com/categories/electronics"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    }
    async with aiohttp.ClientSession(headers=headers) as session:
        async with session.get(url, timeout=10) as resp:
            html = await resp.text()
            soup = BeautifulSoup(html, "html.parser")

            # Look for JSON data embedded in page or HTML elements
            scripts = soup.find_all("script", type="application/ld+json")
            print("Found ld+json scripts:", len(scripts))

            deal_items = soup.select(".deal-tile, .deal-detail, div[data-deal-id], article, li.deal")
            print("Found deal item selectors:", len(deal_items))

            # Or find deal anchors and parent containers
            anchors = soup.find_all("a", href=re.compile(r'/deals/[a-z0-9\-]+'))
            print("Found deal anchors:", len(anchors))

            for a in anchors[:10]:
                parent = a.find_parent(["div", "li", "article"])
                if parent:
                    text = parent.get_text(" ", strip=True)
                    img = parent.find("img")
                    img_src = img.get("src") or img.get("data-src") if img else None
                    # Encode safe printing
                    safe_text = text.encode('ascii', 'ignore').decode('ascii')
                    print(f"\n--- Deal Card ---\nText: {safe_text[:200]}\nImg: {img_src}")

if __name__ == "__main__":
    asyncio.run(inspect_cards())
