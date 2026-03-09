"""
Telegram Shop Bot - Entry Point
================================
Chạy: python bot.py
- Bot Telegram + Webhook server tự động xác nhận thanh toán
"""
import asyncio
import os
import logging
import traceback
import html

from aiohttp import web
from telegram import Update
from telegram.ext import ApplicationBuilder, CallbackQueryHandler, ContextTypes

from config import BOT_TOKEN, ADMIN_IDS, WEBHOOK_PORT
from database import init_db
from handlers.start import get_start_handlers
from handlers.products import get_product_handlers
from handlers.wallet import get_wallet_handlers
from handlers.profile import get_profile_handlers
from handlers.admin import get_admin_handlers
from handlers.language import get_language_handlers
from webhook_server import create_webhook_app

# Setup logging - Chỉ hiện WARNING trở lên cho httpx/aiohttp
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.WARNING
)
# Giữ INFO cho modules quan trọng
logging.getLogger("webhook_server").setLevel(logging.INFO)
logging.getLogger(__name__).setLevel(logging.INFO)
logger = logging.getLogger(__name__)


async def post_init(application):
    """Initialize database on startup."""
    await init_db()
    print("✅ Database initialized!")


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    """Log errors and notify user."""
    tb_string = traceback.format_exception(None, context.error, context.error.__traceback__)
    tb_text = "".join(tb_string)
    print(f"\n❌ ERROR:\n{tb_text}")

    if isinstance(update, Update):
        try:
            if update.callback_query:
                await update.callback_query.answer("❌ Có lỗi xảy ra!", show_alert=True)
            if update.effective_chat:
                await context.bot.send_message(
                    chat_id=update.effective_chat.id,
                    text="❌ Có lỗi xảy ra. Vui lòng thử /start lại.",
                )
        except Exception:
            pass

    for admin_id in ADMIN_IDS:
        try:
            error_msg = f"⚠️ <b>Bot Error</b>\n\n<pre>{html.escape(tb_text[-1000:])}</pre>"
            await context.bot.send_message(
                chat_id=admin_id, text=error_msg, parse_mode="HTML"
            )
        except Exception:
            pass


async def unknown_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle any unmatched callback queries."""
    query = update.callback_query
    if query:
        await query.answer()
        print(f"⚠️ Unhandled callback: {query.data}")


def main():
    """Start bot + webhook server."""
    if not BOT_TOKEN or BOT_TOKEN == "your_bot_token_here":
        print("=" * 50)
        print("❌ LỖI: Chưa cấu hình BOT_TOKEN!")
        print("=" * 50)
        return

    # Build Telegram bot application
    app = ApplicationBuilder().token(BOT_TOKEN).post_init(post_init).build()

    # Register handlers
    for handler in get_admin_handlers():
        app.add_handler(handler)
    for handler in get_start_handlers():
        app.add_handler(handler)
    for handler in get_product_handlers():
        app.add_handler(handler)
    for handler in get_wallet_handlers():
        app.add_handler(handler)
    for handler in get_profile_handlers():
        app.add_handler(handler)
    for handler in get_language_handlers():
        app.add_handler(handler)

    app.add_handler(CallbackQueryHandler(unknown_callback))
    app.add_error_handler(error_handler)

    # Run with webhook server
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    async def run_all():
        # Initialize bot
        await app.initialize()
        await app.start()
        await app.updater.start_polling(drop_pending_updates=True)

        # Webhook port: Railway dùng biến PORT, local dùng WEBHOOK_PORT
        port = int(os.environ.get("PORT", WEBHOOK_PORT))

        # Start webhook server
        webhook_app = create_webhook_app(app.bot)
        runner = web.AppRunner(webhook_app)
        await runner.setup()
        site = web.TCPSite(runner, "0.0.0.0", port)
        await site.start()

        # Ngrok chỉ dùng khi chạy local
        public_url = None
        if not os.environ.get("RAILWAY_ENVIRONMENT"):
            try:
                from pyngrok import ngrok
                tunnel = ngrok.connect(port, "http")
                public_url = tunnel.public_url
            except Exception:
                pass

        print("=" * 55)
        print("🚀 Bot Telegram đang chạy!")
        print(f"🌐 Webhook server: port {port}")
        if public_url:
            print(f"🔗 Ngrok URL: {public_url}/webhook")
        elif os.environ.get("RAILWAY_PUBLIC_DOMAIN"):
            domain = os.environ["RAILWAY_PUBLIC_DOMAIN"]
            print(f"🔗 Railway URL: https://{domain}/webhook")
        print("=" * 55)

        # Keep running
        try:
            await asyncio.Event().wait()
        except (KeyboardInterrupt, SystemExit):
            pass
        finally:
            await app.updater.stop()
            await app.stop()
            await app.shutdown()
            await runner.cleanup()

    try:
        loop.run_until_complete(run_all())
    except KeyboardInterrupt:
        print("\n🛑 Bot đã dừng.")


if __name__ == "__main__":
    main()
