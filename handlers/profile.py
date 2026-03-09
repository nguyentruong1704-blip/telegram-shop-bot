"""Handler for user profile and purchase history."""
from telegram import Update
from telegram.ext import ContextTypes, CallbackQueryHandler

from database import get_user, get_user_transactions, get_user_order_count
from keyboards.menus import back_to_menu_keyboard
from locales import get_text


async def profile_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show user profile."""
    query = update.callback_query
    await query.answer()
    user = await get_user(query.from_user.id)
    lang = user.get("language", "vi") if user else "vi"

    order_count = await get_user_order_count(user["user_id"])
    text = get_text("profile_title", lang).format(
        user_id=user["user_id"],
        name=user["full_name"] or user["username"] or "N/A",
        rank=user["rank"],
        balance=user["balance"],
        joined=str(user["joined_at"])[:10],
        orders=order_count
    )

    await query.edit_message_text(
        text=text,
        reply_markup=back_to_menu_keyboard(lang),
        parse_mode="HTML"
    )


async def history_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show purchase history."""
    query = update.callback_query
    await query.answer()
    user = await get_user(query.from_user.id)
    lang = user.get("language", "vi") if user else "vi"

    transactions = await get_user_transactions(user["user_id"])
    purchase_txns = [t for t in transactions if t["type"] == "purchase"]

    if not purchase_txns:
        await query.edit_message_text(
            text=get_text("history_empty", lang),
            reply_markup=back_to_menu_keyboard(lang),
            parse_mode="HTML"
        )
        return

    text = get_text("history_title", lang)
    for tx in purchase_txns[:15]:
        text += get_text("history_item", lang).format(
            date=str(tx["created_at"])[:16],
            product=tx.get("product_name", "N/A"),
            qty=tx["quantity"],
            total=tx["amount"]
        )

    await query.edit_message_text(
        text=text,
        reply_markup=back_to_menu_keyboard(lang),
        parse_mode="HTML"
    )


async def favorites_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Placeholder for favorites feature."""
    query = update.callback_query
    await query.answer()
    user = await get_user(query.from_user.id)
    lang = user.get("language", "vi") if user else "vi"
    await query.edit_message_text(
        text="⭐ Tính năng yêu thích sẽ được cập nhật sớm!",
        reply_markup=back_to_menu_keyboard(lang),
        parse_mode="HTML"
    )


async def get_code_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Placeholder for get code by email."""
    query = update.callback_query
    await query.answer()
    user = await get_user(query.from_user.id)
    lang = user.get("language", "vi") if user else "vi"
    await query.edit_message_text(
        text="📧 Tính năng lấy code qua email sẽ được cập nhật sớm!",
        reply_markup=back_to_menu_keyboard(lang),
        parse_mode="HTML"
    )


def get_profile_handlers():
    return [
        CallbackQueryHandler(profile_callback, pattern=r"^profile$"),
        CallbackQueryHandler(history_callback, pattern=r"^history$"),
        CallbackQueryHandler(favorites_callback, pattern=r"^favorites$"),
        CallbackQueryHandler(get_code_callback, pattern=r"^get_code$"),
    ]
