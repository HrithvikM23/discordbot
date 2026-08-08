import aiohttp
import asyncio
import socket
import json

async def test_epic():
    url = "https://store-site-backend-static.akamaized.net/freeGamesPromotions?locale=en-US&country=IN&allowCountries=IN"
    conn = aiohttp.TCPConnector(family=socket.AF_INET, ssl=False)
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    try:
        async with aiohttp.ClientSession(connector=conn, headers=headers) as session:
            async with session.get(url, timeout=10) as resp:
                print("Epic Status:", resp.status)
                if resp.status == 200:
                    data = await resp.json()
                    elements = data.get("data", {}).get("Catalog", {}).get("searchStore", {}).get("elements", [])
                    print(f"Epic Elements Count: {len(elements)}")
                    for el in elements:
                        print("  - Title:", el.get("title"))
    except Exception as e:
        print("Epic error:", e)

async def test_desidime():
    urls = [
        "https://www.desidime.com/rss/promoted_deals.rss",
        "https://www.desidime.com/rss/forum/deals/electronics.rss",
        "https://www.desidime.com/rss/top_deals.rss"
    ]
    conn = aiohttp.TCPConnector(family=socket.AF_INET, ssl=False)
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    for url in urls:
        try:
            async with aiohttp.ClientSession(connector=conn, headers=headers) as session:
                async with session.get(url, timeout=10) as resp:
                    print(f"RSS {url} Status: {resp.status}")
                    if resp.status == 200:
                        text = await resp.text()
                        print(f"  Length: {len(text)}")
        except Exception as e:
            print(f"RSS {url} Error: {e}")

async def main():
    await test_epic()
    await test_desidime()

if __name__ == "__main__":
    asyncio.run(main())
