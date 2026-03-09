from aiohttp import web
import json
import logging
import os
from datetime import datetime

from database import get_order_by_code, get_order_by_id, update_order_status
from stock_manager import buy_codes_from_file

# =========================
# CONFIG
# =========================
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

ADMIN_CHAT_ID = 526258911
DELIVERY_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "deliveries")


# =========================
# DELIVERY TXT
# =========================
def ensure_delivery_dir():
    os.makedirs(DELIVERY_DIR, exist_ok=True)


def create_order_txt_file(
    order_code: str,
    product_name: str,
    quantity: int,
    total_amount: int,
    codes: list[str],
) -> str:
    """
    Tạo file txt chứa thông tin đơn hàng và mã sản phẩm.
    Trả về đường dẫn file.
    """
    ensure_delivery_dir()

    safe_order_code = order_code.replace("/", "_").replace("\\", "_").strip()
    file_path = os.path.join(DELIVERY_DIR, f"{safe_order_code}.txt")

    codes_text = "\n".join(codes) if codes else "Không có dữ liệu"

    content = (
        "ĐƠN HÀNG THÀNH CÔNG\n"
        "====================\n\n"
        f"Mã đơn: {order_code}\n"
        f"Sản phẩm: {product_name}\n"
        f"Số lượng: {quantity}\n"
        f"Thanh toán: {total_amount}đ\n"
        f"Thời gian tạo file: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n\n"
        "THÔNG TIN NHẬN HÀNG:\n"
        "--------------------\n"
        f"{codes_text}\n\n"
        "Cảm ơn bạn đã ủng hộ shop!\n"
    )

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)

    return file_path


# =========================
# WEBHOOK HANDLER
# =========================
async def handle_webhook(request):
    bot = request.app["bot"]

    try:
        # 1. Nhận dữ liệu IPN
        data = await request.json()
        logger.info(f"==> NHẬN IPN: {json.dumps(data, ensure_ascii=False)}")

        # 2. Lấy nội dung chuyển khoản
        description = data.get("description", "") or data.get("content", "") or ""
        desc_upper = description.upper()

        if "DH" not in desc_upper:
            logger.warning("IPN không có mã đơn DH")
            return web.Response(text="Không có mã đơn", status=200)

        # 3. Parse mã đơn
        try:
            start_index = desc_upper.index("DH")
            after_dh = description[start_index:].strip()
            order_code = after_dh.split()[0].strip().upper()

            if not order_code.startswith("DH"):
                raise ValueError("Mã đơn không hợp lệ")

            logger.info(f"Đang xử lý mã đơn: {order_code}")

        except Exception as e:
            logger.error(f"Lỗi phân tích mã đơn: {e}")
            return web.Response(text="Mã đơn không hợp lệ", status=200)

        # 4. Tìm đơn trong DB theo order_code
        order = await get_order_by_code(order_code)
        if not order:
            logger.error(f"Không tìm thấy đơn hàng với mã {order_code}")
            await bot.send_message(
                chat_id=ADMIN_CHAT_ID,
                text=(
                    f"⚠️ CẢNH BÁO: Nhận được tiền nhưng không tìm thấy đơn hàng.\n"
                    f"Mã đơn: {order_code}\n"
                    f"Nội dung CK: {description}"
                ),
            )
            return web.Response(text="Order not found", status=200)

        order_id = order["id"]

        # 5. Kiểm tra trạng thái
        if order["status"] != "pending":
            logger.info(
                f"Đơn {order_code} (ID {order_id}) đã xử lý trước đó với trạng thái: {order['status']}"
            )
            return web.Response(text="Order already processed", status=200)

        # 6. Lấy mã từ FILE stock
        codes = buy_codes_from_file(
            product_id=order["product_id"],
            quantity=order["quantity"],
        )

        if not codes:
            logger.error(f"Kho file không đủ cho đơn {order_code}")
            await bot.send_message(
                chat_id=ADMIN_CHAT_ID,
                text=(
                    f"⚠️ CẢNH BÁO: Đơn {order_code} đã nhận tiền nhưng giao hàng thất bại.\n"
                    f"Lý do: Không đủ tồn kho file.\n"
                    f"ID đơn: {order_id}"
                ),
            )
            return web.Response(text="Out of stock", status=200)

        # 7. Update trạng thái đơn
        await update_order_status(order_id, "confirmed")

        # 8. Lấy lại order mới nhất
        updated_order = await get_order_by_id(order_id)
        if updated_order:
            order = updated_order

        # 9. Gửi tin nhắn báo thành công trước
        await bot.send_message(
            chat_id=order["user_id"],
            text=(
                "✅ THANH TOÁN THÀNH CÔNG!\n\n"
                f"📦 Đơn hàng: {order_code}\n"
                f"🎁 Sản phẩm: {order.get('product_name', 'Sản phẩm')}\n"
                f"🔢 Số lượng: {order['quantity']}\n"
                f"💰 Thanh toán: {order['total_amount']}đ\n\n"
                "Shop gửi bạn file txt chứa thông tin nhận hàng ngay sau đây."
            ),
        )

        # 10. Tạo file txt
        file_path = create_order_txt_file(
            order_code=order_code,
            product_name=order.get("product_name", "Sản phẩm"),
            quantity=order["quantity"],
            total_amount=order["total_amount"],
            codes=codes,
        )

        # 11. Gửi file txt cho khách
        with open(file_path, "rb") as f:
            await bot.send_document(
                chat_id=order["user_id"],
                document=f,
                filename=os.path.basename(file_path),
                caption=f"📄 File đơn hàng {order_code}",
            )

        # 12. Báo admin
        await bot.send_message(
            chat_id=ADMIN_CHAT_ID,
            text=(
                f"💰 THÀNH CÔNG: Đơn {order_code} đã tự động giao hàng.\n"
                f"ID đơn: #{order_id}\n"
                f"Sản phẩm: {order.get('product_name', 'Sản phẩm')}\n"
                f"Số lượng: {order['quantity']}\n"
                f"Doanh thu: +{order['total_amount']}đ"
            ),
        )

        logger.info(f"Đã hoàn tất đơn {order_code}")

        # 13. Xóa file tạm sau khi gửi
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
        except Exception as e:
            logger.warning(f"Không xóa được file tạm {file_path}: {e}")

        return web.Response(text="OK", status=200)

    except Exception as e:
        logger.exception(f"Lỗi hệ thống Webhook: {e}")
        return web.Response(text="Error", status=500)


# =========================
# APP FACTORY
# =========================
def create_webhook_app(bot):
    app = web.Application()
    app["bot"] = bot
    app.router.add_post("/webhook", handle_webhook)
    return app