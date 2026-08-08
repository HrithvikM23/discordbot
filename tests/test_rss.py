import aiohttp
import asyncio
import xml.etree.ElementTree as ET

async def test_desidime_rss_urls():
    urls = [
        "https://www.desidime.com/deals.rss",
        "https://www.desidime.com/rss/new_deals.rss",
        "https://www.desidime.com/rss/popular_deals.rss",
        "https://www.desidime.com/categories/electronics.rss",
        "https://www.desidime.com/stores/amazon-india.rss",
        "https://www.desidime.com/stores/flipkart.rss"
    ]
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    async with aiohttp.ClientSession(headers=headers) as session:
        for u in urls:
            try:
                async with session.get(u, timeout=10) as resp:
                    print(f"URL: {u} -> Status: {resp.status}")
                    if resp.status == 200:
                        text = await resp.text()
                        print(f"  Length: {len(text)}")
                        root = ET.fromstring(text)
                        items = root.findall(".//item")
                        print(f"  Items count: {len(items)}")
                        if items:
                            t = items[0].find("title")
                            print(f"  Sample item: {t.text if t is not None else 'No title'}")
            except Exception as e:
                print(f"URL: {u} -> Error: {e}")

if __name__ == "__main__":
    asyncio.run(test_desidime_rss_urls())
