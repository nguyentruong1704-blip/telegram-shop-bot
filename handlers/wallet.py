"""Handler for wallet / top-up functions."""
from telegram import Update
from telegram.ext import ContextTypes, CallbackQueryHandler

from database import get_user, update_user_balance, add_transaction
from keyboards.menus import topup_keyboard, back_to_menu_keyboard
from locales import get_text
from config import ADMIN_IDS


async def topup_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show top-up menu."""
    query = update.callback_query
    await query.answer()
    user = await get_user(query.from_user.id)
    lang = user.get("language", "vi") if user else "vi"

    text = get_text("topup_title", lang).format(balance=user["balance"])
    await query.edit_message_text(
        text=text,
        reply_markup=topup_keyboard(lang),
        parse_mode="HTML"
    )


async def topup_amount_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle top-up request for a specific amount."""
    query = update.callback_query
    await query.answer()
    user = await get_user(query.from_user.id)
    lang = user.get("language", "vi") if user else "vi"

    amount = int(query.data.replace("topup_", ""))

    # Send request to all admins
    for admin_id in ADMIN_IDS:
        try:
            await context.bot.send_message(
                chat_id=admin_id,
                text=(
                    f"💳 <b>YÊU CẦU NẠP TIỀN</b>\n\n"
                    f"👤 User: <b>{user['full_name']}</b> (@{user['username']})\n"
                    f"🆔 ID: <code>{user['user_id']}</code>\n"
                    f"💰 Số tiền: <b>{amount:,}đ</b>\n\n"
                    f"Dùng lệnh:\n"
                    f"<code>/topup {user['user_id']} {amount}</code>"
                ),
                parse_mode="HTML"
            )
        except Exception:
            pass

    text = get_text("topup_request", lang).format(amount=amount)
    await query.edit_message_text(
        text=text,
        reply_markup=back_to_menu_keyboard(lang),
        parse_mode="HTML"
    )


def get_wallet_handlers():
    return [
        CallbackQueryHandler(topup_callback, pattern=r"^topup$"),
        CallbackQueryHandler(topup_amount_callback, pattern=r"^topup_\d+$"),
    ]
