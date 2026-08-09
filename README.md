# 🏷️ Discord Deal Bot

A powerful, automated Discord bot that tracks, formats, and posts massive discounts and free games from major Indian tech retailers and top PC gaming platforms directly to your Discord server in Indian Rupees (`₹`).

---

## 🔥 Features

- ⚡ **Automated Scanning**: Scans all supported stores every 5 minutes for new deal drops.
- 🛍️ **Supported Indian Tech & Electronics Retailers**:
  - **Amazon India** & **Flipkart**
  - **Croma** & **Reliance Digital**
  - **Tata CLIQ Electronics**
  - **MDComputers**, **Vedant Computers**, & **PrimeABGB** (Custom PC parts, GPUs & CPUs)
- 🎮 **Supported PC Gaming Platforms**:
  - **Steam**: Official Steam India regional pricing (`cc=in`)
  - **Epic Games Store**: Official 100% OFF weekly free game giveaways
  - **GOG**: DRM-Free PC game deals & specials
- 🎯 **Direct Product Links**: "Get Deal" buttons redirect users straight to the retailer's product page.
- 🎯 **Tech & Electronics Filtering**: 100+ keyword exclusion filters eliminate groceries, apparel, bags, and non-tech clutter.
- 🎯 **DOM-Based Price Accuracy**: Extracts prices directly from DOM elements to prevent coupon description text from breaking discount calculations.
- 💰 **Native INR Pricing**: All prices are formatted in Indian Rupees (`₹`).
- 📌 **Default Channel Fallback**: Automatically targets channel `1535767094724141086` out-of-the-box.
- 🔄 **Deduplication**: Remembers posted deal IDs in an SQLite database to avoid duplicate notifications.

---

## 📜 Command Reference

All commands use the `$` prefix:

| Command | Description |
| :--- | :--- |
| `$help` | Displays the interactive user guide and command list. |
| `$setchannel [#channel]` | Sets the target text channel for deal notifications in the server. |
| `$getchannel` | Views currently configured deal channel and minimum discount threshold. |
| `$setdiscount [percent]` | Sets custom minimum discount threshold (e.g. `$setdiscount 50` or `$setdiscount 80`). |
| `$checkdeals` | Triggers an immediate manual scan for new deals. |
| `$testdeal [store]` | Posts a sample deal embed to test channel permissions and formatting. |
| `$stats` | Displays bot system stats, uptime, database record counts, and active channels. |

---

## 💻 Local Setup & Installation

### Prerequisites
- **Python 3.10** or higher
- A Discord Bot Token (from the [Discord Developer Portal](https://discord.com/developers/applications))

### Setup Instructions

1. **Clone the repository**:
   ```bash
   git clone https://github.com/HrithvikM23/discordbot.git
   cd discordbot
   ```

2. **Install required packages**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure Environment Variables**:
   Create a `.env` file in the `src/` directory (or set system environment variables):
   ```env
   DISCORD_TOKEN=your_discord_bot_token_here
   ```

4. **Launch the Bot**:
   ```bash
   python src/bot.py
   ```

---

## ☁️ Deployment (Orihost / Pterodactyl)

When deploying on **Orihost** or Pterodactyl-based panels:
1. Set `PY_FILE` to `src/bot.py` or set start command to `python src/bot.py`.
2. Add `DISCORD_TOKEN` in the server **Environment Variables** tab.
3. `REQUIREMENTS_FILE` should point to `requirements.txt`.

---

## 📁 Repository Structure

```text
discordbot/
├── src/
│   ├── cogs/
│   │   └── deals_cog.py        # Bot logic, background scanner loop & commands
│   ├── scrapers/               # Scraper implementations
│   │   ├── base_scraper.py     # Base class, INR conversion & non-tech filters
│   │   ├── amazon_flipkart.py  # Indian tech retailers scraper
│   │   ├── steam_games.py      # Steam scraper (cc=in regional pricing)
│   │   ├── epic_games.py       # Epic Games Store freebies scraper
│   │   └── gog_games.py        # GOG scraper
│   ├── bot.py                  # Main launcher & client initialization
│   ├── database.py             # SQLite database handler & settings storage
│   ├── embeds.py               # Discord embed builder with store color themes
│   └── models.py               # Data models for deals
├── tests/
│   └── test_scrapers.py        # End-to-end scraper test suite
├── requirements.txt            # Python dependencies
├── .gitignore                  # Git ignore rules
└── README.md                   # Project documentation
```

---

## 📄 License

Distributed under the MIT License.
