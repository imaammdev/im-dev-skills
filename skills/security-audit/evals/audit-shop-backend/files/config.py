import os

DATABASE = os.environ.get("DATABASE", "shop.db")
SECRET_KEY = os.environ.get("SECRET_KEY", "dev")
MIDTRANS_SERVER_KEY = os.environ.get("MIDTRANS_SERVER_KEY", "SB-Mid-server-q8ZbV3nK1tLx0pWm7RcY2hAe")
INVOICE_DIR = os.path.join(os.path.dirname(__file__), "invoices")
