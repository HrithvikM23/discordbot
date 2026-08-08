import aiohttp
import asyncio
import json

async def test_epic_graphql():
    url = "https://store.epicgames.com/graphql"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Content-Type": "application/json",
    }
    payload = {
        "query": """
        query freeGamesQuery($locale: String, $country: String, $allowCountries: String) {
          Catalog {
            searchStore(locale: $locale, country: $country, allowCountries: $allowCountries) {
              elements {
                title
                id
                description
                keyImages {
                  type
                  url
                }
                productSlug
                urlSlug
                price(country: $country) {
                  totalPrice {
                    originalPrice
                    discountPrice
                    fmtPrice(intermediate: false) {
                      originalPrice
                      discountPrice
                    }
                  }
                }
                promotions {
                  promotionalOffers {
                    promotionalOffers {
                      startDate
                      endDate
                      discountSetting {
                        discountType
                        discountPercentage
                      }
                    }
                  }
                }
              }
            }
          }
        }
        """,
        "variables": {"locale": "en-US", "country": "IN", "allowCountries": "IN"}
    }
    try:
        async with aiohttp.ClientSession(headers=headers) as session:
            async with session.post(url, json=payload, timeout=10) as resp:
                print("Epic GraphQL Status:", resp.status)
                if resp.status == 200:
                    data = await resp.json()
                    elements = data.get("data", {}).get("Catalog", {}).get("searchStore", {}).get("elements", [])
                    print("Elements found:", len(elements))
                    for item in elements[:5]:
                        print("  - Game:", item.get("title"))
    except Exception as e:
        print("Epic GraphQL Error:", e)

if __name__ == "__main__":
    asyncio.run(test_epic_graphql())
