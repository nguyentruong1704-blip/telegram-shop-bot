from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from locales import get_text


def main_menu_keyboard(lang: str = "vi") -> InlineKeyboardMarkup:
    """Main menu keyboard."""
    keyboard = [
        [
            InlineKeyboardButton(get_text("btn_buy_fast", lang), callback_data="buy_fast"),
            InlineKeyboardButton(get_text("btn_history", lang), callback_data="history"),
        ],
        [
            InlineKeyboardButton(get_text("btn_profile", lang), callback_data="profile"),
        ],
        [
            InlineKeyboardButton(get_text("btn_language", lang), callback_data="language"),
        ],
    ]
    return InlineKeyboardMarkup(keyboard)


def back_to_menu_keyboard(lang: str = "vi") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(get_text("btn_back_menu", lang), callback_data="main_menu")]
    ])


def back_button_keyboard(callback_data: str, lang: str = "vi") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(get_text("btn_back", lang), callback_data=callback_data)]
    ])


def categories_keyboard(categories: list[dict], lang: str = "vi") -> InlineKeyboardMarkup:
    keyboard = []

    for cat in categories:
        keyboard.append([
            InlineKeyboardButton(
                f"{cat['emoji']} {cat['name']}",
                callback_data=f"cat_{cat['id']}"
            )
        ])

    keyboard.append([
        InlineKeyboardButton(get_text("btn_back_menu", lang), callback_data="main_menu")
    ])

    return InlineKeyboardMarkup(keyboard)


def products_keyboard(products: list[dict], category_id: int, lang: str = "vi") -> InlineKeyboardMarkup:
    keyboard = []

    for prod in products:
        stock = int(prod.get("stock", 0))
        stock_label = f"[{stock}]" if stock > 0 else "[Hết]"

        keyboard.append([
            InlineKeyboardButton(
                f"{prod['name']} - {prod['price']:,}đ {stock_label}",
                callback_data=f"prod_{prod['id']}"
            )
        ])

    keyboard.append([
        InlineKeyboardButton(get_text("btn_back", lang), callback_data="buy_fast")
    ])

    return InlineKeyboardMarkup(keyboard)


def product_detail_keyboard(product_id: int, lang: str = "vi") -> InlineKeyboardMarkup:
    """
    Keyboard chi tiết sản phẩm.
    Đã sửa callback_data của nút Nhập số lượng để khớp với handler xử lý tin nhắn.
    """
    keyboard = [
        [
            InlineKeyboardButton("1️⃣", callback_data=f"qty_{product_id}_1"),
            InlineKeyboardButton("2️⃣", callback_data=f"qty_{product_id}_2"),
            InlineKeyboardButton("3️⃣", callback_data=f"qty_{product_id}_3"),
        ],
        [
            InlineKeyboardButton("5️⃣", callback_data=f"qty_{product_id}_5"),
            # Sử dụng input_qty_ thay vì qty_custom_ để kích hoạt trạng thái nhập văn bản
            InlineKeyboardButton("✏️ Nhập số lượng", callback_data=f"input_qty_{product_id}"),
        ],
        [
            InlineKeyboardButton(get_text("btn_back", lang), callback_data="buy_fast")
        ],
    ]

    return InlineKeyboardMarkup(keyboard)


def confirm_purchase_keyboard(product_id: int, quantity: int, lang: str = "vi") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                get_text("btn_confirm", lang),
                callback_data=f"confirm_{product_id}_{quantity}"
            ),
            InlineKeyboardButton(
                get_text("btn_cancel", lang),
                callback_data="buy_fast"
            ),
        ]
    ])


def topup_keyboard(lang: str = "vi") -> InlineKeyboardMarkup:
    """
    Giữ lại hàm này để không lỗi import từ handlers/wallet.py
    """
    amounts = [10000, 20000, 50000, 100000, 200000, 500000]
    keyboard = []
    row = []

    for amount in amounts:
        row.append(
            InlineKeyboardButton(f"{amount:,}đ", callback_data=f"topup_{amount}")
        )
        if len(row) == 2:
            keyboard.append(row)
            row = []

    if row:
        keyboard.append(row)

    keyboard.append([
        InlineKeyboardButton(get_text("btn_back_menu", lang), callback_data="main_menu")
    ])

    return InlineKeyboardMarkup(keyboard)


def language_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🇻🇳 Tiếng Việt", callback_data="lang_vi")],
        [InlineKeyboardButton("🇬🇧 English", callback_data="lang_en")],
        [InlineKeyboardButton("🔙", callback_data="main_menu")],
    ])


def admin_menu_keyboard(lang: str = "vi") -> InlineKeyboardMarkup:
    keyboard = [
        [InlineKeyboardButton("📋 Đơn hàng chờ", callback_data="adm_orders")],
        [InlineKeyboardButton(get_text("admin_add_category", lang), callback_data="adm_add_cat")],
        [InlineKeyboardButton(get_text("admin_add_product", lang), callback_data="adm_add_prod")],
        [InlineKeyboardButton(get_text("admin_add_stock", lang), callback_data="adm_add_stock")],
        [
            InlineKeyboardButton("📋 Xem kho", callback_data="adm_view_stock"),
            InlineKeyboardButton("🗑 Xóa kho", callback_data="adm_del_stock"),
        ],
        [InlineKeyboardButton(get_text("admin_topup_user", lang), callback_data="adm_topup")],
        [InlineKeyboardButton(get_text("admin_stats", lang), callback_data="adm_stats")],
        [InlineKeyboardButton(get_text("admin_broadcast", lang), callback_data="adm_broadcast")],
        [InlineKeyboardButton(get_text("btn_back_menu", lang), callback_data="main_menu")],
    ]

    return InlineKeyboardMarkup(keyboard)


def admin_products_keyboard(products: list[dict], lang: str = "vi") -> InlineKeyboardMarkup:
    keyboard = []

    for prod in products:
        keyboard.append([
            InlineKeyboardButton(
                f"{prod['name']} ({prod.get('category_name', '')})",
                callback_data=f"adm_stock_{prod['id']}"
            )
        ])

    keyboard.append([
        InlineKeyboardButton(get_text("btn_back", lang), callback_data="admin")
    ])

    return InlineKeyboardMarkup(keyboard)