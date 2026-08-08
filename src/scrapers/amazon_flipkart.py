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
        ("All Deals", "https://www.desidime.com/deals")
    ]

    async def fetch_deals(self, min_discount: float = 80.0) -> List[Deal]:
        deals = []
        seen_ids = set()

        async with aiohttp.ClientSession(headers=self.headers) as session:
            for page_name, url in self.PAGES_TO_SCRAPE:
                try:
                    async with session.get(url, timeout=aiohttp.ClientTimeout(total=12)) as response:
                        if response.status != 200:
                            continue
                        html = await response.text()
                        page_deals = self._parse_deals_html(html, min_discount, seen_ids)
                        deals.extend(page_deals)
                except Exception as e:
                    logger.error(f"Error scraping {page_name} from {url}: {e}")

        return deals

    def _parse_deals_html(self, html_content: str, min_discount: float, seen_ids: set) -> List[Deal]:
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

                href = a_tag.get("href")
                if not href or href in seen_ids:
                    continue

                raw_title = a_tag.get_text(strip=True) or container.get_text(" ", strip=True)
                if len(raw_title) < 10:
                    continue

                container_text = container.get_text(" ", strip=True)
                text_lower = f"{raw_title} {container_text}".lower()

                # Store determination (Amazon or Flipkart)
                store = None
                if "amazon" in text_lower:
                    store = "Amazon"
                elif "flipkart" in text_lower:
                    store = "Flipkart"
                else:
                    continue

                # Category Filtering: Tech/Electronics ONLY, No Groceries/Clothing
                if not self.is_tech_related(raw_title, container_text):
                    continue

                # Extract Discount Percentage
                discount_pct = self._extract_discount_percent(raw_title, container_text)

                # Extract Prices
                prices = self._extract_prices(raw_title, container_text)
                orig_price = prices.get("original", "N/A")
                deal_price = prices.get("deal", "N/A")

                # If discount percentage wasn't explicitly stated in text but we have prices
                if discount_pct == 0.0 and prices["original_num"] > 0 and prices["deal_num"] > 0:
                    discount_pct = round(((prices["original_num"] - prices["deal_num"]) / prices["original_num"]) * 100.0, 1)

                # Filter by min_discount requirement
                if discount_pct < min_discount:
                    continue

                # Extract Image
                image_url = None
                img_tag = container.find("img")
                if img_tag:
                    image_url = img_tag.get("src") or img_tag.get("data-src") or img_tag.get("data-original")

                # Unique Deal ID
                deal_id_match = re.search(r'-(\d+)$', href)
                deal_id_str = deal_id_match.group(1) if deal_id_match else hashlib.md5(href.encode()).hexdigest()[:12]
                deal_id = f"{store.lower()}_{deal_id_str}"

                if deal_id in seen_ids:
                    continue
                seen_ids.add(href)
                seen_ids.add(deal_id)

                deal_url = f"https://www.desidime.com{href}" if href.startswith('/') else href
                clean_title = re.sub(r'^(?:\d+\s*)?(?:\[(?:Amazon|Flipkart)\]\s*)?', '', raw_title, flags=re.IGNORECASE)
                clean_title = self.clean_text(clean_title)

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
                    description=f"🔥 {discount_pct}% OFF Tech Deal on {store}!",
                    is_free=False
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

        mrp_match = re.search(r'(?:mrp|was|original)[:\s]*(?:₹|Rs\.?)?\s*([\d,]+)', combined, re.IGNORECASE)
        deal_match = re.search(r'(?:at|for|now|price)[:\s]*(?:₹|Rs\.?)?\s*([\d,]+)', combined, re.IGNORECASE)

        if mrp_match:
            try:
                orig_val = float(mrp_match.group(1).replace(',', ''))
                res["original_num"] = orig_val
                res["original"] = f"₹{orig_val:,.0f}"
            except ValueError:
                pass

        if deal_match:
            try:
                deal_val = float(deal_match.group(1).replace(',', ''))
                res["deal_num"] = deal_val
                res["deal"] = f"₹{deal_val:,.0f}"
            except ValueError:
                pass

        if res["deal_num"] == 0.0:
            amounts = [float(x.replace(',', '')) for x in re.findall(r'(?:₹|Rs\.?)\s*([\d,]+)', combined, re.IGNORECASE)]
            if len(amounts) >= 2:
                sorted_amounts = sorted(amounts)
                res["deal_num"] = sorted_amounts[0]
                res["original_num"] = sorted_amounts[-1]
                res["deal"] = f"₹{sorted_amounts[0]:,.0f}"
                res["original"] = f"₹{sorted_amounts[-1]:,.0f}"
            elif len(amounts) == 1:
                res["deal_num"] = amounts[0]
                res["deal"] = f"₹{amounts[0]:,.0f}"

        return res
