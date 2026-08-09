import aiohttp
import logging
import hashlib
from typing import List
from models import Deal
from scrapers.base_scraper import BaseScraper

logger = logging.getLogger("GamingStoresScraper")

class GamingStoresScraper(BaseScraper):
    """Scraper for Ubisoft, Itch.io, and PC gaming giveaways/deals."""

    GAMERPOWER_UBISOFT_API = "https://www.gamerpower.com/api/giveaways?platform=ubisoft"
    GAMERPOWER_ITCHIO_API = "https://www.gamerpower.com/api/giveaways?platform=itchio"
    GAMERPOWER_PC_API = "https://www.gamerpower.com/api/giveaways?platform=pc"

    async def fetch_deals(self, min_discount: float = 0.0) -> List[Deal]:
        deals = []
        seen_ids = set()

        endpoints = [
            ("Ubisoft", self.GAMERPOWER_UBISOFT_API),
            ("Itch.io", self.GAMERPOWER_ITCHIO_API),
            ("PC Gaming", self.GAMERPOWER_PC_API)
        ]

        async with aiohttp.ClientSession(headers=self.headers) as session:
            for default_store, api_url in endpoints:
                try:
                    async with session.get(api_url, timeout=aiohttp.ClientTimeout(total=12)) as response:
                        if response.status == 200:
                            data = await response.json(content_type=None)
                            if not isinstance(data, list):
                                continue

                            for item in data:
                                try:
                                    raw_title = item.get("title", "").strip()
                                    platforms = str(item.get("platforms", "")).lower()

                                    # Determine store
                                    store = default_store
                                    if "ubisoft" in platforms or "ubisoft" in raw_title.lower():
                                        store = "Ubisoft"
                                    elif "itch.io" in platforms or "itch" in raw_title.lower():
                                        store = "Itch.io"
                                    elif "humble" in platforms or "humble" in raw_title.lower():
                                        store = "Humble Bundle"
                                    elif "steam" in platforms or "epic" in platforms or "gog" in platforms:
                                        # Avoid duplicate Steam/Epic/GOG items handled by dedicated scrapers
                                        continue

                                    title = raw_title.replace("Giveaway", "").replace("Key", "").strip()
                                    worth = item.get("worth", "N/A")
                                    giveaway_url = item.get("open_giveaway_url") or item.get("open_giveaway") or item.get("giveaway_url")
                                    image_url = item.get("image")
                                    end_date = item.get("end_date")

                                    item_id = f"game_store_{item.get('id', hashlib.md5(title.encode()).hexdigest()[:12])}"
                                    if item_id in seen_ids:
                                        continue
                                    seen_ids.add(item_id)

                                    worth_inr = self.convert_usd_to_inr(worth)

                                    deal = Deal(
                                        id=item_id,
                                        title=self.clean_text(title),
                                        store=store,
                                        url=giveaway_url or "https://www.gamerpower.com",
                                        original_price=worth_inr if worth_inr != "N/A" else "₹0",
                                        deal_price="FREE (100% OFF)",
                                        discount_percent=100.0,
                                        image_url=image_url,
                                        category="Gaming",
                                        description=f"🎁 Official {store} Free Giveaway! Expires: {end_date or 'Limited Time'}",
                                        is_free=True,
                                        expires_at=end_date
                                    )
                                    deals.append(deal)
                                except Exception as item_err:
                                    logger.debug(f"Error parsing gaming store item: {item_err}")
                except Exception as e:
                    logger.error(f"Error fetching gaming store deals from {api_url}: {e}")

        return deals
