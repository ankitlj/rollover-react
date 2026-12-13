"""
Rolling spread baseline.

Replaces the static INITIAL_SPREADS constant with the mean of the last
BASELINE_WINDOW_SESSIONS recorded 9:20 AM spreads per stock, read from the
spread_baseline table. The session's own 9:20 print is part of that window, so
one value holds for the whole day. INITIAL_SPREADS stays as the bootstrap used
until the table has rows, and whenever PostgreSQL is unreachable.
"""

import logging
import threading
import time
from datetime import datetime, time as dtime
from typing import Dict, List, Optional

from .config import (
    STOCK_CONFIG, INITIAL_SPREADS, SPREAD_FRESHNESS_SECONDS,
    BASELINE_WINDOW_SESSIONS, CAPTURE_START, CAPTURE_END, IST,
)

log = logging.getLogger("algo_baseline")

TS_FORMAT = "%Y-%m-%d %H:%M:%S.%f"


def _parse_ts(value: str) -> Optional[datetime]:
    try:
        return datetime.strptime(value, TS_FORMAT).replace(tzinfo=IST)
    except (ValueError, TypeError, AttributeError):
        try:
            return datetime.strptime(value[:19], "%Y-%m-%d %H:%M:%S").replace(tzinfo=IST)
        except (ValueError, TypeError):
            return None


class BaselineProvider:
    """Per-stock baseline. Exposes .get(stock) so it can stand in for the seed dict."""

    REFRESH_SECONDS = 300

    def __init__(self, db, seeds: Optional[Dict[str, float]] = None,
                 window: int = BASELINE_WINDOW_SESSIONS):
        self._db = db
        self._seeds = dict(seeds if seeds is not None else INITIAL_SPREADS)
        self._window = window
        self._lock = threading.Lock()
        self._means: Dict[str, float] = {}
        self._detail: Dict[str, List] = {}
        self._last_refresh_mono = 0.0

        self.refresh(force=True)

    def refresh(self, force: bool = False) -> bool:
        now = time.monotonic()
        if not force and now - self._last_refresh_mono < self.REFRESH_SECONDS:
            return False

        rows: Dict[str, List] = {}
        if self._db is not None and getattr(self._db, "is_available", False):
            try:
                rows = self._db.load_baseline_rows(self._window) or {}
            except Exception:
                log.exception("baseline load failed — using bootstrap seeds")
                rows = {}

        usable: Dict[str, List] = {}
        means = {}
        for stock in STOCK_CONFIG:
            kept = [r for r in rows.get(stock, []) if r[1] is not None]
            if kept:
                usable[stock] = kept
                means[stock] = sum(r[1] for r in kept) / len(kept)

        with self._lock:
            self._means = means
            self._detail = usable
            self._last_refresh_mono = now

        from_db = len(means)
        log.info("Baseline refreshed: %d stocks from DB, %d on bootstrap seed (window=%d sessions)",
                 from_db, len(STOCK_CONFIG) - from_db, self._window)
        return True

    def get(self, stock: str) -> Optional[float]:
        with self._lock:
            means = dict(self._means)
            seeds = dict(self._seeds)
        if stock not in STOCK_CONFIG:
            return None
        if stock in means:
            return round(means[stock], 4)
        self.refresh()
        return seeds.get(stock)

    def source_of(self, stock: str) -> str:
        with self._lock:
            if stock in self._means:
                return "db(%d)" % len(self._detail.get(stock, []))
            return "seed"

    def status(self) -> Dict[str, Dict]:
        with self._lock:
            means = dict(self._means)
            detail = {k: list(v) for k, v in self._detail.items()}
            seeds = dict(self._seeds)
        out = {}
        for stock in STOCK_CONFIG:
            rows = detail.get(stock, [])
            out[stock] = {
                "baseline": round(means[stock], 4) if stock in means else seeds.get(stock),
                "from_db": stock in means,
                "sessions": len(rows),
                "last_session": rows[0][0].isoformat() if rows else None,
                "seed": seeds.get(stock),
            }
        return out


class BaselineCapturer:
    """
    Writes one 9:20 AM spread per stock per session.

    Runs on its own 1-second loop instead of reusing the orchestrator cycle:
    that cycle sleeps SAMPLE_INTERVAL_SECONDS *after* doing work, so its period
    drifts past 60s and a given wall-clock minute can be skipped entirely.
    """

    POLL_SECONDS = 1.0

    def __init__(self, db, spread, provider: Optional[BaselineProvider] = None):
        self._db = db
        self._spread = spread
        self._provider = provider
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        self._captured: Dict[object, set] = {}
        self._backwardated: Dict[object, set] = {}
        self._last_written: set = set()
        self._skips: Dict[str, str] = {}
        self._writes = 0
        self._attempts = 0

    def start(self):
        if self._thread is not None:
            return
        self._stop.clear()
        self._thread = threading.Thread(
            target=self._loop, daemon=True, name="baseline-capture")
        self._thread.start()
        log.info("Baseline capture armed for window %s-%s IST", CAPTURE_START, CAPTURE_END)

    def stop(self):
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=5)
            self._thread = None

    def _loop(self):
        while not self._stop.is_set():
            try:
                self._tick(datetime.now(IST))
            except Exception:
                log.exception("error in baseline capture tick")
            self._stop.wait(self.POLL_SECONDS)

    def _tick(self, now: datetime):
        if self._db is None or not getattr(self._db, "is_available", False):
            return
        if now.weekday() >= 5:
            return
        if not self.in_window(now):
            return
        today = now.date()
        with self._lock:
            done = set(self._captured.get(today, set()))
        pending = [s for s in STOCK_CONFIG if s not in done]
        if not pending:
            return
        written = self.capture_once(now, pending)
        if written:
            with self._lock:
                got = self._captured.setdefault(today, set())
                got.update(self._last_written)
            if self._provider is not None:
                self._provider.refresh(force=True)

    @staticmethod
    def in_window(now: datetime) -> bool:
        start = dtime.fromisoformat(CAPTURE_START)
        end = dtime.fromisoformat(CAPTURE_END)
        return start <= now.time() < end

    def holds(self, stock: str, now: datetime) -> bool:
        """
        True while this stock's alerts must wait for its own 9:20 row.

        Released at CAPTURE_END on the previous sessions' average, except for a
        stock seen in backwardation, which stays held for the whole session.
        Never holds when the DB is unreachable — a DB outage must not silence signals.
        """
        if self._db is None or not getattr(self._db, "is_available", False):
            return False
        if now.weekday() >= 5:
            return False

        day = now.date()
        with self._lock:
            if stock in self._captured.get(day, set()):
                return False
            latched = stock in self._backwardated.get(day, set())

        if now.time() >= dtime.fromisoformat(CAPTURE_END):
            return latched
        if now.time() < dtime.fromisoformat(CAPTURE_START):
            return False
        return True

    def reject_reason(self, snap, now: datetime) -> Optional[str]:
        if snap is None:
            return "no_snapshot"
        if not snap.is_contango or snap.spread <= 0:
            return "backwardation"
        ts = _parse_ts(snap.timestamp)
        if ts is None:
            return "bad_timestamp"
        age = (now - ts).total_seconds()
        if age < 0 or age > SPREAD_FRESHNESS_SECONDS:
            return "stale"
        return None

    def capture_once(self, now: datetime, stocks: Optional[List[str]] = None) -> int:
        """One pass over the still-uncaptured stocks. Returns rows written."""
        written = 0
        skips = {}
        got = set()
        for stock in (stocks if stocks is not None else list(STOCK_CONFIG)):
            snap = self._spread.get_snapshot(stock)
            reason = self.reject_reason(snap, now)
            if reason is not None:
                skips[stock] = reason
                if reason == "backwardation":
                    with self._lock:
                        self._backwardated.setdefault(now.date(), set()).add(stock)
                continue
            with self._lock:
                self._attempts += 1
            ok = self._db.record_baseline_session(
                stock=stock,
                session_date=now.date(),
                spread=round(snap.spread, 4),
                current_fut_ltp=snap.current_fut_ltp,
                next_fut_ltp=snap.next_fut_ltp,
                source="live",
                captured_at=snap.timestamp,
            )
            if ok:
                written += 1
                got.add(stock)
                with self._lock:
                    self._backwardated.get(now.date(), set()).discard(stock)
                log.info("BASELINE CAPTURED | %s | spread=%.2f | %s / %s",
                         stock, snap.spread, snap.current_fut_ltp, snap.next_fut_ltp)
            else:
                skips[stock] = "write_failed_or_duplicate"

        if skips:
            log.warning("Baseline capture skipped %d stock(s): %s",
                        len(skips), ", ".join("%s=%s" % kv for kv in sorted(skips.items())))
        with self._lock:
            self._skips = skips
            self._writes += written
            self._last_written = got
        log.info("Baseline capture pass: %d written, %d skipped", written, len(skips))
        return written

    def status(self) -> Dict:
        with self._lock:
            today = datetime.now(IST).date()
            return {
                "captured_today": sorted(self._captured.get(today, set())),
                "sessions_recorded": {d.isoformat(): len(v) for d, v in self._captured.items()},
                "writes": self._writes,
                "attempts": self._attempts,
                "last_pass_skips": dict(self._skips),
            }
