"""Admin panel handlers - manage products, stock, users, broadcasts."""
from telegram import Update
from telegram.ext import (
    ContextTypes, CommandHandler, CallbackQueryHandler,
    ConversationHandler, MessageHandler, filters
)

from database import (
    get_user, add_category, add_product,
    update_user_balance, add_transaction, get_all_users,
    get_all_products, get_stats, get_product,
    confirm_order, cancel_order, get_pending_order,
    get_all_pending_orders
)
from stock_manager import (
    add_codes_to_file, get_stock_count, get_stock_codes,
    buy_codes_from_file, clear_stock_file
)
from keyboards.menus import admin_menu_keyboard, admin_products_keyboard, back_to_menu_keyboard
from locales import get_text
from config import ADMIN_IDS

# Conversation states
(ADD_CAT_NAME, ADD_PROD_INFO, ADD_STOCK_SELECT, ADD_STOCK_CODES,
 TOPUP_USER_ID, TOPUP_AMOUNT, BROADCAST_MSG) = range(7)


def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


# ─── Admin Menu ───────────────────────────────────────────────

async def admin_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /admin command."""
    user_id = update.effective_user.id
    if not is_admin(user_id):
        await update.message.reply_text(get_text("admin_not_authorized"), parse_mode="HTML")
        return

    user = await get_user(user_id)
    lang = user.get("language", "vi") if user else "vi"
    await update.message.reply_text(
        text=get_text("admin_panel", lang),
        reply_markup=admin_menu_keyboard(lang),
        parse_mode="HTML"
    )


async def admin_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Return to admin panel."""
    query = update.callback_query
    await query.answer()
    if not is_admin(query.from_user.id):
        return

    user = await get_user(query.from_user.id)
    lang = user.get("language", "vi") if user else "vi"
    await query.edit_message_text(
        text=get_text("admin_panel", lang),
        reply_markup=admin_menu_keyboard(lang),
        parse_mode="HTML"
    )


# ─── Add Category ─────────────────────────────────────────────

async def add_cat_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if not is_admin(query.from_user.id):
        return ConversationHandler.END

    user = await get_user(query.from_user.id)
    lang = user.get("language", "vi") if user else "vi"
    await query.edit_message_text(text=get_text("admin_enter_category", lang), parse_mode="HTML")
    return ADD_CAT_NAME


async def add_cat_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    name = update.message.text.strip()
    user = await get_user(update.effective_user.id)
    lang = user.get("language", "vi") if user else "vi"

    await add_category(name)
    await update.message.reply_text(
        text=get_text("admin_category_added", lang).format(name=name),
        reply_markup=admin_menu_keyboard(lang),
        parse_mode="HTML"
    )
    return ConversationHandler.END


# ─── Add Product ──────────────────────────────────────────────

async def add_prod_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if not is_admin(query.from_user.id):
        return ConversationHandler.END

    user = await get_user(query.from_user.id)
    lang = user.get("language", "vi") if user else "vi"
    await query.edit_message_text(text=get_text("admin_enter_product", lang), parse_mode="HTML")
    return ADD_PROD_INFO


async def add_prod_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = await get_user(update.effective_user.id)
    lang = user.get("language", "vi") if user else "vi"

    try:
        lines = update.message.text.strip().split("\n")
        name = lines[0].strip()
        description = lines[1].strip() if len(lines) > 1 else ""
        price = int(lines[2].strip()) if len(lines) > 2 else 0
        category_id = int(lines[3].strip()) if len(lines) > 3 else 1

        await add_product(name, description, price, category_id)
        await update.message.reply_text(
            text=get_text("admin_product_added", lang).format(name=name),
            reply_markup=admin_menu_keyboard(lang),
            parse_mode="HTML"
        )
    except (ValueError, IndexError):
        await update.message.reply_text(
            text=get_text("invalid_input", lang),
            reply_markup=admin_menu_keyboard(lang),
            parse_mode="HTML"
        )
    return ConversationHandler.END


# ─── Add Stock ────────────────────────────────────────────────

async def add_stock_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if not is_admin(query.from_user.id):
        return ConversationHandler.END

    user = await get_user(query.from_user.id)
    lang = user.get("language", "vi") if user else "vi"
    products = await get_all_products()
    if not products:
        await query.edit_message_text(
            text=get_text("no_products", lang),
            reply_markup=admin_menu_keyboard(lang),
            parse_mode="HTML"
        )
        return ConversationHandler.END

    await query.edit_message_text(
        text=get_text("admin_select_product", lang),
        reply_markup=admin_products_keyboard(products, lang),
        parse_mode="HTML"
    )
    return ADD_STOCK_SELECT


async def add_stock_select(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    # Handle "back" button
    if query.data == "admin":
        user = await get_user(query.from_user.id)
        lang = user.get("language", "vi") if user else "vi"
        await query.edit_message_text(
            text=get_text("admin_panel", lang),
            reply_markup=admin_menu_keyboard(lang),
            parse_mode="HTML"
        )
        return ConversationHandler.END

    product_id = int(query.data.replace("adm_stock_", ""))
    context.user_data["stock_product_id"] = product_id

    user = await get_user(query.from_user.id)
    lang = user.get("language", "vi") if user else "vi"
    await query.edit_message_text(
        text=get_text("admin_enter_stock", lang).format(product_id=product_id),
        parse_mode="HTML"
    )
    return ADD_STOCK_CODES


async def add_stock_codes(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = await get_user(update.effective_user.id)
    lang = user.get("language", "vi") if user else "vi"

    product_id = context.user_data.get("stock_product_id")
    codes = [line.strip() for line in update.message.text.strip().split("\n") if line.strip()]
    # Ghi vào file text thay vì database
    count = add_codes_to_file(product_id, codes)

    product = await get_product(product_id)
    file_path = f"stock/product_{product_id}.txt"
    await update.message.reply_text(
        text=(
            get_text("admin_stock_added", lang).format(count=count) +
            f"\n\n📁 File: <code>{file_path}</code>"
            f"\n📊 Tổng trong kho: <b>{get_stock_count(product_id)}</b>"
        ),
        reply_markup=admin_menu_keyboard(lang),
        parse_mode="HTML"
    )
    return ConversationHandler.END


# ─── Top-up User ──────────────────────────────────────────────

async def topup_user_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if not is_admin(query.from_user.id):
        return ConversationHandler.END

    user = await get_user(query.from_user.id)
    lang = user.get("language", "vi") if user else "vi"
    await query.edit_message_text(text=get_text("admin_enter_user_id", lang), parse_mode="HTML")
    return TOPUP_USER_ID


async def topup_user_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = await get_user(update.effective_user.id)
    lang = user.get("language", "vi") if user else "vi"

    try:
        target_id = int(update.message.text.strip())
        target_user = await get_user(target_id)
        if not target_user:
            await update.message.reply_text(
                text=get_text("admin_user_not_found", lang),
                reply_markup=admin_menu_keyboard(lang),
                parse_mode="HTML"
            )
            return ConversationHandler.END

        context.user_data["topup_target_id"] = target_id
        await update.message.reply_text(
            text=get_text("admin_enter_amount", lang),
            parse_mode="HTML"
        )
        return TOPUP_AMOUNT
    except ValueError:
        await update.message.reply_text(
            text=get_text("invalid_input", lang),
            reply_markup=admin_menu_keyboard(lang),
            parse_mode="HTML"
        )
        return ConversationHandler.END


async def topup_amount(update: Update, context: ContextTypes.DEFAULT_TYPE):
    admin_user = await get_user(update.effective_user.id)
    lang = admin_user.get("language", "vi") if admin_user else "vi"

    try:
        amount = int(update.message.text.strip())
        target_id = context.user_data.get("topup_target_id")

        await update_user_balance(target_id, amount)
        await add_transaction(
            user_id=target_id,
            tx_type="topup",
            amount=amount,
            description="Admin nạp tiền"
        )

        # Notify the user
        target_user = await get_user(target_id)
        target_lang = target_user.get("language", "vi") if target_user else "vi"
        try:
            await context.bot.send_message(
                chat_id=target_id,
                text=get_text("topup_success", target_lang).format(
                    amount=amount, balance=target_user["balance"]
                ),
                parse_mode="HTML"
            )
        except Exception:
            pass

        await update.message.reply_text(
            text=get_text("admin_topup_done", lang).format(amount=amount, user_id=target_id),
            reply_markup=admin_menu_keyboard(lang),
            parse_mode="HTML"
        )
    except ValueError:
        await update.message.reply_text(
            text=get_text("invalid_input", lang),
            reply_markup=admin_menu_keyboard(lang),
            parse_mode="HTML"
        )
    return ConversationHandler.END


# ─── Admin Top-up Command (shortcut) ─────────────────────────

async def topup_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /topup <user_id> <amount> command."""
    if not is_admin(update.effective_user.id):
        return

    try:
        args = context.args
        target_id = int(args[0])
        amount = int(args[1])

        target_user = await get_user(target_id)
        if not target_user:
            await update.message.reply_text(get_text("admin_user_not_found"), parse_mode="HTML")
            return

        await update_user_balance(target_id, amount)
        await add_transaction(
            user_id=target_id, tx_type="topup", amount=amount,
            description="Admin nạp tiền (command)"
        )

        # Notify user
        target_lang = target_user.get("language", "vi")
        new_user = await get_user(target_id)
        try:
            await context.bot.send_message(
                chat_id=target_id,
                text=get_text("topup_success", target_lang).format(
                    amount=amount, balance=new_user["balance"]
                ),
                parse_mode="HTML"
            )
        except Exception:
            pass

        await update.message.reply_text(
            f"✅ Nạp {amount:,}đ cho user {target_id} thành công!",
            parse_mode="HTML"
        )
    except (IndexError, ValueError):
        await update.message.reply_text(
            "Sử dụng: <code>/topup [user_id] [amount]</code>",
            parse_mode="HTML"
        )


# ─── Broadcast ────────────────────────────────────────────────

async def broadcast_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if not is_admin(query.from_user.id):
        return ConversationHandler.END

    user = await get_user(query.from_user.id)
    lang = user.get("language", "vi") if user else "vi"
    await query.edit_message_text(text=get_text("admin_enter_broadcast", lang), parse_mode="HTML")
    return BROADCAST_MSG


async def broadcast_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    admin_user = await get_user(update.effective_user.id)
    lang = admin_user.get("language", "vi") if admin_user else "vi"

    msg = update.message.text
    users = await get_all_users()
    sent = 0
    for u in users:
        try:
            await context.bot.send_message(
                chat_id=u["user_id"], text=msg, parse_mode="HTML"
            )
            sent += 1
        except Exception:
            pass

    await update.message.reply_text(
        text=get_text("admin_broadcast_done", lang).format(count=sent),
        reply_markup=admin_menu_keyboard(lang),
        parse_mode="HTML"
    )
    return ConversationHandler.END


# ─── View Stock ───────────────────────────────────────────────

async def view_stock_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show product list to view stock."""
    query = update.callback_query
    await query.answer()
    if not is_admin(query.from_user.id):
        return

    user = await get_user(query.from_user.id)
    lang = user.get("language", "vi") if user else "vi"
    products = await get_all_products()
    if not products:
        await query.edit_message_text(
            text="📋 Chưa có sản phẩm nào.",
            reply_markup=admin_menu_keyboard(lang),
            parse_mode="HTML"
        )
        return

    # Build product list with stock count
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup
    keyboard = []
    for prod in products:
        stock = get_stock_count(prod['id'])
        keyboard.append([InlineKeyboardButton(
            f"📦 {prod['name']} - Kho: {stock}",
            callback_data=f"adm_viewstock_{prod['id']}"
        )])
    keyboard.append([InlineKeyboardButton("🔙 Quay lại", callback_data="admin")])

    await query.edit_message_text(
        text="📋 <b>XEM KHO (FILE)</b>\nChọn sản phẩm để xem mã trong kho:",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="HTML"
    )


async def view_stock_detail_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show stock codes for a product từ file."""
    query = update.callback_query
    await query.answer()
    if not is_admin(query.from_user.id):
        return

    product_id = int(query.data.replace("adm_viewstock_", ""))
    product = await get_product(product_id)
    # Đọc từ file text
    codes = get_stock_codes(product_id, limit=30)
    total_count = get_stock_count(product_id)

    from telegram import InlineKeyboardButton, InlineKeyboardMarkup

    file_path = f"stock/product_{product_id}.txt"
    if not codes:
        text = f"📦 <b>{product['name']}</b>\n📁 File: <code>{file_path}</code>\n\n❌ Kho trống - không có mã nào."
    else:
        text = f"📦 <b>{product['name']}</b>\n📁 File: <code>{file_path}</code>\n📊 Còn <b>{total_count}</b> mã trong kho:\n\n"
        for i, code in enumerate(codes, 1):
            # Che bớt mã để bảo mật, chỉ hiện 4 ký tự đầu
            masked = code[:4] + '***' if len(code) > 4 else code
            text += f"{i}. <code>{masked}</code>\n"
        if total_count > 30:
            text += f"\n... và <b>{total_count - 30}</b> mã khác"

    keyboard = [
        [InlineKeyboardButton("🔙 Quay lại", callback_data="adm_view_stock")],
    ]
    await query.edit_message_text(
        text=text,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="HTML"
    )


# ─── Delete Stock ─────────────────────────────────────────────

async def delete_stock_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show product list to delete stock."""
    query = update.callback_query
    await query.answer()
    if not is_admin(query.from_user.id):
        return

    user = await get_user(query.from_user.id)
    lang = user.get("language", "vi") if user else "vi"
    products = await get_all_products()

    from telegram import InlineKeyboardButton, InlineKeyboardMarkup
    keyboard = []
    for prod in products:
        stock = get_stock_count(prod['id'])
        if stock > 0:
            keyboard.append([InlineKeyboardButton(
                f"🗑 {prod['name']} ({stock} mã)",
                callback_data=f"adm_delstock_{prod['id']}"
            )])
    if not keyboard:
        await query.edit_message_text(
            text="🗑 Không có mã nào trong kho để xóa.",
            reply_markup=admin_menu_keyboard(lang),
            parse_mode="HTML"
        )
        return

    keyboard.append([InlineKeyboardButton("🔙 Quay lại", callback_data="admin")])
    await query.edit_message_text(
        text="🗑 <b>XÓA KHO</b>\nChọn sản phẩm để xóa TẤT CẢ mã chưa bán:",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="HTML"
    )


async def delete_stock_confirm_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Confirm and delete all unsold stock for a product."""
    query = update.callback_query
    await query.answer()
    if not is_admin(query.from_user.id):
        return

    product_id = int(query.data.replace("adm_delstock_", ""))
    product = await get_product(product_id)
    # Xóa tất cả mã trong file
    count = clear_stock_file(product_id)

    user = await get_user(query.from_user.id)
    lang = user.get("language", "vi") if user else "vi"

    await query.edit_message_text(
        text=f"✅ Đã xóa <b>{count}</b> mã trong file của sản phẩm <b>{product['name']}</b>!\n📁 File đã được làm trống.",
        reply_markup=admin_menu_keyboard(lang),
        parse_mode="HTML"
    )


# ─── Stats ────────────────────────────────────────────────────

async def stats_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if not is_admin(query.from_user.id):
        return

    user = await get_user(query.from_user.id)
    lang = user.get("language", "vi") if user else "vi"
    stats = await get_stats()

    await query.edit_message_text(
        text=get_text("admin_stats_text", lang).format(**stats),
        reply_markup=admin_menu_keyboard(lang),
        parse_mode="HTML"
    )


# ─── Cancel (works from anywhere) ────────────────────────────

async def cancel_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = await get_user(update.effective_user.id)
    lang = user.get("language", "vi") if user else "vi"
    await update.message.reply_text(
        text=get_text("admin_panel", lang),
        reply_markup=admin_menu_keyboard(lang),
        parse_mode="HTML"
    )
    return ConversationHandler.END


async def cancel_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Cancel via callback button - return to admin menu."""
    query = update.callback_query
    await query.answer()
    user = await get_user(query.from_user.id)
    lang = user.get("language", "vi") if user else "vi"
    await query.edit_message_text(
        text=get_text("admin_panel", lang),
        reply_markup=admin_menu_keyboard(lang),
        parse_mode="HTML"
    )
    return ConversationHandler.END


def _common_fallbacks():
    """Common fallback handlers for all conversation handlers."""
    return [
        CommandHandler("cancel", cancel_command),
        CommandHandler("start", cancel_command),
        CallbackQueryHandler(cancel_callback, pattern=r"^(admin|main_menu)$"),
    ]


def get_admin_handlers():
    """Return all admin-related handlers."""
    # Conversation handlers for multi-step flows
    add_cat_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(add_cat_start, pattern=r"^adm_add_cat$")],
        states={ADD_CAT_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_cat_name)]},
        fallbacks=_common_fallbacks(),
    )

    add_prod_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(add_prod_start, pattern=r"^adm_add_prod$")],
        states={ADD_PROD_INFO: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_prod_info)]},
        fallbacks=_common_fallbacks(),
    )

    add_stock_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(add_stock_start, pattern=r"^adm_add_stock$")],
        states={
            ADD_STOCK_SELECT: [
                CallbackQueryHandler(add_stock_select, pattern=r"^(adm_stock_\d+|admin)$"),
            ],
            ADD_STOCK_CODES: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_stock_codes)],
        },
        fallbacks=_common_fallbacks(),
    )

    topup_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(topup_user_start, pattern=r"^adm_topup$")],
        states={
            TOPUP_USER_ID: [MessageHandler(filters.TEXT & ~filters.COMMAND, topup_user_id)],
            TOPUP_AMOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, topup_amount)],
        },
        fallbacks=_common_fallbacks(),
    )

    broadcast_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(broadcast_start, pattern=r"^adm_broadcast$")],
        states={BROADCAST_MSG: [MessageHandler(filters.TEXT & ~filters.COMMAND, broadcast_message)]},
        fallbacks=_common_fallbacks(),
    )

    return [
        CommandHandler("admin", admin_command),
        CommandHandler("topup", topup_command),
        CommandHandler("confirm", confirm_command),
        add_cat_conv,
        add_prod_conv,
        add_stock_conv,
        topup_conv,
        broadcast_conv,
        CallbackQueryHandler(admin_callback, pattern=r"^admin$"),
        CallbackQueryHandler(stats_callback, pattern=r"^adm_stats$"),
        CallbackQueryHandler(view_stock_callback, pattern=r"^adm_view_stock$"),
        CallbackQueryHandler(view_stock_detail_callback, pattern=r"^adm_viewstock_\d+$"),
        CallbackQueryHandler(delete_stock_callback, pattern=r"^adm_del_stock$"),
        CallbackQueryHandler(delete_stock_confirm_callback, pattern=r"^adm_delstock_\d+$"),
        CallbackQueryHandler(confirm_order_callback, pattern=r"^adm_confirm_\d+$"),
        CallbackQueryHandler(cancel_order_admin_callback, pattern=r"^adm_cancel_order_\d+$"),
        CallbackQueryHandler(pending_orders_callback, pattern=r"^adm_orders$"),
    ]


# ─── Order Confirmation (QR Payment) ─────────────────────

async def confirm_order_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin xác nhận đơn hàng đã thanh toán → giao code từ file."""
    query = update.callback_query
    await query.answer()
    if not is_admin(query.from_user.id):
        return

    order_id = int(query.data.replace("adm_confirm_", ""))
    await _process_confirm_order(order_id, query, context)


async def confirm_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /confirm <order_id> command."""
    if not is_admin(update.effective_user.id):
        return
    try:
        order_id = int(context.args[0])
        order = await get_pending_order(order_id=order_id)
        if not order:
            await update.message.reply_text("❌ Không tìm thấy đơn hàng!", parse_mode="HTML")
            return
        if order["status"] != "pending":
            await update.message.reply_text(f"❌ Đơn #{order['order_code']} đã được xử lý ({order['status']}).", parse_mode="HTML")
            return

        # Xác nhận và giao hàng
        result = await _deliver_order(order, context)
        await update.message.reply_text(result, parse_mode="HTML")
    except (IndexError, ValueError):
        await update.message.reply_text("Sử dụng: <code>/confirm [order_id]</code>", parse_mode="HTML")


async def _process_confirm_order(order_id: int, query, context):
    """Xử lý xác nhận đơn hàng."""
    order = await get_pending_order(order_id=order_id)
    if not order:
        await query.edit_message_text("❌ Không tìm thấy đơn hàng!", parse_mode="HTML")
        return
    if order["status"] != "pending":
        await query.edit_message_text(
            f"❌ Đơn #{order['order_code']} đã được xử lý ({order['status']}).",
            parse_mode="HTML"
        )
        return

    result = await _deliver_order(order, context)
    await query.edit_message_text(text=result, parse_mode="HTML")


async def _deliver_order(order: dict, context) -> str:
    """Lấy code từ file và gửi cho khách."""
    product = await get_product(order["product_id"])

    # Lấy code từ file
    codes = buy_codes_from_file(order["product_id"], order["quantity"])
    if not codes:
        return f"❌ Hết hàng! Sản phẩm <b>{product['name']}</b> không đủ code trong kho."

    # Xác nhận đơn
    await confirm_order(order["id"])

    # Ghi transaction
    await add_transaction(
        user_id=order["user_id"],
        tx_type="purchase",
        amount=order["total_amount"],
        product_id=order["product_id"],
        quantity=order["quantity"],
        description=f"QR Payment #{order['order_code']}"
    )

    # Gửi code cho khách
    user = await get_user(order["user_id"])
    user_lang = user.get("language", "vi") if user else "vi"
    codes_text = "\n".join([f"<code>{code}</code>" for code in codes])

    customer_msg = (
        f"✅ <b>THANH TOÁN THÀNH CÔNG!</b>\n\n"
        f"📋 Đơn: <b>#{order['order_code']}</b>\n"
        f"📦 SP: <b>{product['name']}</b> x{order['quantity']}\n"
        f"💰 Số tiền: <b>{order['total_amount']:,}đ</b>\n\n"
        f"📧 Mã sản phẩm của bạn:\n{codes_text}"
    )
    try:
        from keyboards.menus import back_to_menu_keyboard
        await context.bot.send_message(
            chat_id=order["user_id"],
            text=customer_msg,
            reply_markup=back_to_menu_keyboard(user_lang),
            parse_mode="HTML"
        )
    except Exception:
        pass

    return (
        f"✅ <b>ĐÃ GIAO HÀNG</b>\n\n"
        f"📋 Đơn: #{order['order_code']}\n"
        f"📦 {product['name']} x{order['quantity']}\n"
        f"💰 {order['total_amount']:,}đ\n"
        f"📧 Đã gửi {len(codes)} code cho khách."
    )


async def cancel_order_admin_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin hủy đơn hàng."""
    query = update.callback_query
    await query.answer()
    if not is_admin(query.from_user.id):
        return

    order_id = int(query.data.replace("adm_cancel_order_", ""))
    order = await get_pending_order(order_id=order_id)
    if order and order["status"] == "pending":
        await cancel_order(order_id)
        # Thông báo khách
        try:
            await context.bot.send_message(
                chat_id=order["user_id"],
                text=f"❌ Đơn hàng <b>#{order['order_code']}</b> đã bị hủy bởi admin.",
                parse_mode="HTML"
            )
        except Exception:
            pass
        await query.edit_message_text(
            f"❌ Đã hủy đơn <b>#{order['order_code']}</b>.",
            parse_mode="HTML"
        )
    else:
        await query.edit_message_text("❌ Đơn đã được xử lý.", parse_mode="HTML")


async def pending_orders_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Hiển thị danh sách đơn chờ thanh toán."""
    query = update.callback_query
    await query.answer()
    if not is_admin(query.from_user.id):
        return

    orders = await get_all_pending_orders()
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup

    if not orders:
        await query.edit_message_text(
            "📋 Không có đơn hàng nào đang chờ.",
            reply_markup=admin_menu_keyboard(),
            parse_mode="HTML"
        )
        return

    text = f"📋 <b>ĐƠN HÀNG CHỞ ({len(orders)})</b>\n\n"
    keyboard = []
    for o in orders[:10]:
        text += (
            f"📋 <b>#{o['order_code']}</b> | "
            f"{o['full_name']} | "
            f"{o['product_name']} x{o['quantity']} | "
            f"<b>{o['total_amount']:,}đ</b>\n"
        )
        keyboard.append([
            InlineKeyboardButton(f"✅ #{o['order_code']}", callback_data=f"adm_confirm_{o['id']}"),
            InlineKeyboardButton(f"❌ #{o['order_code']}", callback_data=f"adm_cancel_order_{o['id']}"),
        ])
    keyboard.append([InlineKeyboardButton("🔙 Quay lại", callback_data="admin")])

    await query.edit_message_text(
        text=text,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="HTML"
    )

