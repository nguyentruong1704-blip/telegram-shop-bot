from telegram import Update
from telegram.ext import ContextTypes

from database import (
    get_categories,
    get_products_by_category,
    get_product,
    create_pending_order,
)
from keyboards.menus import (
    categories_keyboard,
    products_keyboard,
    product_detail_keyboard,
    confirm_purchase_keyboard,
)
from stock_manager import get_stock_count

# ===============================
# CONFIG THANH TOÁN
# Bạn sửa lại cho đúng thông tin ngân hàng của bạn
# ===============================
BANK_NAME = "MB Bank"
BANK_ACCOUNT_NO = "0000000000"
BANK_ACCOUNT_NAME = "SHOP TAI KHOAN"


# ===============================
# HIỂN THỊ DANH MỤC MUA NHANH
# ===============================
async def show_buy_fast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    lang = context.user_data.get("lang", "vi")
    categories = await get_categories()

    if not categories:
        await query.edit_message_text("❌ Hiện chưa có danh mục nào.")
        return

    await query.edit_message_text(
        "🛒 Chọn danh mục:",
        reply_markup=categories_keyboard(categories, lang),
    )


# ===============================
# CALLBACK CHÍNH CHO LUỒNG MUA HÀNG
# ===============================
async def handle_buy_callbacks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    data = query.data or ""
    lang = context.user_data.get("lang", "vi")

    try:
        # -------------------------------------------------
        # MUA NHANH
        # -------------------------------------------------
        if data == "buy_fast":
            categories = await get_categories()

            if not categories:
                await query.edit_message_text("❌ Hiện chưa có danh mục nào.")
                return

            await query.edit_message_text(
                "🛒 Chọn danh mục:",
                reply_markup=categories_keyboard(categories, lang),
            )
            return

        # -------------------------------------------------
        # CHỌN DANH MỤC
        # cat_{id}
        # -------------------------------------------------
        elif data.startswith("cat_"):
            category_id = int(data.split("_")[1])

            products = await get_products_by_category(category_id)

            # Đồng bộ stock theo FILE
            for prod in products:
                prod["stock"] = get_stock_count(prod["id"])

            if not products:
                await query.edit_message_text("❌ Danh mục này chưa có sản phẩm.")
                return

            await query.edit_message_text(
                "📦 Chọn sản phẩm:",
                reply_markup=products_keyboard(products, category_id, lang),
            )
            return

        # -------------------------------------------------
        # CHỌN SẢN PHẨM
        # prod_{id}
        # -------------------------------------------------
        elif data.startswith("prod_"):
            product_id = int(data.split("_")[1])

            product = await get_product(product_id)
            if not product:
                await query.edit_message_text("❌ Sản phẩm không tồn tại.")
                return

            stock = get_stock_count(product_id)

            text = (
                f"📦 *{product['name']}*\n\n"
                f"📝 {product.get('description', 'Không có mô tả')}\n"
                f"💰 Giá: *{product['price']:,}đ*\n"
                f"📊 Còn lại: *{stock} sản phẩm*\n\n"
                "Chọn số lượng muốn mua:"
            )

            await query.edit_message_text(
                text=text,
                reply_markup=product_detail_keyboard(product_id, lang),
                parse_mode="Markdown",
            )
            return

        # -------------------------------------------------
        # NHẬP SỐ LƯỢNG TÙY CHỌN
        # qty_custom_{product_id}
        # -------------------------------------------------
        elif data.startswith("qty_custom_"):
            product_id = int(data.split("_")[2])

            product = await get_product(product_id)
            if not product:
                await query.message.reply_text("❌ Sản phẩm không tồn tại.")
                return

            stock = get_stock_count(product_id)
            if stock <= 0:
                await query.message.reply_text("❌ Sản phẩm đã hết hàng.")
                return

            context.user_data["awaiting_custom_quantity"] = True
            context.user_data["custom_qty_product_id"] = product_id

            await query.message.reply_text(
                f"✏️ Nhập số lượng bạn muốn mua.\nHiện còn: {stock} sản phẩm."
            )
            return

        # -------------------------------------------------
        # CHỌN SỐ LƯỢNG BẰNG NÚT
        # qty_{product_id}_{quantity}
        # -------------------------------------------------
        elif data.startswith("qty_"):
            parts = data.split("_")
            product_id = int(parts[1])
            quantity = int(parts[2])

            product = await get_product(product_id)
            if not product:
                await query.message.reply_text("❌ Sản phẩm không tồn tại.")
                return

            stock = get_stock_count(product_id)

            if stock <= 0:
                await query.message.reply_text("❌ Sản phẩm đã hết hàng.")
                return

            if quantity > stock:
                await query.message.reply_text(
                    f"❌ Chỉ còn {stock} sản phẩm trong kho."
                )
                return

            total = int(product["price"]) * quantity

            text = (
                "🛒 *XÁC NHẬN ĐƠN HÀNG*\n\n"
                f"📦 Sản phẩm: *{product['name']}*\n"
                f"🔢 Số lượng: *{quantity}*\n"
                f"💰 Tổng tiền: *{total:,}đ*"
            )

            await query.edit_message_text(
                text=text,
                reply_markup=confirm_purchase_keyboard(product_id, quantity, lang),
                parse_mode="Markdown",
            )
            return

        # -------------------------------------------------
        # XÁC NHẬN MUA
        # confirm_{product_id}_{quantity}
        # -------------------------------------------------
        elif data.startswith("confirm_"):
            parts = data.split("_")
            product_id = int(parts[1])
            quantity = int(parts[2])

            user_id = update.effective_user.id

            product = await get_product(product_id)
            if not product:
                await query.edit_message_text("❌ Sản phẩm không tồn tại.")
                return

            stock = get_stock_count(product_id)
            if stock <= 0:
                await query.edit_message_text("❌ Sản phẩm đã hết hàng.")
                return

            if quantity > stock:
                await query.edit_message_text(
                    f"❌ Chỉ còn {stock} sản phẩm trong kho."
                )
                return

            total_amount = int(product["price"]) * quantity

            # Tạo đơn chờ thanh toán
            order = await create_pending_order(
                user_id=user_id,
                product_id=product_id,
                quantity=quantity,
                total_amount=total_amount,
            )

            order_code = order["order_code"]

            text = (
                "💳 *TẠO ĐƠN THÀNH CÔNG*\n\n"
                f"📦 Sản phẩm: *{product['name']}*\n"
                f"🔢 Số lượng: *{quantity}*\n"
                f"💰 Tổng tiền: *{total_amount:,}đ*\n"
                f"🧾 Mã đơn: `{order_code}`\n\n"
                "*Vui lòng chuyển khoản đúng nội dung bên dưới:*\n"
                f"`{order_code}`\n\n"
                f"🏦 Ngân hàng: *{BANK_NAME}*\n"
                f"🔢 Số tài khoản: `{BANK_ACCOUNT_NO}`\n"
                f"👤 Chủ tài khoản: *{BANK_ACCOUNT_NAME}*\n\n"
                "⚠️ Sau khi thanh toán thành công, hệ thống sẽ tự động giao hàng."
            )

            await query.edit_message_text(
                text=text,
                parse_mode="Markdown",
            )
            return

    except Exception as e:
        print("BUY CALLBACK ERROR:", e)
        try:
            await query.message.reply_text("❌ Có lỗi xảy ra. Vui lòng thử /start lại.")
        except Exception:
            pass


# ===============================
# XỬ LÝ KHI USER NHẬP SỐ LƯỢNG TÙY CHỌN
# ===============================
async def handle_custom_quantity_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.user_data.get("awaiting_custom_quantity"):
        return

    text = (update.message.text or "").strip()
    lang = context.user_data.get("lang", "vi")

    try:
        quantity = int(text)
        if quantity <= 0:
            raise ValueError
    except ValueError:
        await update.message.reply_text("❌ Vui lòng nhập số nguyên hợp lệ lớn hơn 0.")
        return

    product_id = context.user_data.get("custom_qty_product_id")
    if not product_id:
        context.user_data.pop("awaiting_custom_quantity", None)
        await update.message.reply_text("❌ Không tìm thấy sản phẩm cần mua.")
        return

    product = await get_product(product_id)
    if not product:
        context.user_data.pop("awaiting_custom_quantity", None)
        context.user_data.pop("custom_qty_product_id", None)
        await update.message.reply_text("❌ Sản phẩm không tồn tại.")
        return

    # CHECK TỒN KHO THEO FILE
    stock = get_stock_count(product_id)

    if stock <= 0:
        await update.message.reply_text("❌ Sản phẩm đã hết hàng.")
        return

    if quantity > stock:
        await update.message.reply_text(
            f"❌ Chỉ còn {stock} sản phẩm trong kho. Vui lòng nhập số lượng nhỏ hơn hoặc bằng {stock}."
        )
        return

    total = int(product["price"]) * quantity

    context.user_data.pop("awaiting_custom_quantity", None)
    context.user_data.pop("custom_qty_product_id", None)

    text_confirm = (
        "🛒 *XÁC NHẬN ĐƠN HÀNG*\n\n"
        f"📦 Sản phẩm: *{product['name']}*\n"
        f"🔢 Số lượng: *{quantity}*\n"
        f"💰 Tổng tiền: *{total:,}đ*"
    )

    await update.message.reply_text(
        text=text_confirm,
        reply_markup=confirm_purchase_keyboard(product_id, quantity, lang),
        parse_mode="Markdown",
    )