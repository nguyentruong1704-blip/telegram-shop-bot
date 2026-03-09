import aiosqlite
import time
import random
import string
from config import DATABASE_PATH


async def init_db():
    """Initialize database and create tables."""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT DEFAULT '',
                full_name TEXT DEFAULT '',
                rank TEXT DEFAULT 'BUYER',
                balance INTEGER DEFAULT 0,
                language TEXT DEFAULT 'vi',
                joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                emoji TEXT DEFAULT '📁',
                is_active INTEGER DEFAULT 1,
                sort_order INTEGER DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                description TEXT DEFAULT '',
                price INTEGER NOT NULL,
                is_active INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (category_id) REFERENCES categories(id)
            );

            CREATE TABLE IF NOT EXISTS stock_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id INTEGER NOT NULL,
                code TEXT NOT NULL,
                is_sold INTEGER DEFAULT 0,
                sold_to INTEGER,
                sold_at TIMESTAMP,
                FOREIGN KEY (product_id) REFERENCES products(id)
            );

            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                type TEXT NOT NULL,
                amount INTEGER NOT NULL,
                product_id INTEGER,
                quantity INTEGER DEFAULT 1,
                description TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            );

            CREATE TABLE IF NOT EXISTS pending_orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_code TEXT UNIQUE NOT NULL,
                user_id INTEGER NOT NULL,
                product_id INTEGER NOT NULL,
                quantity INTEGER NOT NULL,
                total_amount INTEGER NOT NULL,
                status TEXT DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                confirmed_at TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(user_id),
                FOREIGN KEY (product_id) REFERENCES products(id)
            );
        """)
        await db.commit()


# ─── User Functions ───────────────────────────────────────────

async def get_or_create_user(user_id: int, username: str = "", full_name: str = "") -> dict:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        row = await cursor.fetchone()
        if row:
            if username or full_name:
                await db.execute(
                    "UPDATE users SET username = ?, full_name = ? WHERE user_id = ?",
                    (username or row["username"], full_name or row["full_name"], user_id)
                )
                await db.commit()

            cursor = await db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
            row = await cursor.fetchone()
            return dict(row)
        else:
            await db.execute(
                "INSERT INTO users (user_id, username, full_name) VALUES (?, ?, ?)",
                (user_id, username, full_name)
            )
            await db.commit()
            cursor = await db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
            row = await cursor.fetchone()
            return dict(row)


async def get_user(user_id: int) -> dict | None:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        row = await cursor.fetchone()
        return dict(row) if row else None


async def update_user_balance(user_id: int, amount: int):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            "UPDATE users SET balance = balance + ? WHERE user_id = ?",
            (amount, user_id)
        )
        await db.commit()


async def update_user_language(user_id: int, lang: str):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            "UPDATE users SET language = ? WHERE user_id = ?",
            (lang, user_id)
        )
        await db.commit()


async def get_all_users() -> list[dict]:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM users ORDER BY joined_at DESC")
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


# ─── Category Functions ───────────────────────────────────────

async def get_categories() -> list[dict]:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM categories WHERE is_active = 1 ORDER BY sort_order, id"
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def add_category(name: str, emoji: str = "📁") -> int:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        cursor = await db.execute(
            "INSERT INTO categories (name, emoji) VALUES (?, ?)", (name, emoji)
        )
        await db.commit()
        return cursor.lastrowid


# ─── Product Functions ────────────────────────────────────────

async def get_products_by_category(category_id: int) -> list[dict]:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            """SELECT p.*,
                      (SELECT COUNT(*) FROM stock_items si WHERE si.product_id = p.id AND si.is_sold = 0) as stock
               FROM products p
               WHERE p.category_id = ? AND p.is_active = 1
               ORDER BY p.id""",
            (category_id,)
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def get_product(product_id: int) -> dict | None:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            """SELECT p.*,
                      (SELECT COUNT(*) FROM stock_items si WHERE si.product_id = p.id AND si.is_sold = 0) as stock
               FROM products p WHERE p.id = ?""",
            (product_id,)
        )
        row = await cursor.fetchone()
        return dict(row) if row else None


async def get_all_products() -> list[dict]:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            """SELECT p.*, c.name as category_name,
                      (SELECT COUNT(*) FROM stock_items si WHERE si.product_id = p.id AND si.is_sold = 0) as stock
               FROM products p
               JOIN categories c ON p.category_id = c.id
               WHERE p.is_active = 1
               ORDER BY p.id"""
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def add_product(name: str, description: str, price: int, category_id: int) -> int:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        cursor = await db.execute(
            "INSERT INTO products (name, description, price, category_id) VALUES (?, ?, ?, ?)",
            (name, description, price, category_id)
        )
        await db.commit()
        return cursor.lastrowid


# ─── Stock Functions ──────────────────────────────────────────

async def add_stock_items(product_id: int, codes: list[str]) -> int:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        for code in codes:
            await db.execute(
                "INSERT INTO stock_items (product_id, code) VALUES (?, ?)",
                (product_id, code.strip())
            )
        await db.commit()
        return len(codes)


async def get_stock_items(product_id: int, sold: bool = False, limit: int = 50) -> list[dict]:
    """Get stock items for a product. sold=False means unsold only."""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM stock_items WHERE product_id = ? AND is_sold = ? ORDER BY id LIMIT ?",
            (product_id, int(sold), limit)
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def delete_unsold_stock(product_id: int) -> int:
    """Delete all unsold stock items for a product. Returns count deleted."""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        cursor = await db.execute(
            "DELETE FROM stock_items WHERE product_id = ? AND is_sold = 0",
            (product_id,)
        )
        await db.commit()
        return cursor.rowcount


async def delete_stock_item(item_id: int) -> bool:
    """Delete a single unsold stock item by ID."""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        cursor = await db.execute(
            "DELETE FROM stock_items WHERE id = ? AND is_sold = 0",
            (item_id,)
        )
        await db.commit()
        return cursor.rowcount > 0


async def buy_stock_items(product_id: int, quantity: int, user_id: int) -> list[str]:
    """Buy stock items. Returns list of codes or empty list if not enough stock."""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM stock_items WHERE product_id = ? AND is_sold = 0 LIMIT ?",
            (product_id, quantity)
        )
        items = await cursor.fetchall()
        if len(items) < quantity:
            return []

        codes = []
        for item in items:
            await db.execute(
                "UPDATE stock_items SET is_sold = 1, sold_to = ?, sold_at = CURRENT_TIMESTAMP WHERE id = ?",
                (user_id, item["id"])
            )
            codes.append(item["code"])
        await db.commit()
        return codes


# ─── Transaction Functions ────────────────────────────────────

async def add_transaction(
    user_id: int,
    tx_type: str,
    amount: int,
    product_id: int = None,
    quantity: int = 1,
    description: str = ""
):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            "INSERT INTO transactions (user_id, type, amount, product_id, quantity, description) VALUES (?, ?, ?, ?, ?, ?)",
            (user_id, tx_type, amount, product_id, quantity, description)
        )
        await db.commit()


async def get_user_transactions(user_id: int, limit: int = 20) -> list[dict]:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            """SELECT t.*, p.name as product_name
               FROM transactions t
               LEFT JOIN products p ON t.product_id = p.id
               WHERE t.user_id = ?
               ORDER BY t.created_at DESC LIMIT ?""",
            (user_id, limit)
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def get_user_order_count(user_id: int) -> int:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        cursor = await db.execute(
            "SELECT COUNT(*) FROM transactions WHERE user_id = ? AND type = 'purchase'",
            (user_id,)
        )
        row = await cursor.fetchone()
        return row[0]


# ─── Stats Functions ──────────────────────────────────────────

async def get_stats() -> dict:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        users = (await (await db.execute("SELECT COUNT(*) FROM users")).fetchone())[0]
        products_count = (await (await db.execute("SELECT COUNT(*) FROM products WHERE is_active=1")).fetchone())[0]
        orders = (await (await db.execute("SELECT COUNT(*) FROM transactions WHERE type='purchase'")).fetchone())[0]

        rev_row = await (
            await db.execute(
                "SELECT COALESCE(SUM(amount),0) FROM transactions WHERE type='purchase'"
            )
        ).fetchone()
        revenue = rev_row[0]

        stock_row = await (
            await db.execute(
                "SELECT COUNT(*) FROM stock_items WHERE is_sold = 0"
            )
        ).fetchone()
        total_stock = stock_row[0]

        return {
            "users": users,
            "products": products_count,
            "stock": total_stock,
            "orders": orders,
            "revenue": revenue,
        }


# ─── Pending Order Functions ──────────────────────────────────

async def create_pending_order(user_id: int, product_id: int, quantity: int, total_amount: int) -> dict:
    """Tạo đơn hàng chờ thanh toán. Trả về dict order."""
    order_code = f"DH{int(time.time())}{random.choice(string.ascii_uppercase)}{random.randint(10,99)}"

    async with aiosqlite.connect(DATABASE_PATH) as db:
        cursor = await db.execute(
            """INSERT INTO pending_orders (order_code, user_id, product_id, quantity, total_amount)
               VALUES (?, ?, ?, ?, ?)""",
            (order_code, user_id, product_id, quantity, total_amount)
        )
        await db.commit()
        order_id = cursor.lastrowid

        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM pending_orders WHERE id = ?", (order_id,))
        row = await cursor.fetchone()
        return dict(row)


async def get_pending_order(order_id: int = None, order_code: str = None) -> dict | None:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        if order_id is not None:
            cursor = await db.execute("SELECT * FROM pending_orders WHERE id = ?", (order_id,))
        elif order_code is not None:
            cursor = await db.execute("SELECT * FROM pending_orders WHERE order_code = ?", (order_code,))
        else:
            return None

        row = await cursor.fetchone()
        return dict(row) if row else None


async def confirm_order(order_id: int) -> dict | None:
    """Xác nhận đơn hàng đã thanh toán."""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            "UPDATE pending_orders SET status = 'confirmed', confirmed_at = CURRENT_TIMESTAMP WHERE id = ?",
            (order_id,)
        )
        await db.commit()

        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM pending_orders WHERE id = ?", (order_id,))
        row = await cursor.fetchone()
        return dict(row) if row else None


async def cancel_order(order_id: int):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            "UPDATE pending_orders SET status = 'cancelled' WHERE id = ?",
            (order_id,)
        )
        await db.commit()


async def get_pending_orders_by_user(user_id: int) -> list[dict]:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            """SELECT po.*, p.name as product_name
               FROM pending_orders po
               JOIN products p ON po.product_id = p.id
               WHERE po.user_id = ? AND po.status = 'pending'
               ORDER BY po.created_at DESC""",
            (user_id,)
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def get_all_pending_orders() -> list[dict]:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            """SELECT po.*, p.name as product_name, u.full_name, u.username
               FROM pending_orders po
               JOIN products p ON po.product_id = p.id
               JOIN users u ON po.user_id = u.user_id
               WHERE po.status = 'pending'
               ORDER BY po.created_at DESC"""
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def get_order_by_id(order_id: int) -> dict | None:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            """
            SELECT po.*, p.name AS product_name
            FROM pending_orders po
            LEFT JOIN products p ON po.product_id = p.id
            WHERE po.id = ?
            """,
            (order_id,)
        )
        row = await cursor.fetchone()
        return dict(row) if row else None


async def get_order_by_code(order_code: str) -> dict | None:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            """
            SELECT po.*, p.name AS product_name
            FROM pending_orders po
            LEFT JOIN products p ON po.product_id = p.id
            WHERE po.order_code = ?
            """,
            (order_code,)
        )
        row = await cursor.fetchone()
        return dict(row) if row else None


async def update_order_status(order_id: int, status: str) -> str:
    """
    Cập nhật trạng thái đơn hàng.
    Nếu status là 'confirmed' hoặc 'completed', thực hiện lấy mã từ kho.
    Trả về danh sách mã (nếu có) hoặc thông báo trạng thái.
    """
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        
        # 1. Lấy thông tin đơn hàng
        cursor = await db.execute("SELECT * FROM pending_orders WHERE id = ?", (order_id,))
        order = await cursor.fetchone()
        if not order:
            return "Đơn hàng không tồn tại"

        # 2. Cập nhật trạng thái
        if status in ["confirmed", "completed"]:
            await db.execute(
                "UPDATE pending_orders SET status = ?, confirmed_at = CURRENT_TIMESTAMP WHERE id = ?",
                (status, order_id)
            )
        else:
            await db.execute(
                "UPDATE pending_orders SET status = ? WHERE id = ?",
                (status, order_id)
            )
        await db.commit()

        # 3. Logic tự động lấy mã từ kho nếu thanh toán thành công
        if status in ["confirmed", "completed"] and order['status'] == 'pending':
            # Tìm mã trong kho
            cursor = await db.execute(
                "SELECT id, code FROM stock_items WHERE product_id = ? AND is_sold = 0 LIMIT ?",
                (order["product_id"], order["quantity"])
            )
            items = await cursor.fetchall()

            if len(items) < order["quantity"]:
                return "Lỗi: Không đủ hàng trong kho!"

            codes = []
            for item in items:
                await db.execute(
                    "UPDATE stock_items SET is_sold = 1, sold_to = ?, sold_at = CURRENT_TIMESTAMP WHERE id = ?",
                    (order["user_id"], item["id"])
                )
                codes.append(item["code"])
            
            # Ghi nhận giao dịch mua hàng
            await db.execute(
                "INSERT INTO transactions (user_id, type, amount, product_id, quantity, description) VALUES (?, ?, ?, ?, ?, ?)",
                (order["user_id"], "purchase", order["total_amount"], order["product_id"], order["quantity"], f"Mua đơn #{order_id}")
            )
            await db.commit()
            
            return "\n".join(codes)
        
        return f"Trạng thái đơn hàng cập nhật thành: {status}"