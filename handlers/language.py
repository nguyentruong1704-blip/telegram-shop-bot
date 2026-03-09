"""Handler for language switching."""
from telegram import Update
from telegram.ext import ContextTypes, CallbackQueryHandler

from database import get_user, update_user_language, get_or_create_user
from keyboards.menus import language_keyboard, main_menu_keyboard
from locales import get_text
from config import SUPPORT_USERNAME


async def language_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show language selection menu."""
    query = update.callback_query
    await query.answer()
    user = await get_user(query.from_user.id)
    lang = user.get("language", "vi") if user else "vi"

    await query.edit_message_text(
        text=get_text("lang_title", lang),
        reply_markup=language_keyboard(),
        parse_mode="HTML"
    )


async def set_language_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Set user language preference."""
    query = update.callback_query
    await query.answer()

    lang = query.data.replace("lang_", "")
    await update_user_language(query.from_user.id, lang)

    user = await get_user(query.from_user.id)

    # Show main menu in new language
    text = (
        f"{get_text('lang_changed', lang)}\n\n"
        f"{get_text('shop_title', lang)}\n\n"
        f"{get_text('user_label', lang)}: {user['full_name'] or user['username'] or 'N/A'}\n"
        f"{get_text('rank_label', lang)}: {user['rank']}\n"
        f"{get_text('balance_label', lang)}: <b>{user['balance']:,}đ</b>\n\n"
        f"{get_text('support_label', lang)}: {SUPPORT_USERNAME}"
    )
    await query.edit_message_text(
        text=text,
        reply_markup=main_menu_keyboard(lang),
        parse_mode="HTML"
    )


def get_language_handlers():
    return [
        CallbackQueryHandler(language_callback, pattern=r"^language$"),
        CallbackQueryHandler(set_language_callback, pattern=r"^lang_(vi|en)$"),
    ]
