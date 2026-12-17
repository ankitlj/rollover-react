"""
Bid/ask rollover watcher — Discord-only, runs beside the LTP engine.

The rollover is sell-the-current-month / buy-the-next-month, so the price that
can actually be transacted is the current month's top bid against the next
month's top ask. This module watches that executable spread on the same ticks
the LTP engine already receives and posts to Discord when it compresses to
BOOK_GATE_PCT of the current-month future price or less.

Nothing here touches the frontend, the LTP discount logic, or its DB writes.
"""

import json
import logging
import queue
import threading
import time
import urllib.error
import urllib.request
from collections import Counter
from datetime import datetime

from .config import (
    IST, STOCK_CONFIG,
    BOOK_WATCH_START, BOOK_WATCH_END, BOOK_GATE_PCT, BOOK_FRESH_MS,
    BOOK_POLL_SECONDS, BOOK_HEARTBEAT_SECONDS,
    DISCORD_WEBHOOKS, DISCORD_MIN_SPACING_SEC, DISCORD_HTTP_TIMEOUT_SEC,
    DISCORD_MAX_ATTEMPTS, DISCORD_POLL_SEC, DISCORD_DRAIN_SEC,
)

log = logging.getLogger("book_watcher")


def _hhmmss(text):
    try:
        h, m, s = (int(p) for p in text.split(":"))
        return h * 3600 + m * 60 + s
    except Exception:
        return 0


def _db_ts(dt):
    """Postgres TIMESTAMP with millisecond precision."""
    return dt.strftime("%Y-%m-%d %H:%M:%S.") + f"{dt.microsecond // 1000:03d}"


def _fmt_ts(dt):
    """Discord display: 18-Dec-2026 09:42:31.482 IST"""
    return dt.strftime("%d-%b-%Y %H:%M:%S.") + f"{dt.microsecond // 1000:03d} IST"


def _fmt_age(seconds):
    """Signal age: 4m 12.836s, or 1h 04m 12.836s past an hour."""
    try:
        s = max(0.0, float(seconds))
    except (TypeError, ValueError):
        return "n/a"
    h = int(s // 3600)
    m = int((s % 3600) // 60)
    rest = s - h * 3600 - m * 60
    if h:
        return f"{h}h {m:02d}m {rest:06.3f}s"
    return f"{m}m {rest:06.3f}s"


class BookWatcher:

    def __init__(self, bridge, db=None):
        self._bridge = bridge
        self._db = db
        self._gate_pct = BOOK_GATE_PCT

        self._stop = threading.Event()
        self._jobs = queue.Queue()
        self._lock = threading.Lock()
        self._next_free = [0.0] * len(DISCORD_WEBHOOKS)
        self._stats = Counter()

        self._open = {}
        self._day = None
        self._tightest = {}
        self._samples = 0
        self._last_heartbeat = 0.0
        self._threads = []

    # ─── LIFECYCLE ───────────────────────────────────────

    def start(self):
        self._stop.clear()
        watch = threading.Thread(target=self._watch_loop, daemon=True, name="book-watch")
        send = threading.Thread(target=self._send_loop, daemon=True, name="discord-send")
        self._threads = [watch, send]
        watch.start()
        send.start()
        cap = len(DISCORD_WEBHOOKS) * (2.0 / DISCORD_MIN_SPACING_SEC)
        log.info("BOOK WATCHER | start=%s end=%s | gate=%.2f%% of CMP | fresh=%dms | "
                 "poll=%.1fs | webhooks=%d (%.0f msg/2s)",
                 BOOK_WATCH_START, BOOK_WATCH_END, self._gate_pct, BOOK_FRESH_MS,
                 BOOK_POLL_SECONDS, len(DISCORD_WEBHOOKS), cap)
        if not DISCORD_WEBHOOKS:
            log.warning("BOOK WATCHER | no Discord webhooks configured — logging + DB only")

    def stop(self):
        self._stop.set()
        deadline = time.monotonic() + DISCORD_DRAIN_SEC
        while time.monotonic() < deadline and not self._jobs.empty():
            time.sleep(0.1)
        for t in self._threads:
            t.join(timeout=2)
        self._heartbeat(force=True)
        log.info("BOOK WATCHER STOPPED | fires=%d sent=%d dropped=%d errors=%d",
                 self._stats["fire"], self._stats["sent"], self._stats["dropped"],
                 self._stats["enqueue_error"] + self._stats["send_error"] + self._stats["poll_error"])

    # ─── WATCH LOOP ──────────────────────────────────────

    def _watch_loop(self):
        while not self._stop.is_set():
            self._stop.wait(BOOK_POLL_SECONDS)
            if self._stop.is_set():
                break
            try:
                self._poll_once()
            except Exception:
                self._stats["poll_error"] += 1
                log.exception("watch cycle failed")

    def _poll_once(self):
        now = datetime.now(IST)
        if not self._in_window(now):
            self._drop_open_silently()
            return

        day = now.date()
        with self._lock:
            if self._day != day:
                self._day = day
                self._tightest = {}
                self._samples = 0
                dropped = len(self._open)
                self._open = {}
                log.info("BOOK WATCHER | new session %s — state cleared (%d open rows left unclosed)",
                         day, dropped)

        for stock in STOCK_CONFIG:
            self._check_stock(stock, now)

        self._heartbeat()

    def _in_window(self, now):
        secs = now.hour * 3600 + now.minute * 60 + now.second
        return _hhmmss(BOOK_WATCH_START) <= secs < _hhmmss(BOOK_WATCH_END)

    def _drop_open_silently(self):
        """15:00 close: an alert still inside the gate gets no Discord message and
        keeps expired_at NULL in the DB, which is how those cases stay countable."""
        with self._lock:
            n = len(self._open)
            if n:
                self._open = {}
                self._stats["open_at_close"] += n
                log.info("BOOK WATCHER | window closed — %d alert(s) still inside the gate, "
                         "dropped silently", n)

    def _check_stock(self, stock, now):
        tokens = self._bridge.get_tokens_for_stock(stock)
        cur_tok = tokens.get("current")
        nxt_tok = tokens.get("next")
        if cur_tok is None or nxt_tok is None:
            return self._skip(stock, "no_tokens")

        cur = self._bridge.get_tick(cur_tok)
        nxt = self._bridge.get_tick(nxt_tok)
        if cur is None or nxt is None:
            return self._skip(stock, "no_ticks")

        if cur.bid <= 0 or nxt.ask <= 0 or cur.ltp <= 0:
            return self._skip(stock, "no_book")

        age_cur = self._bridge.tick_age_ms(cur_tok) or 0.0
        age_nxt = self._bridge.tick_age_ms(nxt_tok) or 0.0
        if age_cur > BOOK_FRESH_MS or age_nxt > BOOK_FRESH_MS:
            return self._skip(stock, "stale")

        spread = round(nxt.ask - cur.bid, 2)
        pct = spread / cur.ltp * 100.0

        with self._lock:
            self._samples += 1
            prev = self._tightest.get(stock)
            if prev is None or pct < prev[0]:
                self._tightest[stock] = (pct, spread, cur.ltp)
            open_row = self._open.get(stock)

        if pct > self._gate_pct:
            if open_row is not None:
                with self._lock:
                    self._open.pop(stock, None)
                self._expire(open_row, now, spread, pct)
            return None

        if open_row is not None:
            self._stats["still_open"] += 1
            return None

        lot = STOCK_CONFIG[stock].get("lot")
        row = {
            "date": now.date(),
            "stock": stock,
            "fired_at": _db_ts(now),
            "fired_dt": now,
            "near_bid": cur.bid,
            "near_bid_qty": cur.bid_qty or lot or 0,
            "next_ask": nxt.ask,
            "next_ask_qty": nxt.ask_qty or lot or 0,
            "near_ltp": cur.ltp,
            "exec_spread": spread,
            "pct_of_cmp": round(pct, 3),
            "gate_pct": self._gate_pct,
            "lot": lot,
            "near_expiry": self._expiry_label("current"),
            "next_expiry": self._expiry_label("next"),
        }
        self._fire(row)
        return row

    def _skip(self, stock, reason):
        self._stats[reason] += 1
        log.debug("BOOK SKIP | %s | %s", stock, reason)
        return None

    def _expiry_label(self, month):
        try:
            return (self._bridge.expiries or {}).get(month) or ""
        except Exception:
            return ""

    # ─── FIRE / EXPIRE ───────────────────────────────────

    def _fire(self, row):
        self._stats["fire"] += 1
        with self._lock:
            self._open[row["stock"]] = row
        log.info("BOOK ALERT ACTIVE | %s | sell %s bid %.2f x %s | buy %s ask %.2f x %s | "
                 "spread %.2f = %.3f%% of CMP %.2f | gate %.2f%%",
                 row["stock"], row["near_expiry"], row["near_bid"], row["near_bid_qty"],
                 row["next_expiry"], row["next_ask"], row["next_ask_qty"],
                 row["exec_spread"], row["pct_of_cmp"], row["near_ltp"], row["gate_pct"])
        self._record_db(row)
        self._enqueue(self._message_open(row), row["stock"], "active")

    def _expire(self, row, now, spread, pct):
        age = (now - row["fired_dt"]).total_seconds()
        if age < 0:
            age = 0.0
        row["expired_at"] = _db_ts(now)
        row["expired_dt"] = now
        row["signal_age_sec"] = round(age, 3)
        self._stats["expire"] += 1
        log.info("BOOK ALERT EXPIRED | %s | spread %.2f = %.3f%% back above gate %.2f%% | "
                 "held %s | fire->expire %.3fs",
                 row["stock"], spread, pct, self._gate_pct, _fmt_age(age), age)
        self._mark_db_expired(row)
        self._enqueue(self._message_expired(row), row["stock"], "expired")

    def _enqueue(self, text, stock, kind):
        try:
            self._jobs.put({"text": text, "tag": stock, "kind": kind,
                            "queued_mono": time.monotonic()})
        except Exception as exc:
            self._stats["enqueue_error"] += 1
            log.error("Discord enqueue failed for %s (%s): %s", stock, kind, exc)

    def _message_open(self, row):
        return (f"{row['stock']}\n"
                f"EXPIRY: {row['near_expiry']}\n"
                f"CURRENT SPREAD: {row['exec_spread']:.2f}\n"
                f"% SPREAD BETWEEN BOTH FUTURES: {row['pct_of_cmp']:.3f}%\n"
                f"STATUS: ACTIVE\n"
                f"TIMESTAMP: {_fmt_ts(row['fired_dt'])}")

    def _message_expired(self, row):
        return (f"{row['stock']}\n"
                f"EXPIRY: {row['near_expiry']}\n"
                f"STATUS: EXPIRED\n"
                f"EXPIRED AT: {_fmt_ts(row['expired_dt'])}\n"
                f"SIGNAL AGE: {_fmt_age(row['signal_age_sec'])}")

    def _record_db(self, row):
        if self._db is None:
            return
        try:
            self._db.record_discord_alert(row)
        except Exception as exc:
            self._stats["db_error"] += 1
            log.error("Discord alert DB write failed for %s: %s", row["stock"], exc)

    def _mark_db_expired(self, row):
        if self._db is None:
            return
        try:
            self._db.mark_discord_alert_expired(row["stock"], row["fired_at"],
                                                row["expired_at"], row["signal_age_sec"])
        except Exception as exc:
            self._stats["db_error"] += 1
            log.error("Discord alert expiry DB update failed for %s: %s", row["stock"], exc)

    # ─── DISCORD SENDER ──────────────────────────────────

    def _send_loop(self):
        while True:
            try:
                job = self._jobs.get_nowait()
            except queue.Empty:
                if self._stop.is_set():
                    return
                time.sleep(DISCORD_POLL_SEC)
                continue
            try:
                self._deliver(job)
            except Exception as exc:
                self._stats["send_error"] += 1
                log.error("Discord worker error for %s: %s", job.get("tag"), exc)
            finally:
                self._jobs.task_done()

    def _pick(self):
        with self._lock:
            now = time.monotonic()
            idx = min(range(len(self._next_free)), key=lambda i: self._next_free[i])
            return idx, max(now, self._next_free[idx])

    def _reserve(self, idx, next_free):
        with self._lock:
            self._next_free[idx] = next_free

    def _post(self, url, content):
        """One webhook POST. Returns (http_code, retry_after_sec); code 0 = no answer."""
        body = json.dumps({"content": content}).encode("utf-8")
        req = urllib.request.Request(
            f"{url}?wait=true", data=body, method="POST",
            headers={"Content-Type": "application/json",
                     "User-Agent": "rollover-book-alerts"})
        try:
            with urllib.request.urlopen(req, timeout=DISCORD_HTTP_TIMEOUT_SEC) as resp:
                return resp.status, 0.0
        except urllib.error.HTTPError as exc:
            retry_after = 0.0
            try:
                retry_after = float(json.loads(
                    exc.read().decode("utf-8", "replace")).get("retry_after") or 0)
            except Exception:
                pass
            return exc.code, retry_after
        except Exception:
            return 0, 0.0

    def _deliver(self, job):
        if not DISCORD_WEBHOOKS:
            self._stats["no_webhook"] += 1
            return False
        for attempt in range(1, DISCORD_MAX_ATTEMPTS + 1):
            idx, when = self._pick()
            delay = when - time.monotonic()
            if delay > 0:
                time.sleep(delay)
            if self._stop.is_set():
                return False
            sent_at = time.monotonic()
            try:
                code, retry_after = self._post(DISCORD_WEBHOOKS[idx], job["text"])
            except Exception as exc:
                code, retry_after = 0, 0.0
                log.debug("Discord POST raised %s", exc)
            if code in (200, 204):
                self._reserve(idx, sent_at + DISCORD_MIN_SPACING_SEC)
                self._stats["sent"] += 1
                log.info("DISCORD OK | %s | wh=%d try=%d | %dms",
                         job["tag"], idx + 1, attempt,
                         int((sent_at - job["queued_mono"]) * 1000))
                return True
            self._reserve(idx, time.monotonic() + max(retry_after, DISCORD_MIN_SPACING_SEC))
            log.warning("DISCORD RETRY | %s | wh=%d try=%d code=%s retry_after=%s",
                        job["tag"], idx + 1, attempt, code, retry_after)
        self._stats["dropped"] += 1
        log.error("DISCORD DROPPED after %d tries | %s | %s",
                  DISCORD_MAX_ATTEMPTS, job["tag"], job["text"].replace("\n", " | "))
        return False

    # ─── HEARTBEAT ───────────────────────────────────────

    def _heartbeat(self, force=False):
        now = time.monotonic()
        if not force and now - self._last_heartbeat < BOOK_HEARTBEAT_SECONDS:
            return
        self._last_heartbeat = now
        with self._lock:
            tight = sorted(self._tightest.items(), key=lambda kv: kv[1][0])[:3]
        log.info("BOOK HEARTBEAT | samples=%d fires=%d sent=%d dropped=%d | "
                 "tightest: %s | bridge_ticks=%d connected=%s",
                 self._samples, self._stats["fire"], self._stats["sent"],
                 self._stats["dropped"],
                 ", ".join(f"{s} {v[0]:.3f}%" for s, v in tight) or "none",
                 self._bridge.tick_count, self._bridge.connected)
