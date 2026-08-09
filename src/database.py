import sqlite3
import os
import contextlib
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "deals.db")

DEFAULT_CHANNEL_ID = 1535767094724141086

class Database:
    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path
        self._init_db()

    @contextlib.contextmanager
    def _get_connection(self):
        conn = sqlite3.connect(self.db_path)
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def _init_db(self):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            # Guild settings table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS guild_settings (
                    guild_id INTEGER PRIMARY KEY,
                    channel_id INTEGER,
                    min_discount REAL DEFAULT 80.0,
                    tech_only INTEGER DEFAULT 1,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            # Posted deals tracking table to avoid duplicate posts
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS posted_deals (
                    deal_id TEXT PRIMARY KEY,
                    title TEXT,
                    store TEXT,
                    price TEXT,
                    discount REAL,
                    posted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

    def set_channel(self, guild_id: int, channel_id: int):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO guild_settings (guild_id, channel_id, min_discount, tech_only, updated_at)
                VALUES (?, ?, 80.0, 1, CURRENT_TIMESTAMP)
                ON CONFLICT(guild_id) DO UPDATE SET
                    channel_id = excluded.channel_id,
                    updated_at = CURRENT_TIMESTAMP
            """, (guild_id, channel_id))

    def get_channel(self, guild_id: int) -> Optional[int]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT channel_id FROM guild_settings WHERE guild_id = ?", (guild_id,))
            row = cursor.fetchone()
            return row[0] if (row and row[0]) else DEFAULT_CHANNEL_ID

    def set_min_discount(self, guild_id: int, min_discount: float):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO guild_settings (guild_id, channel_id, min_discount, updated_at)
                VALUES (?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(guild_id) DO UPDATE SET
                    min_discount = excluded.min_discount,
                    updated_at = CURRENT_TIMESTAMP
            """, (guild_id, DEFAULT_CHANNEL_ID, min_discount))

    def get_guild_settings(self, guild_id: int) -> Dict[str, Any]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT channel_id, min_discount, tech_only FROM guild_settings WHERE guild_id = ?", (guild_id,))
            row = cursor.fetchone()
            if row:
                return {
                    "channel_id": row[0] if row[0] else DEFAULT_CHANNEL_ID,
                    "min_discount": row[1] if row[1] is not None else 80.0,
                    "tech_only": bool(row[2])
                }
            return {"channel_id": DEFAULT_CHANNEL_ID, "min_discount": 80.0, "tech_only": True}

    def is_deal_posted(self, deal_id: str) -> bool:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT 1 FROM posted_deals WHERE deal_id = ?", (deal_id,))
            return cursor.fetchone() is not None

    def mark_deal_posted(self, deal_id: str, title: str, store: str, price: str, discount: float):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR IGNORE INTO posted_deals (deal_id, title, store, price, discount, posted_at)
                VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            """, (deal_id, title, store, price, discount))

    def get_all_target_channels(self) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT guild_id, channel_id, min_discount, tech_only FROM guild_settings WHERE channel_id IS NOT NULL")
            rows = cursor.fetchall()
            channels = [
                {
                    "guild_id": row[0],
                    "channel_id": row[1],
                    "min_discount": row[2] if row[2] is not None else 80.0,
                    "tech_only": bool(row[3])
                }
                for row in rows
            ]
            # Ensure DEFAULT_CHANNEL_ID is included if not already present
            existing_channel_ids = {ch["channel_id"] for ch in channels}
            if DEFAULT_CHANNEL_ID not in existing_channel_ids:
                channels.append({
                    "guild_id": 0,
                    "channel_id": DEFAULT_CHANNEL_ID,
                    "min_discount": 80.0,
                    "tech_only": True
                })
            return channels

    def get_posted_count(self) -> int:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM posted_deals")
            return cursor.fetchone()[0]

    def cleanup_old_deals(self, days: int = 14):
        cutoff = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d %H:%M:%S')
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM posted_deals WHERE posted_at < ?", (cutoff,))
