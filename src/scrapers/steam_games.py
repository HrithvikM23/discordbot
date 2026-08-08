import aiohttp
import logging
from typing import List
from models import Deal
from scrapers.base_scraper import BaseScraper

logger = logging.getLogger("SteamScraper")

class SteamScraper(BaseScraper):
    CHEAPSHARK_API = "https://www.cheapshark.com/api/1.0/deals?storeID=1&onSale=1&sortBy=Discount"
    STEAM_FEATURED_API = "https://store.steampowered.com/api/featuredcategories/"

    async def fetch_deals(self, min_discount: float = 80.0) -> List[Deal]:
        deals = []
        seen_ids = set()

        try:
            async with aiohttp.ClientSession(headers=self.headers) as session:
                # Method 1: Fetch from CheapShark API for Steam
                try:
                    async with session.get(self.CHEAPSHARK_API, timeout=aiohttp.ClientTimeout(total=15)) as response:
                        if response.status == 200:
                            data = await response.json()
                            for item in data:
                                try:
                                    savings = float(item.get("savings", 0))
                                    if savings < min_discount:
                                        continue

                                    title = item.get("title")
                                    steam_app_id = item.get("steamAppID")
                                    norm_price = item.get("normalPrice", "0")
                                    sale_price = item.get("salePrice", "0")
                                    thumb = item.get("thumb")

                                    deal_id = f"steam_{steam_app_id or item.get('dealID')}"
                                    if deal_id in seen_ids:
                                        continue
                                    seen_ids.add(deal_id)

                                    url = f"https://store.steampowered.com/app/{steam_app_id}" if steam_app_id else f"https://www.cheapshark.com/redirect?dealID={item.get('dealID')}"
                                    try:
                                        is_free = float(sale_price) == 0
                                    except (ValueError, TypeError):
                                        is_free = False

                                    deal = Deal(
                                        id=deal_id,
                                        title=self.clean_text(title),
                                        store="Steam",
                                        url=url,
                                        original_price=f"${norm_price}",
                                        deal_price="FREE" if is_free else f"${sale_price}",
                                        discount_percent=round(savings, 1),
                                        image_url=thumb or (f"https://cdn.akamai.steamstatic.com/steam/apps/{steam_app_id}/header.jpg" if steam_app_id else None),
                                        category="Gaming",
                                        description=f"Great Steam deal with {round(savings, 1)}% discount!",
                                        is_free=is_free
                                    )
                                    deals.append(deal)
                                except Exception as item_err:
                                    logger.debug(f"Error parsing CheapShark item: {item_err}")
                except Exception as e:
                    logger.error(f"Error fetching Steam deals via CheapShark: {e}")

                # Method 2: Fetch directly from Steam Featured Categories API
                try:
                    async with session.get(self.STEAM_FEATURED_API, timeout=aiohttp.ClientTimeout(total=15)) as response:
                        if response.status == 200:
                            data = await response.json()
                            specials = data.get("specials", {}).get("items", [])
                            for item in specials:
                                try:
                                    disc_pct = float(item.get("discount_percent", 0))
                                    if disc_pct < min_discount:
                                        continue

                                    app_id = item.get("id")
                                    deal_id = f"steam_{app_id}"
                                    if deal_id in seen_ids:
                                        continue
                                    seen_ids.add(deal_id)

                                    title = item.get("name")
                                    currency = item.get("currency", "INR")
                                    symbol = "₹" if currency == "INR" else f"{currency} "

                                    orig_price = (item.get("original_price") or 0) / 100.0
                                    final_price = (item.get("final_price") or 0) / 100.0
                                    is_free = final_price == 0

                                    deal = Deal(
                                        id=deal_id,
                                        title=self.clean_text(title),
                                        store="Steam",
                                        url=f"https://store.steampowered.com/app/{app_id}",
                                        original_price=f"{symbol}{orig_price:.2f}",
                                        deal_price="FREE" if is_free else f"{symbol}{final_price:.2f}",
                                        discount_percent=round(disc_pct, 1),
                                        image_url=item.get("header_image"),
                                        category="Gaming",
                                        description=f"Official Steam Special: {disc_pct}% off!",
                                        is_free=is_free
                                    )
                                    deals.append(deal)
                                except Exception as item_err:
                                    logger.debug(f"Error parsing Steam special item: {item_err}")
                except Exception as e:
                    logger.error(f"Error fetching Steam featured specials: {e}")
        except Exception as session_e:
            logger.error(f"Error creating aiohttp session in SteamScraper: {session_e}")

        return deals
