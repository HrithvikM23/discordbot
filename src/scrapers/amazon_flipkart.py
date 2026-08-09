import aiohttp
import logging
import hashlib
import re
from bs4 import BeautifulSoup
from typing import List, Optional
from models import Deal
from scrapers.base_scraper import BaseScraper

logger = logging.getLogger("AmazonFlipkartScraper")

class AmazonFlipkartScraper(BaseScraper):
    PAGES_TO_SCRAPE = [
        ("Electronics", "https://www.desidime.com/categories/electronics"),
        ("Amazon India", "https://www.desidime.com/stores/amazon-india"),
        ("Flipkart", "https://www.desidime.com/stores/flipkart"),
        ("Croma", "https://www.desidime.com/stores/croma"),
        ("Reliance Digital", "https://www.desidime.com/stores/reliance-digital"),
        ("Tata CLIQ", "https://www.desidime.com/stores/tatacliq"),
        ("MD Computers", "https://www.desidime.com/stores/md-computers"),
        ("Vedant Computers", "https://www.desidime.com/stores/vedantcomputers"),
        ("PrimeABGB", "https://www.desidime.com/stores/primeabgb"),
        ("All Deals", "https://www.desidime.com/deals")
    ]

    # Amazon/Flipkart physical products are never truly "free" or 99%+ off.
    # Cap computed discounts to reject clickbait/scraping noise.
    MAX_REALISTIC_DISCOUNT = 95.0
    # Minimum deal price for physical products (in ₹). Anything below this is
    # almost certainly a scraping artifact (vote count, timestamp, etc.).
    MIN_DEAL_PRICE = 99.0
    # Minimum original price — reject suspiciously low "original" prices that
    # are clearly not real product MRPs.
    MIN_ORIGINAL_PRICE = 500.0

    async def fetch_deals(self, min_discount: float = 0.0) -> List[Deal]:
        deals = []
        seen_ids = set()

        async with aiohttp.ClientSession(headers=self.headers) as session:
            for page_name, url in self.PAGES_TO_SCRAPE:
                try:
                    async with session.get(url, timeout=aiohttp.ClientTimeout(total=12)) as response:
                        if response.status != 200:
                            continue
                        html = await response.text()
                        page_deals = self._parse_deals_html(html, min_discount, seen_ids, page_url=url)
                        deals.extend(page_deals)
                except Exception as e:
                    logger.error(f"Error scraping {page_name} from {url}: {e}")

        return deals

    def _parse_deals_html(self, html_content: str, min_discount: float, seen_ids: set, page_url: str = "") -> List[Deal]:
        deals = []
        soup = BeautifulSoup(html_content, "html.parser")

        # Find all deal cards or deal containers
        containers = soup.find_all(["div", "li", "article"], class_=re.compile(r'deal|card|grid-tile|topic-tile'))
        
        # Fallback: if containers empty, find deal links
        if not containers:
            containers = [a.find_parent(["div", "li"]) for a in soup.find_all("a", href=re.compile(r'/deals/')) if a.find_parent(["div", "li"])]

        for container in containers:
            if not container:
                continue

            try:
                # Find anchor with deal link
                a_tag = container.find("a", href=re.compile(r'/deals/'))
                if not a_tag:
                    continue

                raw_href = a_tag.get("href")
                if not raw_href:
                    continue
                href_str = str(raw_href)
                if href_str in seen_ids:
                    continue

                raw_title = a_tag.get_text(strip=True) or container.get_text(" ", strip=True)
                if len(raw_title) < 10:
                    continue

                container_text = container.get_text(" ", strip=True)
                text_lower = f"{raw_title} {container_text}".lower()
                url_lower = page_url.lower()

                # Store determination across Indian tech retailers
                if "croma" in url_lower or "croma" in text_lower:
                    store = "Croma"
                elif "reliance" in url_lower or "reliance" in text_lower:
                    store = "Reliance Digital"
                elif "tatacliq" in url_lower or "tatacliq" in text_lower:
                    store = "Tata CLIQ"
                elif "md-computers" in url_lower or "mdcomputers" in url_lower or "md computers" in text_lower:
                    store = "MD Computers"
                elif "vedant" in url_lower or "vedant" in text_lower:
                    store = "Vedant Computers"
                elif "primeabgb" in url_lower or "primeabgb" in text_lower:
                    store = "PrimeABGB"
                elif "flipkart" in url_lower or "flipkart" in text_lower:
                    store = "Flipkart"
                else:
                    store = "Amazon"


                # Category Filtering: Tech/Electronics ONLY, No Groceries/Clothing
                if not self.is_tech_related(raw_title, container_text):
                    continue

                # --- DOM-BASED PRICE & DISCOUNT EXTRACTION (100% Accurate) ---
                dom_deal_price = None
                dom_mrp_price = None
                dom_discount_pct = 0.0
                deal_num = 0.0
                orig_num = 0.0

                # 1. Search for Deal Price element (e.g. font-bold text-primary)
                dp_elem = container.find(class_=lambda x: bool(x and 'font-bold' in str(x) and 'text-primary' in str(x)))
                if dp_elem:
                    dp_match = re.search(r'[\d,]+', dp_elem.get_text(strip=True))
                    if dp_match:
                        try:
                            dom_deal_val = float(dp_match.group(0).replace(',', ''))
                            if dom_deal_val >= self.MIN_DEAL_PRICE:
                                dom_deal_price = dom_deal_val
                                deal_num = dom_deal_val
                        except ValueError:
                            pass

                # 2. Search for MRP / Original Price element (e.g. line-through)
                mrp_elem = container.find(class_=lambda x: bool(x and 'line-through' in str(x)))
                if mrp_elem:
                    mrp_match = re.search(r'[\d,]+', mrp_elem.get_text(strip=True))
                    if mrp_match:
                        try:
                            dom_mrp_val = float(mrp_match.group(0).replace(',', ''))
                            if dom_mrp_val >= self.MIN_ORIGINAL_PRICE:
                                dom_mrp_price = dom_mrp_val
                                orig_num = dom_mrp_val
                        except ValueError:
                            pass

                # 3. Search for explicit discount percentage element (e.g. "(39%)" or "39% OFF")
                pct_match = re.search(r'\((\d{1,3})%\)|(\d{1,3})%\s*(?:off|discount)', container_text, re.IGNORECASE)
                if pct_match:
                    try:
                        dom_discount_pct = float(pct_match.group(1) or pct_match.group(2))
                    except (ValueError, TypeError):
                        pass

                # Use DOM prices if extracted successfully
                if dom_deal_price and dom_mrp_price and dom_mrp_price > dom_deal_price:
                    deal_price = f"₹{dom_deal_price:,.0f}"
                    orig_price = f"₹{dom_mrp_price:,.0f}"
                    discount_pct = dom_discount_pct if dom_discount_pct > 0 else round(((dom_mrp_price - dom_deal_price) / dom_mrp_price) * 100.0, 1)
                else:
                    # Fallback to regex text extraction
                    discount_pct = self._extract_discount_percent(raw_title, container_text)
                    prices = self._extract_prices(raw_title, container_text)
                    orig_price = prices.get("original", "N/A")
                    deal_price = prices.get("deal", "N/A")
                    orig_num = prices["original_num"]
                    deal_num = prices["deal_num"]

                    if orig_num > 0 and deal_num > 0:
                        if deal_num >= orig_num or orig_num < self.MIN_ORIGINAL_PRICE:
                            orig_num = 0.0
                            deal_num = 0.0
                            orig_price = "N/A"
                            deal_price = "N/A"

                    if 0 < deal_num < self.MIN_DEAL_PRICE:
                        continue

                    if discount_pct == 0.0 and orig_num > 0 and deal_num > 0:
                        discount_pct = round(((orig_num - deal_num) / orig_num) * 100.0, 1)

                # Cap unrealistic discounts — Amazon/Flipkart never give 95%+ on electronics
                if discount_pct > self.MAX_REALISTIC_DISCOUNT:
                    logger.debug(f"Skipping deal '{raw_title}': discount {discount_pct}% exceeds realistic cap {self.MAX_REALISTIC_DISCOUNT}%")
                    continue

                # Reject deals where we have NO discount info at all
                if discount_pct == 0.0:
                    continue


                # Filter by min_discount requirement
                if discount_pct < min_discount:
                    continue

                # Extract Image
                image_url: Optional[str] = None
                img_tag = container.find("img")
                if img_tag:
                    raw_img = img_tag.get("src") or img_tag.get("data-src") or img_tag.get("data-original")
                    if raw_img:
                        image_url = str(raw_img)

                # Unique Deal ID
                deal_id_match = re.search(r'-(\d+)$', href_str)
                deal_id_str = deal_id_match.group(1) if deal_id_match else hashlib.md5(href_str.encode()).hexdigest()[:12]
                deal_id = f"{store.lower()}_{deal_id_str}"

                if deal_id in seen_ids:
                    continue
                seen_ids.add(href_str)
                seen_ids.add(deal_id)

                # Use direct buy link (visit.desidime.com) if available so user goes straight to retailer product page
                buy_now_tag = container.find("a", href=re.compile(r'visit\.desidime\.com'))
                buy_now_href = buy_now_tag.get("href") if buy_now_tag else None
                if buy_now_href:
                    buy_url_str = str(buy_now_href)
                    if buy_url_str.startswith('/'):
                        deal_url = f"https://www.desidime.com{buy_url_str}"
                    else:
                        deal_url = buy_url_str
                else:
                    deal_url = f"https://www.desidime.com{href_str}" if href_str.startswith('/') else href_str

                clean_title = re.sub(r'^(?:\d+\s*)?(?:\[(?:Amazon|Flipkart)\]\s*)?', '', raw_title, flags=re.IGNORECASE)
                clean_title = self.clean_text(clean_title)

                # Determine is_free correctly (though physical products should never be free)
                is_free = deal_num == 0.0 and discount_pct >= 100.0

                deal = Deal(
                    id=deal_id,
                    title=clean_title,
                    store=store,
                    url=deal_url,
                    original_price=orig_price,
                    deal_price=deal_price,
                    discount_percent=discount_pct,
                    image_url=image_url,
                    category="Tech & Electronics",
                    description=f"{discount_pct:.0f}% OFF Tech Deal on {store}.",
                    is_free=is_free
                )
                deals.append(deal)

            except Exception as item_err:
                logger.debug(f"Error parsing container: {item_err}")

        return deals

    def _extract_discount_percent(self, title: str, text: str) -> float:
        combined = f"{title} {text}"
        # Match patterns like "80% off", "85% OFF", "save 90%", "90% Discount"
        match = re.search(r'(?:(\d{1,3}(?:\.\d{1,2})?)\s*%\s*(?:off|discount)|(?:save)\s*(\d{1,3}(?:\.\d{1,2})?)\s*%)', combined, re.IGNORECASE)
        if match:
            try:
                val = match.group(1) or match.group(2)
                return float(val)
            except (ValueError, TypeError):
                pass
        return 0.0

    def _extract_prices(self, title: str, text: str) -> dict:
        combined = f"{title} {text}"
        res = {"original": "N/A", "deal": "N/A", "original_num": 0.0, "deal_num": 0.0}

        # Try explicit labeled prices first ("MRP: ₹34,990", "Price: ₹4,999")
        mrp_match = re.search(r'(?:mrp|was|original|m\.?r\.?p\.?)[:\s]*(?:₹|Rs\.?)\s*([\d,]+)', combined, re.IGNORECASE)
        deal_match = re.search(r'(?:at|for|now|price|@)[:\s]*(?:₹|Rs\.?)\s*([\d,]+)', combined, re.IGNORECASE)

        if mrp_match:
            try:
                orig_val = float(mrp_match.group(1).replace(',', ''))
                # Only accept as original price if it looks like a real product price
                if orig_val >= self.MIN_ORIGINAL_PRICE:
                    res["original_num"] = orig_val
                    res["original"] = f"₹{orig_val:,.0f}"
            except ValueError:
                pass

        if deal_match:
            try:
                deal_val = float(deal_match.group(1).replace(',', ''))
                # Only accept as deal price if it looks like a real price, not a
                # page-noise number (vote count, comment count, timestamp, etc.)
                if deal_val >= self.MIN_DEAL_PRICE:
                    res["deal_num"] = deal_val
                    res["deal"] = f"₹{deal_val:,.0f}"
            except ValueError:
                pass

        # Fallback: find all currency-prefixed amounts and pick the two most
        # plausible ones. Filter out tiny numbers that are clearly page noise.
        if res["deal_num"] == 0.0:
            raw_amounts = [float(x.replace(',', '')) for x in re.findall(r'(?:₹|Rs\.?)\s*([\d,]+)', combined, re.IGNORECASE)]
            # Filter out noise: keep only amounts that look like real product prices
            amounts = [a for a in raw_amounts if a >= self.MIN_DEAL_PRICE]
            if len(amounts) >= 2:
                sorted_amounts = sorted(set(amounts))
                # Only use if the highest price is a plausible MRP
                if sorted_amounts[-1] >= self.MIN_ORIGINAL_PRICE:
                    res["deal_num"] = sorted_amounts[0]
                    res["original_num"] = sorted_amounts[-1]
                    res["deal"] = f"₹{sorted_amounts[0]:,.0f}"
                    res["original"] = f"₹{sorted_amounts[-1]:,.0f}"
            elif len(amounts) == 1:
                res["deal_num"] = amounts[0]
                res["deal"] = f"₹{amounts[0]:,.0f}"

        return res
