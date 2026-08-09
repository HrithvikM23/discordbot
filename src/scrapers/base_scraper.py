import re
from typing import Optional, List
from models import Deal

# Keywords that indicate a product is tech/electronics/gaming related
TECH_KEYWORDS = {
    # PC & Laptops
    "laptop", "notebook", "macbook", "desktop", "pc", "motherboard", "processor", "cpu", "gpu", "graphics card",
    "ram", "ddr4", "ddr5", "ssd", "nvme", "hdd", "hard drive", "power supply", "psu", "pc case", "pc cabinet", "cooler",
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

# Strict exclusion keywords (Groceries, Food, Clothing, Home/Kitchen non-tech, Beauty,
# Bags, Furniture, Stationery, Jewellery, Sports, etc.)
GROCERY_AND_NON_TECH_KEYWORDS = {
    # Groceries & Food
    "grocery", "groceries", "supermarket", "food", "snack", "oil", "ghee", "rice", "dal", "flour",
    "atta", "wheat", "biscuit", "cookie", "chocolate", "candy", "tea", "coffee", "beverage", "juice", "drink",
    "milk", "dairy", "cheese", "butter", "spices", "masala", "sauce", "ketchup", "pickle", "noodle", "pasta",
    # Beauty & Personal Care
    "soap", "shampoo", "conditioner", "wash", "lotion", "cream", "laundry", "detergent", "cleaner", "diaper",
    "toothpaste", "toothbrush", "perfume", "deodorant", "makeup", "lipstick", "cosmetic", "facewash",
    "moisturizer", "serum", "sunscreen", "hair dryer", "straightener", "trimmer", "grooming",
    # Clothing & Fashion
    "shirt", "t-shirt", "tshirt", "pant", "jeans", "trouser", "dress", "saree", "kurti", "shoe", "sneaker",
    "sandal", "slipper", "sock", "underwear", "bra", "brief", "jacket", "coat", "sweater", "hoodie",
    "legging", "shorts", "skirt", "garment", "apparel", "fashion", "clothing", "footwear", "boot",
    # Bags, Luggage & Wallets
    "bag", "backpack", "rucksack", "sling bag", "handbag", "purse", "wallet", "clutch", "tote",
    "luggage", "suitcase", "trolley", "duffel", "pouch", "sleeve", "fanny pack",
    # Jewellery & Accessories
    "jewellery", "jewelry", "necklace", "bracelet", "bangle", "earring", "ring", "pendant", "chain",
    "sunglasses", "spectacles", "belt", "cap", "hat", "scarf", "glove", "tie", "cufflink",
    # Furniture & Home Decor
    "furniture", "sofa", "couch", "chair", "desk", "table", "bookshelf", "shelf", "rack", "wardrobe",
    "almirah", "drawer", "bean bag", "rug", "carpet", "curtain", "bedsheet", "towel",
    "pillow", "mattress", "cushion", "blanket", "comforter", "vase", "planter", "candle", "frame",
    "painting", "wallpaper", "mirror", "clock", "lamp", "lantern", "decor", "decoration",
    # Kitchen & Household
    "cookware", "pan", "tawa", "cooker", "bottle", "flask", "mop", "broom", "dustbin",
    "utensil", "plate", "bowl", "cup", "mug", "spoon", "fork", "knife", "chopping",
    "container", "basket", "bucket", "iron box", "sewing",
    # Sports & Fitness (non-electronic)
    "cricket", "bat", "ball", "football", "basketball", "badminton", "racquet", "racket",
    "yoga", "mat", "dumbbell", "gym", "treadmill", "bicycle", "cycle", "skate",
    "swimming", "goggles", "helmet",
    # Toys & Stationery
    "toy", "doll", "puzzle", "lego", "board game", "stuffed", "plush",
    "pen", "pencil", "marker", "eraser", "stapler", "stationery", "diary",
    "ruler", "glue", "tape", "scissors", "crayon", "sketch",
    # Books & Media (non-digital)
    "book", "novel", "textbook", "magazine", "comic", "calendar",
    # Baby & Pet
    "stroller", "pram", "crib", "car seat", "pet food", "dog", "cat",
    # Umbrella & Misc
    "umbrella", "raincoat", "thermos", "lunchbox", "tiffin"
}

# Keywords and domain names of Free-to-Play games and generic developer promo sites to reject
F2P_AND_GENERIC_GAME_KEYWORDS = {
    "valorant", "genshin", "genshin impact", "league of legends", "overwatch",
    "fortnite", "apex legends", "world of tanks", "war thunder", "paladins",
    "roblox", "brawlhalla", "pubg", "rocket league", "fall guys", "counter-strike 2",
    "cs:go", "dota 2", "destiny 2", "honkai", "star rail", "wuthering waves",
    "free-to-play", "free to play", "f2p", "playtest", "beta test"
}

F2P_GENERIC_DOMAINS = {
    "valorant.com", "playvalorant.com", "hoyoverse.com", "genshin.hoyoverse.com",
    "leagueoflegends.com", "playoverwatch.com", "overwatch.blizzard.com", "fortnite.com",
    "apexlegends.com", "worldoftanks.com", "warthunder.com", "paladins.com",
    "roblox.com", "brawlhalla.com", "pubg.com", "rocketleague.com", "fallguys.com"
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

    def is_f2p_or_generic_link(self, title: str, url: str) -> bool:
        """Determines if a deal is a Free-to-Play promo or generic developer website like valorant.com."""
        text = f"{title or ''} {url or ''}".lower()
        for kw in F2P_AND_GENERIC_GAME_KEYWORDS:
            if kw in text:
                return True
        for domain in F2P_GENERIC_DOMAINS:
            if domain in text:
                return True
        return False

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

    USD_TO_INR_RATE = 85.0

    def convert_usd_to_inr(self, price_val) -> str:
        """Converts USD price (float, int, or string like '$19.99') to formatted INR string like '₹1,699'."""
        if price_val is None:
            return "N/A"
        price_str = str(price_val).strip()
        if not price_str or price_str.upper() in ("N/A", "FREE", "₹0", "0"):
            return "₹0" if price_str in ("0", "₹0") else price_str
        try:
            val = float(re.sub(r'[^\d.]', '', price_str))
            if val == 0:
                return "₹0"
            inr_val = round(val * self.USD_TO_INR_RATE)
            return f"₹{inr_val:,}"
        except (ValueError, TypeError):
            return price_str

    def clean_text(self, text: str) -> str:
        if not text:
            return ""
        return " ".join(text.split())
