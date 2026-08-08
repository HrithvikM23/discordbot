import os
import sys
import logging
import asyncio
from typing import Optional, List
import discord
from discord.ext import commands, tasks
from discord import app_commands
from dotenv import load_dotenv

from database import Database
from models import Deal
from scrapers.amazon_flipkart import AmazonFlipkartScraper
from scrapers.epic_games import EpicGamesScraper
from scrapers.steam_games import SteamScraper

# Fix UTF-8 encoding for Windows console standard output
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

# Setup Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("DiscordDealBot")

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")

intents = discord.Intents.default()
intents.message_content = True

class DealBot(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix="$", intents=intents, help_command=None)

    async def setup_hook(self):
        logger.info("Loading extensions...")
        await self.load_extension("cogs.deals_cog")

    async def on_ready(self):
        logger.info(f"Bot logged in as {self.user} (ID: {self.user.id})")
        await self.change_presence(
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name="TGSMP"
            )
        )

bot = DealBot()

if __name__ == "__main__":
    if not TOKEN:
        logger.error("DISCORD_TOKEN environment variable is not set. Please configure .env file.")
        print("\n[ERROR] DISCORD_TOKEN is missing!")
        print("Please create a .env file containing: DISCORD_TOKEN=your_bot_token_here\n")
        sys.exit(1)

    bot.run(TOKEN)
