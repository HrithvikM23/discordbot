import aiohttp
import asyncio

async def inspect_raw():
    url = "https://www.desidime.com/categories/electronics.rss"
    headers = {"User-Agent": "Mozilla/5.0"}
    async with aiohttp.ClientSession(headers=headers) as session:
        async with session.get(url, timeout=10) as resp:
            text = await resp.text()
            print("HTTP Status:", resp.status)
            print("First 1500 chars:\n")
            print(text[:1500])

if __name__ == "__main__":
    asyncio.run(inspect_raw())
