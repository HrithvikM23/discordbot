import discord
from typing import Optional
from models import Deal

# Distinct color themes for supported stores
STORE_COLORS = {
    "Amazon": discord.Color(0xFF9900),           # Amazon Orange (#FF9900)
    "Flipkart": discord.Color(0x2874F0),         # Flipkart Blue (#2874F0)
    "Croma": discord.Color(0x00B5B5),            # Croma Teal
    "Reliance Digital": discord.Color(0xE4252A), # Reliance Red
    "Tata CLIQ": discord.Color(0xAF2B7D),        # Tata CLIQ Magenta
    "MD Computers": discord.Color(0x1A2B4C),     # MD Computers Navy
    "Vedant Computers": discord.Color(0xFF6600), # Vedant Orange
    "PrimeABGB": discord.Color(0x008080),        # PrimeABGB Dark Teal
    "Epic Games": discord.Color(0x0078F2),       # Epic Games Blue (#0078F2)
    "Steam": discord.Color(0x66C0F4),            # Steam Light Blue (#66C0F4)
    "GOG": discord.Color(0x8C33FF),              # GOG Purple
    "Ubisoft": discord.Color(0x0070FF),          # Ubisoft Blue
    "Itch.io": discord.Color(0xFA5C5C),           # Itch.io Coral
    "Humble Bundle": discord.Color(0xCB272C),    # Humble Red
}

# Custom store emojis/icons removed for minimal look
STORE_EMOJIS = {}


class DealView(discord.ui.View):
    """ActionRow View with a 'Get Deal' link button directing to the deal URL."""
    def __init__(self, deal_url: str):
        super().__init__(timeout=None)
        self.add_item(discord.ui.Button(
            label="Get Deal",
            url=deal_url,
            style=discord.ButtonStyle.link
        ))


def create_deal_embed(deal: Deal) -> discord.Embed:
    """
    Creates a rich discord.Embed for a Deal object.
    
    Includes:
    - Store-specific color theme
    - Title with store emoji
    - Strikethrough original price & bold deal price
    - Discount badge (e.g. '🔥 85% OFF' or '🎁 100% OFF FREE')
    - Thumbnail image
    - Expiration timestamp if available
    - Category & Store metadata
    """
    color = STORE_COLORS.get(deal.store, discord.Color.blurple())
    emoji = STORE_EMOJIS.get(deal.store, "🏷️")

    # Format discount badge
    if deal.is_free or deal.discount_percent >= 100.0:
        badge = "100% OFF (FREE)"
    else:
        disc_val = f"{float(deal.discount_percent):.0f}"
        badge = f"{disc_val}% OFF"

    title_text = f"{deal.store}: {deal.title}" if not emoji else f"{deal.title}"

    embed = discord.Embed(
        title=title_text,
        url=deal.url,
        color=color,
        description=deal.description if deal.description else None
    )

    # Format price field
    prices_text = []
    if deal.original_price and deal.original_price != "N/A" and deal.original_price != deal.deal_price:
        prices_text.append(f"~~{deal.original_price}~~")
    
    prices_text.append(f"**{deal.deal_price}**")
    price_display = " ".join(prices_text)

    embed.add_field(name="Price", value=price_display, inline=True)
    embed.add_field(name="Discount", value=f"`{badge}`", inline=True)
    embed.add_field(name="Store", value=f"**{deal.store}**", inline=True)

    if deal.category:
        embed.add_field(name="Category", value=deal.category, inline=True)

    if deal.expires_at:
        embed.add_field(name="Expires", value=deal.expires_at, inline=True)

    if deal.image_url:
        img_url = deal.image_url
        if img_url.startswith("//"):
            img_url = "https:" + img_url
        if img_url.startswith("http://") or img_url.startswith("https://"):
            embed.set_thumbnail(url=img_url)

    embed.set_footer(text=f"Deal Bot • ID: {deal.id}")
    return embed


def create_deal_view(deal: Deal) -> discord.ui.View:
    """Helper to return an ActionRow View containing the 'Get Deal' button."""
    return DealView(deal.url)
