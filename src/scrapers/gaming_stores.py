import aiohttp
import logging
import hashlib
from typing import List
from models import Deal
from scrapers.base_scraper import BaseScraper

logger = logging.getLogger("GamingStoresScraper")

class GamingStoresScraper(BaseScraper):
    """Scraper for full free PC game giveaways (Itch.io, IndieGala, Humble Bundle). Excludes codes, DLCs, in-game items, and Ubisoft."""

    GAMERPOWER_ITCHIO_API = "https://www.gamerpower.com/api/giveaways?platform=itchio"
    GAMERPOWER_PC_API = "https://www.gamerpower.com/api/giveaways?platform=pc"

    CODE_OR_DLC_KEYWORDS = {
        "code", "codes", "dlc", "pack", "loot", "item", "currency", "playtest",
        "skin", "add-on", "addon", "cosmetic", "beta", "key", "in-game", "reward",
        "bundle code", "prime gaming"
    }

    async def fetch_deals(self, min_discount: float = 0.0) -> List[Deal]:
        deals = []
        seen_ids = set()

        endpoints = [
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
                                    title_lower = raw_title.lower()
                                    platforms = str(item.get("platforms", "")).lower()
                                    item_type = str(item.get("type", "")).strip().lower()

                                    # 1. Reject anything that is not a FULL GAME (e.g. DLC, Loot, Early Access playtest, etc.)
                                    if item_type != "game":
                                        continue

                                    # 2. Reject titles containing in-game code, DLC, currency, or cosmetic keywords
                                    if any(kw in title_lower for kw in self.CODE_OR_DLC_KEYWORDS):
                                        continue

                                    # 3. Reject Ubisoft as requested
                                    if "ubisoft" in platforms or "ubisoft" in title_lower:
                                        continue

                                    giveaway_url = item.get("open_giveaway_url") or item.get("open_giveaway") or item.get("giveaway_url") or ""
                                    
                                    # 4. Reject Free-to-Play games or generic developer landing links (e.g. valorant.com)
                                    if self.is_f2p_or_generic_link(raw_title, giveaway_url):
                                        continue

                                    # Determine store
                                    store = default_store
                                    if "itch.io" in platforms or "itch" in title_lower:
                                        store = "Itch.io"
                                    elif "humble" in platforms or "humble" in title_lower:
                                        store = "Humble Bundle"
                                    elif "steam" in platforms or "epic" in platforms or "gog" in platforms:
                                        continue

                                    clean_title = raw_title.replace("(Epic Games) Giveaway", "").replace("(Steam) Giveaway", "").replace("(GOG) Giveaway", "").replace("Giveaway", "").replace("Key", "").strip()
                                    worth = item.get("worth", "N/A")
                                    image_url = item.get("image")
                                    end_date = item.get("end_date")

                                    item_id = f"game_store_{item.get('id', hashlib.md5(clean_title.encode()).hexdigest()[:12])}"
                                    if item_id in seen_ids:
                                        continue
                                    seen_ids.add(item_id)

                                    worth_inr = self.convert_usd_to_inr(worth)

                                    deal = Deal(
                                        id=item_id,
                                        title=self.clean_text(clean_title),
                                        store=store,
                                        url=giveaway_url or "https://www.gamerpower.com",
                                        original_price=worth_inr if worth_inr != "N/A" else "₹0",
                                        deal_price="FREE (100% OFF)",
                                        discount_percent=100.0,
                                        image_url=image_url,
                                        category="Gaming",
                                        description=f"🎁 Official {store} Free Full Game! Expires: {end_date or 'Limited Time'}",
                                        is_free=True,
                                        expires_at=end_date
                                    )
                                    deals.append(deal)
                                except Exception as item_err:
                                    logger.debug(f"Error parsing gaming store item: {item_err}")
                except Exception as e:
                    logger.error(f"Error fetching gaming store deals from {api_url}: {e}")

        return deals
