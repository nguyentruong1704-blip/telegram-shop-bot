"""Handler for browsing and purchasing products - with QR payment."""
from urllib.parse import quote
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, CallbackQueryHandler, MessageHandler, filters

from database import (
    get_user, get_categories, get_products_by_category,
    get_product, add_transaction, create_pending_order
)
from stock_manager import get_stock_count
from keyboards.menus import (
    categories_keyboard, products_keyboard,
    product_detail_keyboard, back_to_menu_keyboard
)
from locales import get_text
from config import BANK_ID, BANK_ACCOUNT, BANK_NAME, ADMIN_IDS


def generate_vietqr_url(amount: int, description: str) -> str:
    """Tạo URL ảnh QR thanh toán VietQR."""
    desc_encoded = quote(description)
    return (
        f"https://img.vietqr.io/image/{BANK_ID}-{BANK_ACCOUNT}-compact2.png"
        f"?amount={amount}&addInfo={desc_encoded}&accountName={quote(BANK_NAME)}"
    )


async def buy_fast_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show product categories."""
    query = update.callback_query
    await query.answer()
    user = await get_user(query.from_user.id)
    lang = user.get("language", "vi") if user else "vi"

    categories = await get_categories()
    if not categories:
        await query.edit_message_text(
            text=get_text("no_categories", lang),
            reply_markup=back_to_menu_keyboard(lang),
            parse_mode="HTML"
        )
        return

    await query.edit_message_text(
        text=get_text("categories_title", lang),
        reply_markup=categories_keyboard(categories, lang),
        parse_mode="HTML"
    )


async def category_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show products in a category."""
    query = update.callback_query
    await query.answer()
    user = await get_user(query.from_user.id)
    lang = user.get("language", "vi") if user else "vi"

    category_id = int(query.data.replace("cat_", ""))
    products = await get_products_by_category(category_id)

    if not products:
        await query.edit_message_text(
            text=get_text("no_products", lang),
            reply_markup=back_to_menu_keyboard(lang),
            parse_mode="HTML"
        )
        return

    for prod in products:
        prod["stock"] = get_stock_count(prod["id"])

    await query.edit_message_text(
        text=get_text("categories_title", lang),
        reply_markup=products_keyboard(products, category_id, lang),
        parse_mode="HTML"
    )


async def product_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show product detail and quantity selection."""
    query = update.callback_query
    await query.answer()
    user = await get_user(query.from_user.id)
    lang = user.get("language", "vi") if user else "vi"

    product_id = int(query.data.replace("prod_", ""))
    product = await get_product(product_id)

    if not product:
        await query.edit_message_text(
            text=get_text("error", lang),
            reply_markup=back_to_menu_keyboard(lang),
            parse_mode="HTML"
        )
        return

    stock = get_stock_count(product_id)
    text = get_text("product_detail", lang).format(
        name=product["name"],
        description=product["description"] or "",
        price=int(product["price"]),
        stock=stock
    )
    text += f"\n\n{get_text('select_quantity', lang)}"

    await query.edit_message_text(
        text=text,
        reply_markup=product_detail_keyboard(product_id, lang),
        parse_mode="HTML"
    )


# ─── Nhập số lượng tùy chỉnh ─────────────────────────────

async def input_qty_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Nhấn nút 'Nhập số lượng' -> yêu cầu user gõ số."""
    query = update.callback_query
    await query.answer()

    product_id = int(query.data.replace("input_qty_", ""))
    context.user_data["custom_qty_product_id"] = product_id

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("❌ Hủy", callback_data=f"prod_{product_id}")]
    ])

    await query.edit_message_text(
        text="✏️ <b>Nhập số lượng muốn mua:</b>\n\nGõ một con số rồi gửi (ví dụ: 5)",
        reply_markup=keyboard,
        parse_mode="HTML"
    )


async def custom_quantity_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Xử lý khi user gõ số lượng tùy chỉnh."""
    product_id = context.user_data.get("custom_qty_product_id")
    if not product_id:
        return  # Không đang chờ nhập số lượng

    user = await get_user(update.effective_user.id)
    lang = user.get("language", "vi") if user else "vi"

    try:
        quantity = int(update.message.text.strip())
        if quantity <= 0:
            raise ValueError
    except ValueError:
        await update.message.reply_text(
            "❌ Vui lòng nhập một số hợp lệ (ví dụ: 5)",
            parse_mode="HTML"
        )
        return

    # Xóa trạng thái chờ
    context.user_data.pop("custom_qty_product_id", None)

    product = await get_product(product_id)
    if not product:
        await update.message.reply_text(text=get_text("error", lang), parse_mode="HTML")
        return

    # Check stock
    stock = get_stock_count(product_id)
    if stock < quantity:
        await update.message.reply_text(
            text=get_text("out_of_stock", lang),
            reply_markup=back_to_menu_keyboard(lang),
            parse_mode="HTML"
        )
        return

    total = int(product["price"]) * quantity

    # Tạo đơn hàng pending
    order = await create_pending_order(
        user_id=user["user_id"],
        product_id=product_id,
        quantity=quantity,
        total_amount=total
    )

    order_code = order["order_code"]
    qr_url = generate_vietqr_url(total, order_code)

    text = (
        f"🛒 <b>ĐƠN HÀNG #{order_code}</b>\n\n"
        f"📦 Sản phẩm: <b>{product['name']}</b>\n"
        f"🔢 Số lượng: <b>{quantity}</b>\n"
        f"💰 Tổng tiền: <b>{total:,}đ</b>\n\n"
        f"🏦 Ngân hàng: <b>{BANK_ID}</b>\n"
        f"💳 STK: <code>{BANK_ACCOUNT}</code>\n"
        f"👤 Chủ TK: <b>{BANK_NAME}</b>\n"
        f"📝 Nội dung CK: <code>{order_code}</code>\n\n"
        f"⚠️ <b>Quét QR bên dưới để thanh toán</b>\n"
        f"⏳ Sau khi chuyển khoản, hệ thống sẽ tự động giao hàng."
    )

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("❌ Hủy đơn", callback_data=f"cancel_order_{order['id']}")],
        [InlineKeyboardButton(get_text("btn_back_menu", lang), callback_data="main_menu_fresh")],
    ])

    await update.message.reply_photo(
        photo=qr_url,
        caption=text,
        reply_markup=keyboard,
        parse_mode="HTML"
    )

    # Thông báo admin
    for admin_id in ADMIN_IDS:
        try:
            admin_text = (
                f"🔔 <b>ĐƠN HÀNG MỚI</b>\n\n"
                f"📋 Mã đơn: <b>{order_code}</b>\n"
                f"👤 Khách: <b>{user['full_name']}</b> (@{user['username']})\n"
                f"🆔 ID: <code>{user['user_id']}</code>\n"
                f"📦 SP: <b>{product['name']}</b> x{quantity}\n"
                f"💰 Số tiền: <b>{total:,}đ</b>\n\n"
                f"✅ Xác nhận khi đã nhận tiền:\n"
                f"<code>/confirm {order['id']}</code>"
            )
            admin_kb = InlineKeyboardMarkup([
                [
                    InlineKeyboardButton("✅ Xác nhận", callback_data=f"adm_confirm_{order['id']}"),
                    InlineKeyboardButton("❌ Hủy", callback_data=f"adm_cancel_order_{order['id']}"),
                ]
            ])
            await context.bot.send_message(
                chat_id=admin_id, text=admin_text,
                reply_markup=admin_kb, parse_mode="HTML"
            )
        except Exception:
            pass


# ─── Chọn số lượng nhanh (1,2,3,5) ───────────────────────

async def quantity_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle quantity selection - tạo đơn hàng + hiển thị QR."""
    query = update.callback_query
    await query.answer()
    user = await get_user(query.from_user.id)
    lang = user.get("language", "vi") if user else "vi"

    # Parse: qty_{product_id}_{quantity}
    parts = query.data.split("_")
    product_id = int(parts[1])
    quantity = int(parts[2])
    product = await get_product(product_id)

    if not product:
        await query.edit_message_text(text=get_text("error", lang), parse_mode="HTML")
        return

    # Check stock
    stock = get_stock_count(product_id)
    if stock < quantity:
        await query.edit_message_text(
            text=get_text("out_of_stock", lang),
            reply_markup=back_to_menu_keyboard(lang),
            parse_mode="HTML"
        )
        return

    total = int(product["price"]) * quantity

    # Tạo đơn hàng pending
    order = await create_pending_order(
        user_id=user["user_id"],
        product_id=product_id,
        quantity=quantity,
        total_amount=total
    )

    order_code = order["order_code"]
    qr_url = generate_vietqr_url(total, order_code)

    # Xóa message cũ, gửi message mới có ảnh QR
    await query.message.delete()

    text = (
        f"🛒 <b>ĐƠN HÀNG #{order_code}</b>\n\n"
        f"📦 Sản phẩm: <b>{product['name']}</b>\n"
        f"🔢 Số lượng: <b>{quantity}</b>\n"
        f"💰 Tổng tiền: <b>{total:,}đ</b>\n\n"
        f"🏦 Ngân hàng: <b>{BANK_ID}</b>\n"
        f"💳 STK: <code>{BANK_ACCOUNT}</code>\n"
        f"👤 Chủ TK: <b>{BANK_NAME}</b>\n"
        f"📝 Nội dung CK: <code>{order_code}</code>\n\n"
        f"⚠️ <b>Quét QR bên dưới để thanh toán</b>\n"
        f"⏳ Sau khi chuyển khoản, hệ thống sẽ tự động giao hàng."
    )

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("❌ Hủy đơn", callback_data=f"cancel_order_{order['id']}")],
        [InlineKeyboardButton(get_text("btn_back_menu", lang), callback_data="main_menu_fresh")],
    ])

    await context.bot.send_photo(
        chat_id=query.message.chat_id,
        photo=qr_url,
        caption=text,
        reply_markup=keyboard,
        parse_mode="HTML"
    )

    # Thông báo cho admin
    for admin_id in ADMIN_IDS:
        try:
            admin_text = (
                f"🔔 <b>ĐƠN HÀNG MỚI</b>\n\n"
                f"📋 Mã đơn: <b>{order_code}</b>\n"
                f"👤 Khách: <b>{user['full_name']}</b> (@{user['username']})\n"
                f"🆔 ID: <code>{user['user_id']}</code>\n"
                f"📦 SP: <b>{product['name']}</b> x{quantity}\n"
                f"💰 Số tiền: <b>{total:,}đ</b>\n\n"
                f"✅ Xác nhận khi đã nhận tiền:\n"
                f"<code>/confirm {order['id']}</code>"
            )
            admin_kb = InlineKeyboardMarkup([
                [
                    InlineKeyboardButton("✅ Xác nhận", callback_data=f"adm_confirm_{order['id']}"),
                    InlineKeyboardButton("❌ Hủy", callback_data=f"adm_cancel_order_{order['id']}"),
                ]
            ])
            await context.bot.send_message(
                chat_id=admin_id, text=admin_text,
                reply_markup=admin_kb, parse_mode="HTML"
            )
        except Exception:
            pass


async def cancel_order_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Khách hủy đơn hàng."""
    query = update.callback_query
    await query.answer()

    from database import cancel_order
    order_id = int(query.data.replace("cancel_order_", ""))
    await cancel_order(order_id)

    user = await get_user(query.from_user.id)
    lang = user.get("language", "vi") if user else "vi"

    await query.message.delete()
    await context.bot.send_message(
        chat_id=query.message.chat_id,
        text=get_text("purchase_cancelled", lang),
        reply_markup=back_to_menu_keyboard(lang),
        parse_mode="HTML"
    )


async def main_menu_fresh_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Về menu chính từ message có ảnh (cần gửi message mới)."""
    query = update.callback_query
    await query.answer()
    await query.message.delete()

    from handlers.start import _send_main_menu
    from database import get_or_create_user
    user = await get_or_create_user(query.from_user.id)
    await _send_main_menu(update, context, user, edit=False)


def get_product_handlers():
    return [
        CallbackQueryHandler(buy_fast_callback, pattern=r"^buy_fast$"),
        CallbackQueryHandler(category_callback, pattern=r"^cat_\d+$"),
        CallbackQueryHandler(product_callback, pattern=r"^prod_\d+$"),
        CallbackQueryHandler(input_qty_callback, pattern=r"^input_qty_\d+$"),
        CallbackQueryHandler(quantity_callback, pattern=r"^qty_\d+_\d+$"),
        CallbackQueryHandler(cancel_order_callback, pattern=r"^cancel_order_\d+$"),
        CallbackQueryHandler(main_menu_fresh_callback, pattern=r"^main_menu_fresh$"),
        MessageHandler(filters.TEXT & ~filters.COMMAND, custom_quantity_handler),
    ]
