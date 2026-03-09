VI = {
    # Main menu
    "shop_title": "🏪 SHOP TÀI KHOẢN",
    "user_label": "👤 User",
    "rank_label": "💎 Hạng",
    "balance_label": "💰 Số dư",
    "support_label": "📞 Hỗ trợ",
    "welcome": "Chào mừng bạn đến với Shop! Bấm /start để bắt đầu.",

    # Buttons
    "btn_web_shop": "🌐 WEB SHOP",
    "btn_buy_fast": "🛒 MUA NHANH",
    "btn_topup": "💳 NẠP TIỀN",
    "btn_favorites": "⭐ YÊU THÍCH",
    "btn_history": "📜 LỊCH SỬ MUA",
    "btn_get_code": "📧 LẤY CODE (EMAIL)",
    "btn_profile": "👤 HỒ SƠ",
    "btn_clear": "🧹 Làm sạch",
    "btn_language": "🌐 NGÔN NGỮ",
    "btn_back": "🔙 Quay lại",
    "btn_back_menu": "🏠 Về menu chính",
    "btn_confirm": "✅ Xác nhận",
    "btn_cancel": "❌ Hủy",

    # Categories & Products
    "categories_title": "📂 Danh mục sản phẩm:",
    "products_title": "📦 Sản phẩm trong [{category}]:",
    "product_detail": "📦 <b>{name}</b>\n\n📝 {description}\n💰 Giá: <b>{price:,}đ</b>\n📊 Còn lại: <b>{stock}</b> sản phẩm",
    "select_quantity": "Chọn số lượng muốn mua:",
    "no_products": "Chưa có sản phẩm nào trong danh mục này.",
    "no_categories": "Chưa có danh mục nào. Vui lòng quay lại sau!",

    # Purchase
    "confirm_purchase": "🛒 Xác nhận mua hàng?\n\n📦 Sản phẩm: <b>{name}</b>\n🔢 Số lượng: <b>{qty}</b>\n💰 Tổng tiền: <b>{total:,}đ</b>\n\n💳 Số dư hiện tại: <b>{balance:,}đ</b>",
    "purchase_success": "✅ Mua hàng thành công!\n\n📦 Sản phẩm: <b>{name}</b>\n🔢 Số lượng: <b>{qty}</b>\n💰 Đã trừ: <b>{total:,}đ</b>\n💳 Số dư còn lại: <b>{remaining:,}đ</b>\n\n📧 Mã sản phẩm của bạn:",
    "insufficient_balance": "❌ Số dư không đủ!\n\n💰 Cần: <b>{needed:,}đ</b>\n💳 Số dư: <b>{balance:,}đ</b>\n\nVui lòng nạp thêm tiền.",
    "out_of_stock": "❌ Sản phẩm đã hết hàng hoặc không đủ số lượng!",
    "purchase_cancelled": "❌ Đã hủy giao dịch.",

    # Wallet / Top-up
    "topup_title": "💳 NẠP TIỀN\n\n💰 Số dư hiện tại: <b>{balance:,}đ</b>\n\nChọn số tiền muốn nạp hoặc liên hệ admin:",
    "topup_request": "📩 Yêu cầu nạp <b>{amount:,}đ</b> đã được gửi tới admin.\nVui lòng chờ xác nhận.",
    "topup_success": "✅ Nạp tiền thành công!\n💰 Đã nạp: <b>{amount:,}đ</b>\n💳 Số dư mới: <b>{balance:,}đ</b>",

    # History
    "history_title": "📜 LỊCH SỬ MUA HÀNG\n\n",
    "history_item": "🕐 {date}\n📦 {product} x{qty}\n💰 {total:,}đ\n─────────────\n",
    "history_empty": "📜 Chưa có lịch sử mua hàng.",

    # Profile
    "profile_title": "👤 HỒ SƠ CỦA BẠN\n\n🆔 ID: <code>{user_id}</code>\n👤 Tên: <b>{name}</b>\n💎 Hạng: <b>{rank}</b>\n💰 Số dư: <b>{balance:,}đ</b>\n📅 Ngày tham gia: <b>{joined}</b>\n🛒 Tổng đơn hàng: <b>{orders}</b>",

    # Language
    "lang_title": "🌐 NGÔN NGỮ / LANGUAGE\n\nChọn ngôn ngữ:",
    "lang_changed": "✅ Đã chuyển sang Tiếng Việt!",

    # Admin
    "admin_panel": "🔧 ADMIN PANEL",
    "admin_add_category": "📂 Thêm danh mục",
    "admin_add_product": "📦 Thêm sản phẩm",
    "admin_add_stock": "📋 Thêm kho (codes)",
    "admin_users": "👥 Quản lý Users",
    "admin_topup_user": "💰 Nạp tiền cho User",
    "admin_broadcast": "📢 Gửi thông báo",
    "admin_stats": "📊 Thống kê",
    "admin_enter_category": "Nhập tên danh mục mới:",
    "admin_category_added": "✅ Đã thêm danh mục: <b>{name}</b>",
    "admin_enter_product": "Nhập thông tin sản phẩm theo format:\n\n<code>Tên sản phẩm\nMô tả\nGiá (VND)\nID danh mục</code>",
    "admin_product_added": "✅ Đã thêm sản phẩm: <b>{name}</b>",
    "admin_enter_stock": "Nhập mã sản phẩm (mỗi mã 1 dòng):\n\nProduct ID: <b>{product_id}</b>",
    "admin_stock_added": "✅ Đã thêm <b>{count}</b> mã vào kho!",
    "admin_enter_user_id": "Nhập User ID cần nạp tiền:",
    "admin_enter_amount": "Nhập số tiền cần nạp (VND):",
    "admin_topup_done": "✅ Đã nạp <b>{amount:,}đ</b> cho user <b>{user_id}</b>",
    "admin_user_not_found": "❌ Không tìm thấy user!",
    "admin_enter_broadcast": "Nhập nội dung thông báo (HTML):",
    "admin_broadcast_done": "✅ Đã gửi thông báo tới <b>{count}</b> users!",
    "admin_not_authorized": "❌ Bạn không có quyền truy cập!",
    "admin_stats_text": "📊 <b>THỐNG KÊ</b>\n\n👥 Tổng users: <b>{users}</b>\n📦 Tổng sản phẩm: <b>{products}</b>\n📋 Tổng mã trong kho: <b>{stock}</b>\n🛒 Tổng đơn hàng: <b>{orders}</b>\n💰 Tổng doanh thu: <b>{revenue:,}đ</b>",
    "admin_select_product": "Chọn sản phẩm để thêm mã:",

    # Misc
    "cleared": "🧹 Đã làm sạch!",
    "error": "❌ Có lỗi xảy ra. Vui lòng thử lại!",
    "invalid_input": "❌ Dữ liệu không hợp lệ!",
}
