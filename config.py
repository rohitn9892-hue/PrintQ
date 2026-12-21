"""
All the settings for PrintQ live here.
Change these values to match YOUR xerox shop (ask the shopkeeper!).
Anything secret (passwords, UPI ID) can also be set as environment variables.
"""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# --- Flask / database -------------------------------------------------------
SECRET_KEY = os.environ.get("PRINTQ_SECRET_KEY", "change-me-to-something-random")

# Default: a SQLite file (works with zero setup).
# To use MySQL, set DATABASE_URL like:
#   mysql+pymysql://root:yourpassword@localhost/printq
SQLALCHEMY_DATABASE_URI = os.environ.get(
    "DATABASE_URL", "sqlite:///" + os.path.join(BASE_DIR, "printq.db")
)

UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
MAX_CONTENT_LENGTH = 20 * 1024 * 1024  # 20 MB max per upload

# --- Shop details -----------------------------------------------------------
SHOP_NAME = os.environ.get("PRINTQ_SHOP_NAME", "Campus Xerox")
SHOP_UPI_ID = os.environ.get("PRINTQ_UPI_ID", "shopkeeper@upi")  # the shop's real UPI ID
SHOP_PASSWORD = os.environ.get("PRINTQ_SHOP_PASSWORD", "shop123")  # dashboard login

# --- Prices (in rupees) -----------------------------------------------------
PRICE_PER_PAGE = {
    "bw": 2.0,      # black & white, per page
    "color": 10.0,  # colour, per page
}
# Double-sided printing uses half the paper, so many shops charge a bit less.
DOUBLE_SIDED_MULTIPLIER = 0.8

BINDING_PRICES = {
    "none": 0,
    "staple": 2,
    "spiral": 30,
}

# Other things the shop does at the counter. These are only SHOWN on the
# price menu (students can't order them online yet). Add or remove freely.
# Format: (item, price in rupees, unit)
EXTRA_SERVICES = [
    ("Photocopy (B/W)", 1, "per page"),
    ("Scan to PDF", 5, "per page"),
    ("Lamination (A4)", 20, "per sheet"),
    ("Lamination (ID card)", 10, "per card"),
    ("Passport photos", 50, "set of 8"),
    ("Hard binding (project report)", 150, "per copy"),
]
