import asyncio
import logging
import os
import time
from logging.handlers import RotatingFileHandler
from dotenv import load_dotenv

load_dotenv()

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
import database

BOT_TOKEN = os.getenv("BOT_TOKEN", "")

# Logging setup
logger = logging.getLogger("bot")
logger.setLevel(logging.INFO)
formatter = logging.Formatter("[%(asctime)s] %(message)s", datefmt="%Y-%m-%d %H:%M:%S")

console_handler = logging.StreamHandler()
console_handler.setFormatter(formatter)

file_handler = RotatingFileHandler("bot.log", maxBytes=5*1024*1024, backupCount=3, encoding="utf-8")
file_handler.setFormatter(formatter)

logger.addHandler(console_handler)
logger.addHandler(file_handler)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if not user:
        return

    existing = await database.get_user(user.id)

    if not existing:
        await database.create_user({
            "telegram_id": user.id,
            "username": user.username,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "language_code": user.language_code,
            "is_premium": getattr(user, "is_premium", False) or False,
        })
        logger.info(f"🟢 NEW    | @{user.username} (ID: {user.id}) | {user.first_name} {user.last_name or ''} | +100⭐ welcome bonus")
        msg = (
            f"👋 Добро пожаловать, {user.first_name}!\n\n"
            f"🎰 Ты попал в Telegram Casino!\n"
            f"⭐ Твой стартовый баланс: 100 звёзд\n\n"
            f"Открывай мини-приложение и играй!"
        )
    else:
        await database.update_user_active(user.id)
        balance = existing.get("stars_balance", 0)
        logger.info(f"👤 RETURN | @{user.username} (ID: {user.id}) | balance: {balance}⭐")
        msg = (
            f"👋 С возвращением, {user.first_name}!\n\n"
            f"⭐ Твой баланс: {balance} звёзд\n\n"
            f"Открывай мини-приложение и играй!"
        )

    await update.message.reply_text(msg)


async def main():
    await database.init_db()
    logger.info("✅ Database initialized")

    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))

    logger.info("🤖 Bot started")
    await app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    import sys

    async def run():
        await database.init_db()
        logger.info("✅ Database initialized")
        app = Application.builder().token(BOT_TOKEN).build()
        app.add_handler(CommandHandler("start", start))
        logger.info("🤖 Bot started")
        async with app:
            await app.initialize()
            await app.start()
            await app.updater.start_polling(drop_pending_updates=True)
            try:
                await asyncio.Event().wait()
            finally:
                await app.updater.stop()
                await app.stop()

    try:
        asyncio.run(run())
    except KeyboardInterrupt:
        logger.info("👋 Bot stopped")
    except Exception as e:
        logger.error(f"❌ {e}")
        sys.exit(1)