# Discord Deal Bot

A lightweight, automated Discord bot designed to track and post massive discounts (**80%+ OFF**) and free games from major tech and gaming retailers directly to your Discord server.

## Features

- **Automated Scanning**: Checks for new deals every 5 minutes.
- **Tracked Retailers**:
  - **Amazon India** (Tech & Electronics)
  - **Flipkart** (Tech & Gadgets)
  - **Epic Games Store** (100% OFF Free Weekly Games)
  - **Steam** (PC Gaming Deals)
  - **GOG** (DRM-Free PC Games)
- **Minimalist & Clean**: Simple formatting without emojis or clutter.
- **Deduplication**: Remembers posted deals in SQLite to prevent spam.
- **Prefix Commands**: Uses simple `$` prefix commands for setup and management.

---

## Command Reference

| Command | Description |
| :--- | :--- |
| `$help` | Display the user guide and available commands. |
| `$setchannel [#channel]` | Set the target text channel for deal notifications. |
| `$getchannel` | View currently configured deal channel and minimum discount setting. |
| `$setdiscount [percent]` | Set custom minimum discount threshold (default: 80%). |
| `$checkdeals` | Force an immediate manual scan for new deals. |
| `$testdeal [store]` | Post a sample deal embed to verify formatting (Amazon, Flipkart, Epic Games, Steam, GOG). |
| `$stats` | View bot statistics, uptime, and active channels. |

---

## Local Setup & Installation

### Prerequisites
- Python 3.10 or higher
- A Discord Bot Token (from [Discord Developer Portal](https://discord.com/developers/applications))

### Installation Steps

1. **Clone the repository**:
   ```bash
   git clone https://github.com/HrithvikM23/discordbot.git
   cd discordbot
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure Environment Variables**:
   Create a `.env` file inside the `src/` directory:
   ```env
   DISCORD_TOKEN=your_discord_bot_token_here
   ```

4. **Run the Bot**:
   ```bash
   cd src
   python bot.py
   ```

---

## Project Structure

```text
discordbot/
├── src/
│   ├── cogs/
│   │   └── deals_cog.py      # Bot logic & prefix commands
│   ├── scrapers/             # Scrapers for Epic, Steam, GOG, Amazon/Flipkart
│   ├── bot.py                # Main bot entry point
│   ├── database.py           # SQLite database handler
│   ├── embeds.py             # Discord embed layout builder
│   └── models.py             # Data models
├── requirements.txt          # Dependencies
├── .gitignore                # Ignored secrets & database files
└── README.md                 # Project documentation
```

---

## License

Distributed under the MIT License. See `LICENSE` for more details.
