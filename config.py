import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
ADMIN_IDS = [int(x.strip()) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip()]
DATABASE_PATH = os.getenv("DATABASE_PATH", "shop_bot.db")
SUPPORT_USERNAME = os.getenv("SUPPORT_USERNAME", "@support")

# Bank config for VietQR
BANK_ID = os.getenv("BANK_ID", "MB")        # Mã ngân hàng (MB, VCB, TCB, ACB, TPB, ...)
BANK_ACCOUNT = os.getenv("BANK_ACCOUNT", "")  # Số tài khoản
BANK_NAME = os.getenv("BANK_NAME", "")        # Tên chủ tài khoản
WEBHOOK_PORT = int(os.getenv("WEBHOOK_PORT", "8080"))