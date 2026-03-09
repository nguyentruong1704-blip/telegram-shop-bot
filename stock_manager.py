"""
Stock Manager - File-based stock storage.

Mỗi sản phẩm có 1 file .txt trong thư mục stock/
Mỗi dòng = 1 mã code.

Khi khách mua:
→ lấy code từ đầu file
→ xóa dòng đó khỏi file

Ưu điểm:
- rất nhanh
- không cần database cho stock
- dễ backup
"""

import os
import threading

STOCK_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stock")

# Lock để tránh race condition khi nhiều đơn mua cùng lúc
_stock_lock = threading.Lock()


# ===============================
# INTERNAL UTIL
# ===============================

def _ensure_stock_dir():
    """Tạo thư mục stock nếu chưa có."""
    os.makedirs(STOCK_DIR, exist_ok=True)


def _normalize_lines(lines: list[str]) -> list[str]:
    """
    Làm sạch dữ liệu dòng:
    - strip khoảng trắng
    - bỏ dòng rỗng
    """
    return [line.strip() for line in lines if line and line.strip()]


# ===============================
# FILE PATH
# ===============================

def get_stock_file_path(product_id: int) -> str:
    """Trả về đường dẫn file stock cho sản phẩm."""
    _ensure_stock_dir()
    return os.path.join(STOCK_DIR, f"product_{int(product_id)}.txt")


def ensure_stock_file(product_id: int) -> str:
    """Đảm bảo file stock tồn tại."""
    file_path = get_stock_file_path(product_id)

    if not os.path.exists(file_path):
        with open(file_path, "w", encoding="utf-8"):
            pass

    return file_path


# ===============================
# ADD STOCK
# ===============================

def add_codes_to_file(product_id: int, codes: list[str]) -> int:
    """
    Thêm mã vào file stock
    """
    if not isinstance(codes, list):
        return 0

    clean_codes = _normalize_lines(codes)
    if not clean_codes:
        return 0

    file_path = ensure_stock_file(product_id)

    with _stock_lock:
        with open(file_path, "a", encoding="utf-8") as f:
            for code in clean_codes:
                f.write(code + "\n")

    return len(clean_codes)


def overwrite_codes_file(product_id: int, codes: list[str]) -> int:
    """
    Ghi đè toàn bộ stock file
    """
    clean_codes = _normalize_lines(codes)

    file_path = ensure_stock_file(product_id)

    with _stock_lock:
        with open(file_path, "w", encoding="utf-8") as f:
            for code in clean_codes:
                f.write(code + "\n")

    return len(clean_codes)


# ===============================
# STOCK COUNT
# ===============================

def get_stock_count(product_id: int) -> int:
    """Đếm số code còn trong file"""
    file_path = get_stock_file_path(product_id)

    if not os.path.exists(file_path):
        return 0

    with _stock_lock:
        with open(file_path, "r", encoding="utf-8") as f:
            lines = _normalize_lines(f.readlines())

    return len(lines)


def has_enough_stock(product_id: int, quantity: int) -> bool:
    """Kiểm tra tồn kho"""
    if quantity <= 0:
        return False

    return get_stock_count(product_id) >= quantity


# ===============================
# READ STOCK
# ===============================

def get_stock_codes(product_id: int, limit: int = 50) -> list[str]:
    """
    Lấy N mã đầu tiên
    Dùng cho admin xem
    """

    if limit <= 0:
        return []

    file_path = get_stock_file_path(product_id)

    if not os.path.exists(file_path):
        return []

    with _stock_lock:
        with open(file_path, "r", encoding="utf-8") as f:
            lines = _normalize_lines(f.readlines())

    return lines[:limit]


def get_all_stock_codes(product_id: int) -> list[str]:
    """Đọc toàn bộ mã trong file"""

    file_path = get_stock_file_path(product_id)

    if not os.path.exists(file_path):
        return []

    with _stock_lock:
        with open(file_path, "r", encoding="utf-8") as f:
            lines = _normalize_lines(f.readlines())

    return lines


# ===============================
# BUY STOCK
# ===============================

def buy_codes_from_file(product_id: int, quantity: int) -> list[str]:
    """
    Mua code từ file

    Lấy N dòng đầu
    Sau đó ghi lại file phần còn lại
    """

    if quantity <= 0:
        return []

    file_path = get_stock_file_path(product_id)

    if not os.path.exists(file_path):
        return []

    with _stock_lock:

        with open(file_path, "r", encoding="utf-8") as f:
            lines = _normalize_lines(f.readlines())

        if len(lines) < quantity:
            return []

        bought_codes = lines[:quantity]
        remaining = lines[quantity:]

        with open(file_path, "w", encoding="utf-8") as f:
            for code in remaining:
                f.write(code + "\n")

    return bought_codes


# ===============================
# RETURN STOCK
# ===============================

def return_codes_to_file(product_id: int, codes: list[str], put_back_to_top: bool = True) -> int:
    """
    Trả code lại kho

    dùng khi:
    - giao hàng lỗi
    - rollback đơn
    """

    clean_codes = _normalize_lines(codes)

    if not clean_codes:
        return 0

    file_path = ensure_stock_file(product_id)

    with _stock_lock:

        with open(file_path, "r", encoding="utf-8") as f:
            existing = _normalize_lines(f.readlines())

        if put_back_to_top:
            new_lines = clean_codes + existing
        else:
            new_lines = existing + clean_codes

        with open(file_path, "w", encoding="utf-8") as f:
            for code in new_lines:
                f.write(code + "\n")

    return len(clean_codes)


# ===============================
# REMOVE SPECIFIC
# ===============================

def remove_specific_codes(product_id: int, codes_to_remove: list[str]) -> int:
    """
    Xóa code cụ thể khỏi stock
    """

    remove_set = set(_normalize_lines(codes_to_remove))

    if not remove_set:
        return 0

    file_path = get_stock_file_path(product_id)

    if not os.path.exists(file_path):
        return 0

    with _stock_lock:

        with open(file_path, "r", encoding="utf-8") as f:
            lines = _normalize_lines(f.readlines())

        remaining = []
        removed_count = 0

        for line in lines:
            if line in remove_set:
                removed_count += 1
            else:
                remaining.append(line)

        with open(file_path, "w", encoding="utf-8") as f:
            for code in remaining:
                f.write(code + "\n")

    return removed_count


# ===============================
# CLEAR / DELETE
# ===============================

def clear_stock_file(product_id: int) -> int:
    """Xóa toàn bộ stock"""

    file_path = get_stock_file_path(product_id)

    if not os.path.exists(file_path):
        return 0

    with _stock_lock:

        with open(file_path, "r", encoding="utf-8") as f:
            count = len(_normalize_lines(f.readlines()))

        with open(file_path, "w", encoding="utf-8"):
            pass

    return count


def delete_stock_file(product_id: int) -> bool:
    """Xóa file stock"""

    file_path = get_stock_file_path(product_id)

    with _stock_lock:

        if os.path.exists(file_path):
            os.remove(file_path)
            return True

    return False


# ===============================
# CHECK
# ===============================

def stock_file_exists(product_id: int) -> bool:
    """Kiểm tra file tồn tại"""
    return os.path.exists(get_stock_file_path(product_id))


# ===============================
# ADMIN PREVIEW
# ===============================

def get_stock_preview_text(product_id: int, limit: int = 20) -> str:
    """
    Preview kho cho admin
    """

    codes = get_stock_codes(product_id, limit)
    total = get_stock_count(product_id)

    if not codes:
        return "Kho trống."

    preview_lines = [f"{i+1}. {code}" for i, code in enumerate(codes)]
    preview = "\n".join(preview_lines)

    if total > limit:
        preview += f"\n\n... và còn {total-limit} mã khác"

    return preview