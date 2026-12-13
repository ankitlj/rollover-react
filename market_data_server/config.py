import os
from datetime import timedelta, timezone
from pathlib import Path

APP_ID = os.getenv("ARROW_APP_ID", "")
APP_SECRET = os.getenv("ARROW_APP_SECRET", "")
USER_ID = os.getenv("ARROW_USER_ID", "")
PASSWORD = os.getenv("ARROW_PASSWORD", "")
TOTP_SECRET = os.getenv("ARROW_TOTP_SECRET", "")

SERVER_HOST = "127.0.0.1"
SERVER_PORT = 8765

MARKET_OPEN_HOUR = 9
MARKET_OPEN_MINUTE = 20
MARKET_CLOSE_HOUR = 15
MARKET_CLOSE_MINUTE = 0

# Lot sizes verified against the Arrow instrument master on 2026-12-12
# for both legs of the active pair (29-Dec-2026 and 25-Jan-2027) - identical on each name.
STOCKS = [
    {"sym": "ADANIENSOL", "lot": 675},
    {"sym": "ADANIENT", "lot": 309},
    {"sym": "ADANIGREEN", "lot": 600},
    {"sym": "ADANIPORTS", "lot": 475},
    {"sym": "ADANIPOWER", "lot": 3550},
    {"sym": "ASTRAL", "lot": 425},
    {"sym": "CANBK", "lot": 6750},
    {"sym": "HINDALCO", "lot": 700},
    {"sym": "JSWSTEEL", "lot": 675},
]

STOCK_SYMBOLS = [s["sym"] for s in STOCKS]
STOCK_LOT_MAP = {s["sym"]: s["lot"] for s in STOCKS}

REPORT_DIR = Path(__file__).parent / "reports"
LOG_DIR = Path(__file__).parent / "logs"

TICK_BATCH_BROADCAST_MS = 50
RECONNECT_SETTLE_SECONDS = 6.0
RECOVERY_DELAY_SECONDS = 2.0

IST = timezone(timedelta(hours=5, minutes=30))
