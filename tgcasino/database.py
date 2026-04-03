import aiosqlite
import os
from datetime import datetime

DB_PATH = os.getenv("DB_PATH", "./users.db")

CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    telegram_id INTEGER UNIQUE NOT NULL,
    username TEXT,
    first_name TEXT,
    last_name TEXT,
    language_code TEXT,
    is_premium BOOLEAN DEFAULT 0,
    stars_balance INTEGER DEFAULT 100,
    stars_spent INTEGER DEFAULT 0,
    total_messages INTEGER DEFAULT 0,
    joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_active TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(CREATE_TABLE)
        await db.commit()

async def get_user(telegram_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM users WHERE telegram_id = ?", (telegram_id,)) as cursor:
            row = await cursor.fetchone()
            return dict(row) if row else None

async def create_user(data: dict):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT INTO users (telegram_id, username, first_name, last_name, language_code, is_premium)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            data.get("telegram_id"),
            data.get("username"),
            data.get("first_name"),
            data.get("last_name"),
            data.get("language_code"),
            data.get("is_premium", False),
        ))
        await db.commit()
    return await get_user(data["telegram_id"])

async def update_user_active(telegram_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            UPDATE users SET last_active = CURRENT_TIMESTAMP, total_messages = total_messages + 1
            WHERE telegram_id = ?
        """, (telegram_id,))
        await db.commit()

async def get_leaderboard():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT telegram_id, username, first_name, stars_balance
            FROM users ORDER BY stars_balance DESC LIMIT 10
        """) as cursor:
            rows = await cursor.fetchall()
            return [dict(r) for r in rows]
