from datetime import timedelta, timezone
import os

STOCK_CONFIG = {
    "ADANIENSOL":   {"lot": 675,  "threshold": 30},
    "ADANIENT":     {"lot": 309,  "threshold": 30},
    "ADANIGREEN":   {"lot": 600,  "threshold": 30},
    "ADANIPORTS":   {"lot": 475,  "threshold": 30},
    "ADANIPOWER":   {"lot": 3550, "threshold": 30},
    "ASTRAL":       {"lot": 425,  "threshold": 30},
    "CANBK":        {"lot": 6750, "threshold": 30},
    "HINDALCO":     {"lot": 700,  "threshold": 30},
    "JSWSTEEL":     {"lot": 675,  "threshold": 30},
}

THRESHOLDS = {sym: cfg["threshold"] for sym, cfg in STOCK_CONFIG.items()}

# Bootstrap only. Once the spread_baseline table holds 10 recorded sessions the
# rolling average from the DB replaces these (see algo_engine/baseline.py).
# Values are the Breeze 9:20 AM Dec-vs-Jan averages over 30-Nov to 11-Dec-2026,
# the same rows as seed_spread_baseline.sql.
INITIAL_SPREADS = {
    "ADANIENSOL": 11.975,
    "ADANIENT": 17.79,
    "ADANIGREEN": 7.96,
    "ADANIPORTS": 12.93,
    "ADANIPOWER": 1.203,
    "ASTRAL": 9.3333,
    "CANBK": 0.924,
    "HINDALCO": 5.985,
    "JSWSTEEL": 9.7625,
}

BASELINE_WINDOW_SESSIONS = 10
CAPTURE_START = "09:20:00"
CAPTURE_END = "09:25:00"

STOCK_COUNT = len(STOCK_CONFIG)
TOTAL_TOKENS = STOCK_COUNT * 3

FRESHNESS_WINDOW_MS = 500
SPREAD_FRESHNESS_SECONDS = 60
SAMPLE_INTERVAL_SECONDS = 60

WARMUP_HOUR = 9
WARMUP_MINUTE = 21
CLOSE_HOUR = 15
CLOSE_MINUTE = 0

IST = timezone(timedelta(hours=5, minutes=30))

WS_URI = "ws://127.0.0.1:8765"

# ─── BID/ASK DISCORD WATCHER (algo_engine/book_watcher.py) ───────────────────
# Runs beside the LTP engine on the same ticks. Nothing here feeds the frontend.
BOOK_WATCH_START = "09:20:00"
BOOK_WATCH_END = "15:00:00"
BOOK_GATE_PCT = 0.5          # executable spread <= 0.5% of current-month future
BOOK_FRESH_MS = 5000         # packet-arrival age of each leg's book
BOOK_POLL_SECONDS = 1.0
BOOK_HEARTBEAT_SECONDS = 300

# Measured on this account: one webhook accepts ~5 requests per 2 s and a 429
# DROPS the message, so pacing plus a resend on the other webhook is mandatory.
DISCORD_MIN_SPACING_SEC = 0.40
DISCORD_HTTP_TIMEOUT_SEC = 2.0
DISCORD_MAX_ATTEMPTS = 3
DISCORD_POLL_SEC = 0.005
DISCORD_DRAIN_SEC = 5.0

DISCORD_WEBHOOKS = [u.strip() for u in os.environ.get("DISCORD_WEBHOOK_URLS", "").split(",") if u.strip()] or [
    "https://discord.com/api/webhooks/1574105926007398485/BrGJciw6IBwbiWKnusXoia2jBKfXC-d_YPdMezRXzkS_Rr6iufSDwP_bBT2fbm0HA6nP",
    "https://discord.com/api/webhooks/1574114417237299392/Sn7uS4fbtegH9ImWhm108e5B80Hrhq86bysKMU1ciSzZBqZIl38x0l1WyjWR7pqg58WJ",
]
