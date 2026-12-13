from datetime import timedelta, timezone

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
