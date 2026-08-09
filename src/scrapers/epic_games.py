import aiohttp
import logging
import hashlib
from typing import List
from models import Deal
from scrapers.base_scraper import BaseScraper

logger = logging.getLogger("EpicScraper")

class EpicGamesScraper(BaseScraper):
    GAMERPOWER_EPIC_API = "https://www.gamerpower.com/api/giveaways?platform=epic-games-store"

    async def fetch_deals(self, min_discount: float = 80.0) -> List[Deal]:
        deals = []
        seen_ids = set()

        # Source 1: GamerPower API (100% OFF / Free Games on Epic Store)
        try:
            async with aiohttp.ClientSession(headers=self.headers) as session:
                async with session.get(self.GAMERPOWER_EPIC_API, timeout=aiohttp.ClientTimeout(total=12)) as response:
                    if response.status == 200:
                        data = await response.json(content_type=None)
                        if not isinstance(data, list):
                            return deals
                        for item in data:
                            try:
                                title = item.get("title", "").replace("(Epic Games) Giveaway", "").strip()
                                title_lower = title.lower()
                                if any(kw in title_lower for kw in {"code", "codes", "dlc", "pack", "loot", "item", "currency", "playtest", "skin", "add-on", "addon", "cosmetic", "beta", "key", "in-game", "reward"}):
                                    continue

                                giveaway_url = item.get("open_giveaway_url") or item.get("open_giveaway") or item.get("giveaway_url") or ""

                                if self.is_f2p_or_generic_link(title, giveaway_url):
                                    continue

                                worth = item.get("worth", "N/A")
                                image_url = item.get("image")
                                end_date = item.get("end_date")
                                item_id = f"epic_gp_{item.get('id', hashlib.md5(title.encode()).hexdigest()[:12])}"

                                if item_id in seen_ids:
                                    continue
                                seen_ids.add(item_id)

                                worth_inr = self.convert_usd_to_inr(worth)

                                deal = Deal(
                                    id=item_id,
                                    title=self.clean_text(title),
                                    store="Epic Games",
                                    url=giveaway_url or "https://store.epicgames.com/free-games",
                                    original_price=worth_inr if worth_inr != "N/A" else "₹0",
                                    deal_price="FREE (100% OFF)",
                                    discount_percent=100.0,
                                    image_url=image_url,
                                    category="Gaming",
                                    description=f"🎁 Official Epic Games Free Game! Expires: {end_date or 'Limited Time'}",
                                    is_free=True,
                                    expires_at=end_date
                                )
                                deals.append(deal)
                            except Exception as item_err:
                                logger.debug(f"Error parsing GamerPower item: {item_err}")
        except Exception as e:
            logger.error(f"Error fetching Epic Games deals via GamerPower: {e}")

        return deals
