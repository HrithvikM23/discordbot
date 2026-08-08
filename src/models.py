from dataclasses import dataclass
from typing import Optional

@dataclass
class Deal:
    id: str
    title: str
    store: str  # "Amazon", "Flipkart", "Epic Games", "Steam"
    url: str
    original_price: str
    deal_price: str
    discount_percent: float
    image_url: Optional[str] = None
    category: Optional[str] = "Tech"
    description: Optional[str] = None
    is_free: bool = False
    expires_at: Optional[str] = None

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "store": self.store,
            "url": self.url,
            "original_price": self.original_price,
            "deal_price": self.deal_price,
            "discount_percent": self.discount_percent,
            "image_url": self.image_url,
            "category": self.category,
            "description": self.description,
            "is_free": self.is_free,
            "expires_at": self.expires_at,
        }
