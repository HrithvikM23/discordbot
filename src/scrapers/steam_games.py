import aiohttp
import logging
from typing import List
from models import Deal
from scrapers.base_scraper import BaseScraper

logger = logging.getLogger("SteamScraper")

class SteamScraper(BaseScraper):
    CHEAPSHARK_API = "https://www.cheapshark.com/api/1.0/deals?storeID=1&onSale=1&sortBy=Discount"
    STEAM_FEATURED_API = "https://store.steampowered.com/api/featuredcategories/?cc=in"
    STEAM_APPDETAILS_API = "https://store.steampowered.com/api/appdetails"

    async def _fetch_steam_regional_prices(self, session: aiohttp.ClientSession, app_ids: List[str]) -> dict:
        """Fetches official Steam Store Indian regional pricing (cc=in) for a list of app IDs."""
        prices = {}
        if not app_ids:
            return prices

        # Process in batches of 20 app IDs to respect Steam API limits
        for i in range(0, len(app_ids), 20):
            batch = app_ids[i:i+20]
            ids_str = ",".join(batch)
            url = f"{self.STEAM_APPDETAILS_API}?appids={ids_str}&cc=in&filters=price_overview"
            try:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        for app_id_str, details in data.items():
                            if details and details.get("success") and details.get("data"):
                                price_overview = details["data"].get("price_overview")
                                if price_overview:
                                    prices[app_id_str] = price_overview
            except Exception as e:
                logger.debug(f"Error fetching batch Steam regional prices: {e}")

        return prices

    async def fetch_deals(self, min_discount: float = 0.0) -> List[Deal]:
        deals = []
        seen_ids = set()

        try:
            async with aiohttp.ClientSession(headers=self.headers) as session:
                # Method 1: Fetch direct Steam Featured Specials (Official Steam INR pricing)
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

                                    app_id = str(item.get("id"))
                                    deal_id = f"steam_{app_id}"
                                    if deal_id in seen_ids:
                                        continue
                                    seen_ids.add(deal_id)

                                    title = item.get("name")
                                    currency = item.get("currency", "INR")
                                    symbol = "₹" if currency == "INR" else f"{currency} "

                                    orig_val = (item.get("original_price") or 0) / 100.0
                                    final_val = (item.get("final_price") or 0) / 100.0
                                    is_free = final_val == 0

                                    deal = Deal(
                                        id=deal_id,
                                        title=self.clean_text(title),
                                        store="Steam",
                                        url=f"https://store.steampowered.com/app/{app_id}",
                                        original_price=f"{symbol}{orig_val:,.0f}",
                                        deal_price="FREE" if is_free else f"{symbol}{final_val:,.0f}",
                                        discount_percent=round(disc_pct, 1),
                                        image_url=item.get("header_image"),
                                        category="Gaming",
                                        description=f"Official Steam Special: {disc_pct:.0f}% off!",
                                        is_free=is_free
                                    )
                                    deals.append(deal)
                                except Exception as item_err:
                                    logger.debug(f"Error parsing Steam special item: {item_err}")
                except Exception as e:
                    logger.error(f"Error fetching Steam featured specials: {e}")

                # Method 2: Fetch from CheapShark and query official Steam API for INR regional prices
                try:
                    async with session.get(self.CHEAPSHARK_API, timeout=aiohttp.ClientTimeout(total=15)) as response:
                        if response.status == 200:
                            raw_data = await response.json()
                            
                            # Filter items matching min_discount
                            cs_items = []
                            app_ids_to_fetch = []
                            for item in raw_data:
                                savings = float(item.get("savings", 0))
                                if savings >= min_discount:
                                    cs_items.append(item)
                                    s_id = str(item.get("steamAppID", ""))
                                    if s_id and s_id != "None":
                                        app_ids_to_fetch.append(s_id)

                            # Fetch official Steam INR regional prices for these games
                            regional_prices = await self._fetch_steam_regional_prices(session, app_ids_to_fetch)

                            for item in cs_items:
                                try:
                                    savings = float(item.get("savings", 0))
                                    title = item.get("title")
                                    steam_app_id = str(item.get("steamAppID", ""))
                                    norm_price = item.get("normalPrice", "0")
                                    sale_price = item.get("salePrice", "0")
                                    thumb = item.get("thumb")

                                    deal_id = f"steam_{steam_app_id or item.get('dealID')}"
                                    if deal_id in seen_ids:
                                        continue
                                    seen_ids.add(deal_id)

                                    url = f"https://store.steampowered.com/app/{steam_app_id}" if steam_app_id and steam_app_id != "None" else f"https://www.cheapshark.com/redirect?dealID={item.get('dealID')}"
                                    
                                    # Use official Steam Indian regional pricing if available
                                    reg_info = regional_prices.get(steam_app_id)
                                    if reg_info:
                                        orig_inr = reg_info.get("initial_formatted") or self.convert_usd_to_inr(norm_price)
                                        deal_inr = reg_info.get("final_formatted") or self.convert_usd_to_inr(sale_price)
                                        disc_val = float(reg_info.get("discount_percent", savings))
                                    else:
                                        try:
                                            is_free = float(sale_price) == 0
                                        except (ValueError, TypeError):
                                            is_free = False
                                        orig_inr = self.convert_usd_to_inr(norm_price)
                                        deal_inr = "FREE" if is_free else self.convert_usd_to_inr(sale_price)
                                        disc_val = round(savings, 1)

                                    is_free = deal_inr.upper() == "FREE" or deal_inr == "₹0"

                                    deal = Deal(
                                        id=deal_id,
                                        title=self.clean_text(title),
                                        store="Steam",
                                        url=url,
                                        original_price=orig_inr,
                                        deal_price=deal_inr,
                                        discount_percent=disc_val,
                                        image_url=thumb or (f"https://cdn.akamai.steamstatic.com/steam/apps/{steam_app_id}/header.jpg" if steam_app_id and steam_app_id != "None" else None),
                                        category="Gaming",
                                        description=f"Official Steam India Deal: {disc_val:.0f}% off!",
                                        is_free=is_free
                                    )
                                    deals.append(deal)
                                except Exception as item_err:
                                    logger.debug(f"Error parsing CheapShark item: {item_err}")
                except Exception as e:
                    logger.error(f"Error fetching Steam deals via CheapShark: {e}")

        except Exception as session_e:
            logger.error(f"Error creating aiohttp session in SteamScraper: {session_e}")

        return deals

