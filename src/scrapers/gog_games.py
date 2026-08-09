import aiohttp
import logging
import hashlib
from typing import List
from models import Deal
from scrapers.base_scraper import BaseScraper

logger = logging.getLogger("GogScraper")

class GogScraper(BaseScraper):
    GAMERPOWER_GOG_API = "https://www.gamerpower.com/api/giveaways?platform=gog"
    CHEAPSHARK_GOG_API = "https://www.cheapshark.com/api/1.0/deals?storeID=7&onSale=1&sortBy=Discount"

    async def fetch_deals(self, min_discount: float = 80.0) -> List[Deal]:
        deals = []
        seen_ids = set()

        try:
            async with aiohttp.ClientSession(headers=self.headers) as session:
                # 1. Fetch free GOG games from GamerPower
                try:
                    async with session.get(self.GAMERPOWER_GOG_API, timeout=aiohttp.ClientTimeout(total=12)) as response:
                        if response.status == 200:
                            data = await response.json(content_type=None)
                            if isinstance(data, list):
                                for item in data:
                                    try:
                                        title = item.get("title", "").replace("(GOG) Giveaway", "").replace(" Giveaway", "").strip()
                                        worth = item.get("worth", "N/A")
                                        giveaway_url = item.get("open_giveaway_url") or item.get("open_giveaway") or item.get("giveaway_url") or ""
                                        if self.is_f2p_or_generic_link(title, giveaway_url):
                                            continue

                                        image_url = item.get("image")
                                        end_date = item.get("end_date")
                                        item_id = f"gog_gp_{item.get('id', hashlib.md5(title.encode()).hexdigest()[:12])}"

                                        if item_id in seen_ids:
                                            continue
                                        seen_ids.add(item_id)

                                        worth_inr = self.convert_usd_to_inr(worth)

                                        deal = Deal(
                                            id=item_id,
                                            title=self.clean_text(title),
                                            store="GOG",
                                            url=giveaway_url or "https://www.gog.com/",
                                            original_price=worth_inr if worth_inr != "N/A" else "₹0",
                                            deal_price="FREE (100% OFF)",
                                            discount_percent=100.0,
                                            image_url=image_url,
                                            category="Gaming",
                                            description=f"Official GOG Free Game. Expires: {end_date or 'Limited Time'}",
                                            is_free=True,
                                            expires_at=end_date
                                        )
                                        deals.append(deal)
                                    except Exception as item_err:
                                        logger.debug(f"Error parsing GamerPower GOG item: {item_err}")
                except Exception as e:
                    logger.error(f"Error fetching GOG deals via GamerPower: {e}")

                # 2. Fetch discounted GOG games from CheapShark
                try:
                    async with session.get(self.CHEAPSHARK_GOG_API, timeout=aiohttp.ClientTimeout(total=15)) as response:
                        if response.status == 200:
                            data = await response.json(content_type=None)
                            if isinstance(data, list):
                                for item in data:
                                    try:
                                        savings = float(item.get("savings", 0))
                                        if savings < min_discount:
                                            continue

                                        title = item.get("title")
                                        deal_id_str = item.get("dealID")
                                        norm_price = item.get("normalPrice", "0")
                                        sale_price = item.get("salePrice", "0")
                                        thumb = item.get("thumb")

                                        item_id = f"gog_cs_{deal_id_str or hashlib.md5(title.encode()).hexdigest()[:12]}"
                                        if item_id in seen_ids:
                                            continue
                                        seen_ids.add(item_id)

                                        url = f"https://www.cheapshark.com/redirect?dealID={deal_id_str}"
                                        
                                        try:
                                            is_free = float(sale_price) == 0
                                        except (ValueError, TypeError):
                                            is_free = False

                                        orig_inr = self.convert_usd_to_inr(norm_price)
                                        deal_inr = "FREE" if is_free else self.convert_usd_to_inr(sale_price)

                                        deal = Deal(
                                            id=item_id,
                                            title=self.clean_text(title),
                                            store="GOG",
                                            url=url,
                                            original_price=orig_inr,
                                            deal_price=deal_inr,
                                            discount_percent=round(savings, 1),
                                            image_url=thumb,
                                            category="Gaming",
                                            description=f"Great GOG deal with {round(savings, 1)}% discount!",
                                            is_free=is_free
                                        )
                                        deals.append(deal)
                                    except Exception as item_err:
                                        logger.debug(f"Error parsing CheapShark GOG item: {item_err}")
                except Exception as e:
                    logger.error(f"Error fetching GOG deals via CheapShark: {e}")

        except Exception as session_err:
            logger.error(f"Error creating aiohttp session for GOG scraper: {session_err}")

        return deals
