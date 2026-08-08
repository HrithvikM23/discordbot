import aiohttp
import asyncio
import socket
from bs4 import BeautifulSoup
import json

async def test_cheapshark_epic():
    url = "https://www.cheapshark.com/api/1.0/deals?storeID=25&onSale=1"
    conn = aiohttp.TCPConnector(family=socket.AF_INET, ssl=False)
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        async with aiohttp.ClientSession(connector=conn, headers=headers) as session:
            async with session.get(url, timeout=10) as resp:
                print("CheapShark Epic Status:", resp.status)
                if resp.status == 200:
                    data = await resp.json()
                    print(f"CheapShark Epic Deals Count: {len(data)}")
                    for d in data[:3]:
                        print(f"  - {d.get('title')} | Discount: {d.get('savings')}% | ${d.get('salePrice')}")
    except Exception as e:
        print("CheapShark Epic Error:", e)

async def test_desidime_html():
    url = "https://www.desidime.com/categories/electronics"
    conn = aiohttp.TCPConnector(family=socket.AF_INET, ssl=False)
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"
    }
    try:
        async with aiohttp.ClientSession(connector=conn, headers=headers) as session:
            async with session.get(url, timeout=10) as resp:
                print("DesiDime Electronics Status:", resp.status)
                if resp.status == 200:
                    html = await resp.text()
                    soup = BeautifulSoup(html, "html.parser")
                    deals = soup.find_all("div", class_=lambda c: c and "deal-tile" in c)
                    if not deals:
                        deals = soup.find_all("li", class_=lambda c: c and "deal" in c)
                    print(f"Found {len(deals)} deal elements on DesiDime Electronics page")
    except Exception as e:
        print("DesiDime HTML Error:", e)

async def test_epic_web():
    url = "https://store.epicgames.com/en-US/free-games"
    conn = aiohttp.TCPConnector(family=socket.AF_INET, ssl=False)
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    try:
        async with aiohttp.ClientSession(connector=conn, headers=headers) as session:
            async with session.get(url, timeout=10) as resp:
                print("Epic Games Web Status:", resp.status)
    except Exception as e:
        print("Epic Web Error:", e)

async def main():
    await test_cheapshark_epic()
    await test_desidime_html()
    await test_epic_web()

if __name__ == "__main__":
    asyncio.run(main())
