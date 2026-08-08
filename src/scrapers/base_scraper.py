import re
from typing import Optional, List
from models import Deal

# Keywords that indicate a product is tech/electronics/gaming related
TECH_KEYWORDS = {
    # PC & Laptops
    "laptop", "notebook", "macbook", "desktop", "pc", "motherboard", "processor", "cpu", "gpu", "graphics card",
    "ram", "ddr4", "ddr5", "ssd", "nvme", "hdd", "hard drive", "power supply", "psu", "cabinet", "cooler",
    # Peripherals & Accessories
    "keyboard", "mouse", "headset", "headphones", "earphones", "earbuds", "airpods", "monitor", "display",
    "webcam", "microphone", "speaker", "soundbar", "docking station", "usb hub", "pendrive", "sd card",
    "memory card", "flash drive", "type-c", "hdmi", "cable", "charger", "power bank", "adapter",
    # Audio & Smart Devices
    "bluetooth", "wireless", "smartwatch", "fitness band", "smart band", "tablet", "ipad", "kindle",
    "router", "wifi", "modem", "mesh", "smart tv", "television", "projector", "home theater",
    # Gaming & Consoles
    "gaming", "game", "steam", "epic games", "ps5", "ps4", "playstation", "xbox", "nintendo", "switch",
    "controller", "gamepad", "joystick", "vr", "oculus", "quest", "steam deck",
    # Cameras & Gadgets
    "camera", "dslr", "action cam", "gopro", "drone", "gimbal", "tripod", "lens"
}

# Strict exclusion keywords (Groceries, Food, Clothing, Home/Kitchen non-tech, Beauty, etc.)
GROCERY_AND_NON_TECH_KEYWORDS = {
    "grocery", "groceries", "supermarket", "food", "snack", "snack", "oil", "ghee", "rice", "dal", "flour",
    "atta", "wheat", "biscuit", "cookie", "chocolate", "candy", "tea", "coffee", "beverage", "juice", "drink",
    "milk", "dairy", "cheese", "butter", "spices", "masala", "sauce", "ketchup", "pickle", "noodle", "pasta",
    "soap", "shampoo", "conditioner", "wash", "lotion", "cream", "laundry", "detergent", "cleaner", "diaper",
    "toothpaste", "toothbrush", "perfume", "deodorant", "makeup", "lipstick", "towel", "bedsheet", "curtain",
    "shirt", "t-shirt", "tshirt", "pant", "jeans", "trouser", "dress", "saree", "kurti", "shoe", "sneaker",
    "sandal", "slipper", "sock", "underwear", "bra", "brief", "jacket", "coat", "sweater", "hoodie",
    "cookware", "pan", "tawa", "cooker", "bottle", "flask", "mop", "broom", "dustbin", "pillow", "mattress"
}

class BaseScraper:
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "en-US,en;q=0.9",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8"
    }

    def is_tech_related(self, title: str, category: Optional[str] = None) -> bool:
        """Determines if the product is tech/electronics/gaming related based on keywords."""
        text = f"{title} {category or ''}".lower()

        # Check if any grocery or non-tech keyword is present
        for word in GROCERY_AND_NON_TECH_KEYWORDS:
            # Word boundary check for accurate matching
            if re.search(r'\b' + re.escape(word) + r'\b', text):
                return False

        # Check if any tech keyword is present
        for word in TECH_KEYWORDS:
            if re.search(r'\b' + re.escape(word) + r'\b', text):
                return True

        return False

    def calculate_discount(self, original_price_str: str, deal_price_str: str) -> float:
        """Parses price strings and calculates discount percentage."""
        try:
            orig = float(re.sub(r'[^\d.]', '', original_price_str))
            deal = float(re.sub(r'[^\d.]', '', deal_price_str))
            if orig <= 0 or deal < 0 or orig <= deal:
                return 0.0
            discount = ((orig - deal) / orig) * 100.0
            return round(discount, 1)
        except Exception:
            return 0.0

    def clean_text(self, text: str) -> str:
        if not text:
            return ""
        return " ".join(text.split())
