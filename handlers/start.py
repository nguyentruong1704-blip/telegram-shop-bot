"""Handler for /start command and main menu."""
from telegram import Update
from telegram.ext import ContextTypes, CommandHandler, CallbackQueryHandler

from database import get_or_create_user, get_user
from keyboards.menus import main_menu_keyboard
from locales import get_text
from config import SUPPORT_USERNAME


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command - register user and show main menu."""
    tg_user = update.effective_user
    user = await get_or_create_user(
        user_id=tg_user.id,
        username=tg_user.username or "",
        full_name=tg_user.full_name or ""
    )
    await _send_main_menu(update, context, user)


async def main_menu_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle callback to return to main menu."""
    query = update.callback_query
    await query.answer()
    user = await get_user(query.from_user.id)
    if not user:
        user = await get_or_create_user(query.from_user.id)
    await _send_main_menu(update, context, user, edit=True)


async def _send_main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE,
                          user: dict, edit: bool = False):
    """Build and send the main menu message."""
    lang = user.get("language", "vi")
    text = (
        f"{get_text('shop_title', lang)}\n\n"
        f"{get_text('user_label', lang)}: {user['full_name'] or user['username'] or 'N/A'}\n"
        f"{get_text('rank_label', lang)}: {user['rank']}\n"
        f"{get_text('balance_label', lang)}: <b>{user['balance']:,}đ</b>\n\n"
        f"{get_text('support_label', lang)}: {SUPPORT_USERNAME}"
    )
    keyboard = main_menu_keyboard(lang)

    if edit and update.callback_query:
        await update.callback_query.edit_message_text(
            text=text, reply_markup=keyboard, parse_mode="HTML"
        )
    else:
        await update.effective_chat.send_message(
            text=text, reply_markup=keyboard, parse_mode="HTML"
        )


async def clear_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle 'clear' button - delete bot messages."""
    query = update.callback_query
    await query.answer()
    user = await get_user(query.from_user.id)
    lang = user.get("language", "vi") if user else "vi"
    await query.edit_message_text(text=get_text("cleared", lang), parse_mode="HTML")


def get_start_handlers():
    return [
        CommandHandler("start", start_command),
        CallbackQueryHandler(main_menu_callback, pattern=r"^main_menu$"),
        CallbackQueryHandler(clear_callback, pattern=r"^clear$"),
    ]
