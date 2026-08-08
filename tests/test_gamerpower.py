import aiohttp
import asyncio

async def test_gamerpower():
    url = "https://www.gamerpower.com/api/giveaways?platform=epic-games-store"
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        async with aiohttp.ClientSession(headers=headers) as session:
            async with session.get(url, timeout=10) as resp:
                print("GamerPower Epic Status:", resp.status)
                if resp.status == 200:
                    data = await resp.json()
                    print(f"GamerPower Epic Giveaways Count: {len(data)}")
                    for item in data[:3]:
                        print(f"  - Title: {item.get('title')}")
                        print(f"    Worth: {item.get('worth')}")
                        print(f"    Link: {item.get('open_giveaway_url') or item.get('open_giveaway')}")
                        print(f"    Image: {item.get('image')}")
                        print(f"    End Date: {item.get('end_date')}")
    except Exception as e:
        print("GamerPower Error:", e)

async def test_gamerpower_steam():
    url = "https://www.gamerpower.com/api/giveaways?platform=steam"
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        async with aiohttp.ClientSession(headers=headers) as session:
            async with session.get(url, timeout=10) as resp:
                print("GamerPower Steam Status:", resp.status)
                if resp.status == 200:
                    data = await resp.json()
                    print(f"GamerPower Steam Giveaways Count: {len(data)}")
                    for item in data[:3]:
                        print(f"  - Title: {item.get('title')} | Worth: {item.get('worth')}")
    except Exception as e:
        print("GamerPower Steam Error:", e)

if __name__ == "__main__":
    asyncio.run(test_gamerpower())
    asyncio.run(test_gamerpower_steam())
