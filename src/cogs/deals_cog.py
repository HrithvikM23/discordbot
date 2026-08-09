import discord
from discord.ext import commands, tasks
from discord import app_commands
import logging
from datetime import datetime, timezone
from typing import Optional, List

from models import Deal
from database import Database
from embeds import create_deal_embed, create_deal_view
from scrapers.epic_games import EpicGamesScraper
from scrapers.steam_games import SteamScraper
from scrapers.amazon_flipkart import AmazonFlipkartScraper
from scrapers.gog_games import GogScraper
from scrapers.gaming_stores import GamingStoresScraper

logger = logging.getLogger("DealsCog")


class DealsCog(commands.Cog):
    """Cog responsible for scraping deals, background checking, and deal management commands."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.db = Database()
        self.epic_scraper = EpicGamesScraper()
        self.steam_scraper = SteamScraper()
        self.gog_scraper = GogScraper()
        self.af_scraper = AmazonFlipkartScraper()
        self.gaming_stores_scraper = GamingStoresScraper()
        self.start_time = datetime.now(timezone.utc)
        self.check_deals_task.start()

    def cog_unload(self):
        self.check_deals_task.cancel()

    @tasks.loop(minutes=5)
    async def check_deals_task(self):
        """Background loop running every 5 minutes to check and post new deals."""
        logger.info("Running scheduled 5-minute deal check loop...")
        try:
            await self._process_and_post_deals()
        except Exception as e:
            logger.error(f"Unhandled error in check_deals_task: {e}", exc_info=True)

    @check_deals_task.before_loop
    async def before_check_deals(self):
        await self.bot.wait_until_ready()

    async def _fetch_all_deals(self) -> List[Deal]:
        """Fetches deals from Epic Games, Steam, Amazon/Flipkart, GOG, and Gaming Stores scrapers safely."""
        all_deals: List[Deal] = []

        try:
            epic_deals = await self.epic_scraper.fetch_deals()
            all_deals.extend(epic_deals)
        except Exception as e:
            logger.error(f"Error fetching Epic Games deals: {e}")

        try:
            steam_deals = await self.steam_scraper.fetch_deals()
            all_deals.extend(steam_deals)
        except Exception as e:
            logger.error(f"Error fetching Steam deals: {e}")

        try:
            af_deals = await self.af_scraper.fetch_deals()
            all_deals.extend(af_deals)
        except Exception as e:
            logger.error(f"Error fetching Amazon/Flipkart deals: {e}")

        try:
            gog_deals = await self.gog_scraper.fetch_deals()
            all_deals.extend(gog_deals)
        except Exception as e:
            logger.error(f"Error fetching GOG deals: {e}")

        try:
            gs_deals = await self.gaming_stores_scraper.fetch_deals()
            all_deals.extend(gs_deals)
        except Exception as e:
            logger.error(f"Error fetching Gaming Stores deals: {e}")

        return all_deals

    async def _process_and_post_deals(self, target_channel_override: Optional[discord.TextChannel] = None) -> int:
        """
        Scrapes deals, checks against channel discount criteria and database,
        posts to configured channels, and records posted deal IDs.
        """
        all_deals = await self._fetch_all_deals()
        if not all_deals:
            logger.info("No deals were fetched.")
            return 0

        self.db.cleanup_old_deals()
        target_channels = self.db.get_all_target_channels()
        posted_count = 0

        for deal in all_deals:
            if self.db.is_deal_posted(deal.id):
                continue

            posted_to_any = False

            if target_channel_override:
                # If checking specifically for one channel
                try:
                    embed = create_deal_embed(deal)
                    view = create_deal_view(deal)
                    await target_channel_override.send(embed=embed, view=view)
                    posted_to_any = True
                except Exception as send_err:
                    logger.error(f"Failed to post deal {deal.id} to override channel {target_channel_override.id}: {send_err}")
            else:
                # Post to all active guild target channels matching min_discount
                for ch_info in target_channels:
                    channel_id = ch_info["channel_id"]
                    min_discount = ch_info.get("min_discount", 80.0)

                    if deal.discount_percent < min_discount and not deal.is_free:
                        continue

                    channel = self.bot.get_channel(channel_id)
                    if channel is None:
                        try:
                            channel = await self.bot.fetch_channel(channel_id)
                        except Exception:
                            logger.warning(f"Could not fetch channel ID {channel_id}")
                            continue

                    try:
                        embed = create_deal_embed(deal)
                        view = create_deal_view(deal)
                        await channel.send(embed=embed, view=view)
                        posted_to_any = True
                    except Exception as send_err:
                        logger.error(f"Failed to post deal {deal.id} to channel {channel_id}: {send_err}")

            if posted_to_any:
                self.db.mark_deal_posted(deal.id, deal.title, deal.store, deal.deal_price, deal.discount_percent)
                posted_count += 1

        return posted_count

    # --- Prefix Commands ---

    @commands.command(name="setchannel", help="Set target channel for automated deal alerts.")
    @commands.has_permissions(manage_channels=True)
    async def setchannel(self, ctx: commands.Context, channel: Optional[discord.TextChannel] = None):
        """Prefix command: Configure target channel for deal alerts."""
        if not ctx.guild:
            await ctx.send("This command can only be used within a server.")
            return

        target_channel = channel or ctx.channel
        if not isinstance(target_channel, discord.TextChannel):
            await ctx.send("Target channel must be a valid text channel.")
            return

        self.db.set_channel(ctx.guild.id, target_channel.id)
        settings = self.db.get_guild_settings(ctx.guild.id)
        min_disc = settings.get("min_discount", 80.0)

        embed = discord.Embed(
            title="Deal Channel Configured",
            description=f"Deal alerts will now be posted in {target_channel.mention}.",
            color=discord.Color.green()
        )
        embed.add_field(name="Current Min Discount", value=f"{min_disc:.0f}%", inline=True)
        await ctx.send(embed=embed)

    @commands.command(name="getchannel", help="View currently configured channel and minimum discount setting.")
    async def getchannel(self, ctx: commands.Context):
        """Prefix command: View server deal configuration."""
        if not ctx.guild:
            await ctx.send("❌ This command can only be used within a server.")
            return

        settings = self.db.get_guild_settings(ctx.guild.id)
        channel_id = settings.get("channel_id")
        min_discount = settings.get("min_discount", 80.0)

        embed = discord.Embed(
            title="Guild Deal Settings",
            color=discord.Color.blue()
        )
        if channel_id:
            embed.add_field(name="Target Channel", value=f"<#{channel_id}>", inline=False)
        else:
            embed.add_field(name="Target Channel", value="Not configured yet. Use `$setchannel` to set one.", inline=False)

        embed.add_field(name="Minimum Discount Threshold", value=f"{min_discount:.0f}%", inline=False)
        await ctx.send(embed=embed)

    @commands.command(name="checkdeals", help="Manually force check for deals and post them to server channel.")
    async def checkdeals(self, ctx: commands.Context):
        """Prefix command: Manually trigger deal check."""
        target_ch = None
        if ctx.guild:
            ch_id = self.db.get_channel(ctx.guild.id)
            if not ch_id:
                await ctx.send("No deal channel set for this server. Use `$setchannel` first.")
                return
            target_ch = ctx.guild.get_channel(ch_id)
            if not target_ch:
                await ctx.send("Configured channel not found. Please re-run `$setchannel`.")
                return

        processing_msg = await ctx.send("Fetching new deals... This might take a few seconds.")
        posted_count = await self._process_and_post_deals(target_channel_override=target_ch)

        embed = discord.Embed(
            title="Deal Check Complete",
            description=f"Scan completed. Posted **{posted_count}** new deal(s).",
            color=discord.Color.green()
        )
        try:
            await processing_msg.edit(content=None, embed=embed)
        except discord.NotFound:
            await ctx.send(embed=embed)

    @commands.command(name="testdeal", help="Instantly post a sample test deal embed (Amazon, Flipkart, Epic Games, Steam, GOG).")
    async def testdeal(self, ctx: commands.Context, *, store: str = "Amazon"):
        """Prefix command: Post a sample deal embed for testing."""
        store_name = store.strip()

        samples = {
            "Amazon": Deal(
                id="test_amazon_001",
                title="Sony WH-1000XM5 Wireless Noise Cancelling Headphones",
                store="Amazon",
                url="https://www.amazon.in",
                original_price="₹34,990",
                deal_price="₹4,999",
                discount_percent=85.7,
                image_url="https://m.media-amazon.com/images/I/61+btxzpfDL._SL1500_.jpg",
                category="Tech & Audio",
                description="Massive 85% OFF on flagship Sony WH-1000XM5 ANC Headphones.",
                is_free=False
            ),
            "Flipkart": Deal(
                id="test_flipkart_001",
                title="ASUS ROG Strix G16 Gaming Laptop (Core i7 / RTX 4060)",
                store="Flipkart",
                url="https://www.flipkart.com",
                original_price="₹1,54,990",
                deal_price="₹29,990",
                discount_percent=80.6,
                image_url="https://m.media-amazon.com/images/I/71z78c2eU-L._SL1500_.jpg",
                category="Tech & Laptops",
                description="Incredible 80% discount on ASUS ROG Strix Gaming Laptop.",
                is_free=False
            ),
            "Epic Games": Deal(
                id="test_epic_001",
                title="Grand Theft Auto V",
                store="Epic Games",
                url="https://store.epicgames.com",
                original_price="₹2,399",
                deal_price="FREE (100% OFF)",
                discount_percent=100.0,
                image_url="https://cdn2.unrealengine.com/Diesel%2Fproductv2%2Fgrand-theft-auto-v%2Fhome%2FGTAV_EGS_Artwork_1920x1080_Hero-Carousel_V06-1920x1080-1503e4b1320d5652dd4f57466c8bcb79424b3fc0.jpg",
                category="Gaming",
                description="Official Epic Games Free Game.",
                is_free=True
            ),
            "Steam": Deal(
                id="test_steam_001",
                title="Cyberpunk 2077",
                store="Steam",
                url="https://store.steampowered.com",
                original_price="₹3,599",
                deal_price="₹719",
                discount_percent=80.0,
                image_url="https://cdn.akamai.steamstatic.com/steam/apps/1091500/header.jpg",
                category="Gaming",
                description="Cyberpunk 2077 Special Steam Sale with 80% discount.",
                is_free=False
            ),
            "GOG": Deal(
                id="test_gog_001",
                title="The Witcher 3: Wild Hunt - Game of the Year Edition",
                store="GOG",
                url="https://www.gog.com",
                original_price="$49.99",
                deal_price="$9.99",
                discount_percent=80.0,
                image_url=None,
                category="Gaming",
                description="Huge GOG Discount.",
                is_free=False
            )
        }

        sample_deal = samples.get(store_name, samples["Amazon"])
        embed = create_deal_embed(sample_deal)
        view = create_deal_view(sample_deal)

        await ctx.send(
            content=f"**Test Deal Embed for {store_name}:**",
            embed=embed,
            view=view
        )

    @commands.command(name="setdiscount", help="Set minimum discount threshold percentage (default 80%).")
    @commands.has_permissions(manage_channels=True)
    async def setdiscount(self, ctx: commands.Context, percentage: float):
        """Prefix command: Configure minimum discount percentage."""
        if not ctx.guild:
            await ctx.send("This command can only be used within a server.")
            return

        if percentage < 0.0 or percentage > 100.0:
            await ctx.send("Discount percentage must be between 0 and 100.")
            return

        self.db.set_min_discount(ctx.guild.id, percentage)
        embed = discord.Embed(
            title="Minimum Discount Threshold Updated",
            description=f"Only deals with at least **{percentage:.1f}%** discount will be posted in this server.",
            color=discord.Color.green()
        )
        await ctx.send(embed=embed)

    @commands.command(name="stats", help="Display bot statistics (total deals posted, active channels count, uptime).")
    async def stats(self, ctx: commands.Context):
        """Prefix command: Display bot statistics."""
        total_posted = self.db.get_posted_count()
        active_channels = len(self.db.get_all_target_channels())
        uptime_delta = datetime.now(timezone.utc) - self.start_time

        days = uptime_delta.days
        hours, remainder = divmod(uptime_delta.seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        uptime_str = f"{days}d {hours}h {minutes}m {seconds}s"

        embed = discord.Embed(
            title="Deal Bot Statistics",
            color=discord.Color.purple()
        )
        embed.add_field(name="Total Deals Posted", value=f"**{total_posted}**", inline=True)
        embed.add_field(name="Active Target Channels", value=f"**{active_channels}**", inline=True)
        embed.add_field(name="Bot Uptime", value=f"**{uptime_str}**", inline=True)
        embed.set_footer(text="Deal Bot • Instant Tech & Gaming Deal Alerts")

        await ctx.send(embed=embed)

    @commands.command(name="help", help="Detailed user guide for bot commands.")
    async def help_command(self, ctx: commands.Context):
        """Prefix command: Show detailed user guide."""
        embed = discord.Embed(
            title="Deal Bot Command Guide",
            description="Welcome. Here are all available prefix commands to configure and manage deal notifications:",
            color=discord.Color.gold()
        )
        embed.add_field(
            name="Configuration Commands (Requires Manage Channels permission)",
            value=(
                "`$setchannel [channel]` - Set target channel for deals (defaults to current channel).\n"
                "`$setdiscount [percentage]` - Set minimum discount threshold (default: 80%).\n"
                "`$getchannel` - View currently configured channel and minimum discount."
            ),
            inline=False
        )
        embed.add_field(
            name="Management & Utility Commands",
            value=(
                "`$checkdeals` - Force an instant check and post new deals.\n"
                "`$testdeal [store]` - Instantly post a sample test deal embed (Amazon, Flipkart, Epic Games, Steam, GOG).\n"
                "`$stats` - Display statistics (total posted deals, active channels, uptime).\n"
                "`$help` - Open this user guide."
            ),
            inline=False
        )
        embed.add_field(
            name="Tracked Stores & Categories",
            value="• **Amazon India**: Tech, Laptops, Audio & Accessories\n• **Flipkart**: Tech & Electronics Deals\n• **Epic Games Store**: 100% OFF Free Weekly Games\n• **Steam**: PC Game Discounts\n• **GOG**: DRM-Free Game Deals",
            inline=False
        )
        embed.set_footer(text="Type $ before any command to use it!")
        await ctx.send(embed=embed)

    @commands.Cog.listener()
    async def on_command_error(self, ctx: commands.Context, error: commands.CommandError):
        """Handles permission errors and other exceptions gracefully."""
        if isinstance(error, commands.CommandNotFound):
            return
        elif isinstance(error, commands.MissingPermissions):
            await ctx.send("You need `Manage Channels` permission to run this command.")
        elif isinstance(error, commands.MissingRequiredArgument):
            await ctx.send(f"Missing argument: {error.param.name}. Check `$help` for usage.")
        elif isinstance(error, commands.BadArgument):
            await ctx.send("Invalid argument provided. Please check `$help` for valid usage.")
        else:
            logger.error(f"Command error in '{ctx.command}': {error}", exc_info=True)
            await ctx.send("An error occurred while executing this command.")


async def setup(bot: commands.Bot):
    """Entry point for loading the cog extension."""
    await bot.add_cog(DealsCog(bot))
