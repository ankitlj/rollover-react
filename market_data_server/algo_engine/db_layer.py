"""
PostgreSQL database layer for persistent storage of trading data.
Dual-write alongside JSON files — if DB fails, JSON still works.
"""

import os
import re
import logging
import threading
from datetime import datetime
from typing import Optional, Dict, List, Any

try:
    import psycopg2
    from psycopg2.extras import execute_values
    HAS_PSYCOPG2 = True
except ImportError:
    HAS_PSYCOPG2 = False
    psycopg2 = None
    execute_values = None

from .config import IST

log = logging.getLogger("db_layer")


class DatabaseLayer:
    """Handles PostgreSQL connection and operations. Safe to call even if DB is unavailable."""

    RETRY_SECONDS = 60

    def __init__(self):
        self._conn: Optional[Any] = None
        self._lock = threading.Lock()
        self._db_available = False
        self._last_health_check = 0.0
        self._health_interval = 900  # 15 minutes in seconds
        self._rows_written_today = 0
        self._write_errors = 0
        self._stop_retry = threading.Event()

        if not HAS_PSYCOPG2:
            log.warning("psycopg2 not installed — DB layer disabled, JSON-only mode")
            return

        database_url = os.environ.get("DATABASE_URL")
        if not database_url:
            log.warning("DATABASE_URL not set — DB layer disabled, JSON-only mode")
            return

        try:
            self._conn = psycopg2.connect(database_url, connect_timeout=10)
            self._conn.autocommit = True
            self._db_available = True
            self._create_tables()
            log.info("Database connected successfully")
        except Exception as e:
            log.error(f"Database connection failed: {e} — running in JSON-only mode")
            self._db_available = False

        threading.Thread(target=self._retry_loop, daemon=True, name="db-retry").start()

    def _retry_loop(self):
        """A dead connection at boot must not cost the whole session — keep trying."""
        while not self._stop_retry.wait(self.RETRY_SECONDS):
            if self._db_available:
                continue
            database_url = os.environ.get("DATABASE_URL")
            if not database_url:
                return
            try:
                conn = psycopg2.connect(database_url, connect_timeout=10)
                conn.autocommit = True
                self._conn = conn
                self._db_available = True
                self._create_tables()
                log.info("Database reconnected after outage — DB writes and baseline capture resumed")
            except Exception as e:
                log.warning("DB retry failed: %s — retrying in %ds", e, self.RETRY_SECONDS)

    def _create_tables(self):
        """Create tables if they don't exist. Called once on startup."""
        if not self._db_available:
            return

        create_statements = [
            """
            CREATE TABLE IF NOT EXISTS active_opportunities (
                id TEXT PRIMARY KEY,
                date DATE NOT NULL,
                sym TEXT NOT NULL,
                sector TEXT,
                lot INTEGER,
                initial_spread FLOAT,
                current_spread FLOAT,
                discount FLOAT,
                lots_available INTEGER,
                age_sec INTEGER,
                expiry_days INTEGER,
                last_updated TIMESTAMP,
                status TEXT,
                spread_at_signal FLOAT,
                executed BOOLEAN DEFAULT FALSE,
                created_at TIMESTAMP DEFAULT NOW()
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS expired_opportunities (
                id TEXT PRIMARY KEY,
                date DATE NOT NULL,
                sym TEXT NOT NULL,
                sector TEXT,
                lot INTEGER,
                initial_spread FLOAT,
                current_spread FLOAT,
                final_spread FLOAT,
                discount FLOAT,
                lots_available INTEGER,
                age_sec INTEGER,
                expiry_days INTEGER,
                last_updated TIMESTAMP,
                expired_at TIMESTAMP,
                status TEXT,
                created_at TIMESTAMP DEFAULT NOW()
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS daily_instruction_log (
                id TEXT PRIMARY KEY,
                date DATE NOT NULL,
                alert_id TEXT,
                sym TEXT NOT NULL,
                sector TEXT,
                lot_size INTEGER,
                price FLOAT,
                expiry TEXT,
                lots_held INTEGER,
                lots_instructed INTEGER,
                lots_filled INTEGER,
                lots_partial INTEGER,
                lots_not_filled INTEGER,
                pending_lots INTEGER,
                avg_fill_price FLOAT,
                final_spread FLOAT,
                dealer_remarks TEXT,
                confirm_status TEXT,
                estimated_spread FLOAT,
                estimated_saving FLOAT,
                confirmed_saving FLOAT,
                missed_saving FLOAT,
                last_updated TIMESTAMP,
                instruction_timestamp TIMESTAMP,
                finalised BOOLEAN DEFAULT FALSE,
                created_at TIMESTAMP DEFAULT NOW()
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS execution_details (
                id TEXT PRIMARY KEY,
                date DATE NOT NULL,
                alert_id TEXT,
                sym TEXT NOT NULL,
                sector TEXT,
                lot_size INTEGER,
                price FLOAT,
                expiry TEXT,
                lots_held INTEGER,
                lots_instructed INTEGER,
                lots_filled INTEGER,
                lots_partial INTEGER,
                lots_not_filled INTEGER,
                pending_lots INTEGER,
                avg_fill_price FLOAT,
                final_spread FLOAT,
                dealer_remarks TEXT,
                confirm_status TEXT,
                estimated_spread FLOAT,
                estimated_saving FLOAT,
                confirmed_saving FLOAT,
                missed_saving FLOAT,
                last_updated TIMESTAMP,
                instruction_timestamp TIMESTAMP,
                finalised BOOLEAN DEFAULT TRUE,
                created_at TIMESTAMP DEFAULT NOW()
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS correction_history (
                id TEXT PRIMARY KEY,
                date DATE NOT NULL,
                entry_id TEXT,
                stock TEXT NOT NULL,
                field_name TEXT NOT NULL,
                old_value TEXT,
                new_value TEXT,
                reason TEXT,
                timestamp TIMESTAMP DEFAULT NOW(),
                created_at TIMESTAMP DEFAULT NOW()
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS session_log (
                id SERIAL PRIMARY KEY,
                user_id TEXT NOT NULL,
                login_at TIMESTAMP NOT NULL,
                logout_at TIMESTAMP,
                duration_sec INTEGER,
                created_at TIMESTAMP DEFAULT NOW()
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS alert_events (
                id SERIAL PRIMARY KEY,
                date DATE NOT NULL,
                event TEXT NOT NULL,
                sym TEXT NOT NULL,
                discount FLOAT,
                spread FLOAT,
                initial_spread FLOAT,
                final_spread FLOAT,
                trigger_count INTEGER,
                current_fut_ltp FLOAT,
                next_fut_ltp FLOAT,
                event_timestamp TIMESTAMP NOT NULL,
                created_at TIMESTAMP DEFAULT NOW()
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS spread_baseline (
                stock TEXT NOT NULL,
                session_date DATE NOT NULL,
                spread FLOAT NOT NULL,
                current_fut_ltp FLOAT,
                next_fut_ltp FLOAT,
                source TEXT NOT NULL DEFAULT 'live',
                captured_at TIMESTAMP,
                created_at TIMESTAMP DEFAULT NOW(),
                PRIMARY KEY (stock, session_date)
            )
            """,
        ]

        try:
            with self._conn.cursor() as cur:
                for stmt in create_statements:
                    cur.execute(stmt)
            log.info("Database tables created/verified")
        except Exception as e:
            log.error(f"Failed to create tables: {e}")
            self._db_available = False

        if self._db_available:
            self._create_discord_alerts_table()

    def _create_discord_alerts_table(self):
        """Kept out of the shared statement list: a failure here must never take
        the live LTP tables' DB layer down with it."""
        try:
            with self._conn.cursor() as cur:
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS discord_alerts (
                        id SERIAL PRIMARY KEY,
                        date DATE NOT NULL,
                        stock TEXT NOT NULL,
                        fired_at TIMESTAMP NOT NULL,
                        near_bid FLOAT NOT NULL,
                        near_bid_qty INTEGER,
                        next_ask FLOAT NOT NULL,
                        next_ask_qty INTEGER,
                        near_ltp FLOAT,
                        exec_spread FLOAT NOT NULL,
                        pct_of_cmp FLOAT NOT NULL,
                        gate_pct FLOAT NOT NULL,
                        lot INTEGER,
                        near_expiry TEXT,
                        next_expiry TEXT,
                        expired_at TIMESTAMP,
                        signal_age_sec FLOAT,
                        created_at TIMESTAMP DEFAULT NOW()
                    )
                    """
                )
                cur.execute("ALTER TABLE discord_alerts ADD COLUMN IF NOT EXISTS expired_at TIMESTAMP")
                cur.execute("ALTER TABLE discord_alerts ADD COLUMN IF NOT EXISTS signal_age_sec FLOAT")
            log.info("discord_alerts table created/verified")
        except Exception as e:
            log.error(f"Failed to create discord_alerts table (LTP tables unaffected): {e}")

    @property
    def is_available(self) -> bool:
        return self._db_available

    def _reconnect_if_needed(self):
        """Reconnect if connection is lost."""
        if not self._db_available:
            return

        try:
            if self._conn is None or self._conn.closed:
                database_url = os.environ.get("DATABASE_URL")
                if database_url:
                    self._conn = psycopg2.connect(database_url, connect_timeout=10)
                    self._conn.autocommit = True
                    log.info("Database reconnected")
        except Exception as e:
            log.error(f"Database reconnect failed: {e}")
            self._db_available = False

    def save_table_data(self, table: str, content: Any):
        """Save data to both JSON (existing) and DB (new). Safe — if DB fails, JSON still works."""
        if not self._db_available:
            return

        self._reconnect_if_needed()
        if not self._db_available:
            return

        try:
            with self._lock:
                if self._save_to_db(table, content):
                    self._rows_written_today += 1
        except Exception as e:
            self._write_errors += 1
            log.error(f"DB write failed for {table}: {e}")

    def _save_to_db(self, table: str, content: Any) -> bool:
        """Internal: write to PostgreSQL. Frontend sends date-suffixed names (e.g. active_opportunities_20261026)."""
        if not isinstance(content, list) or not content:
            return False

        base_table = table
        today = datetime.now(IST).date()
        m = re.fullmatch(r"(.+)_(\d{8})", table)
        if m:
            base_table = m.group(1)
            try:
                today = datetime.strptime(m.group(2), "%Y%m%d").date()
            except ValueError:
                pass

        known_tables = {
            "active_opportunities", "expired_opportunities",
            "daily_instruction_log", "execution_details", "correction_history",
        }
        if base_table not in known_tables:
            log.debug(f"DB save skipped: unknown table {table}")
            return False

        with self._conn.cursor() as cur:
            if base_table == "active_opportunities":
                execute_values(
                    cur,
                    """
                    INSERT INTO active_opportunities
                    (id, date, sym, sector, lot, initial_spread, current_spread, discount,
                     lots_available, age_sec, expiry_days, last_updated, status, spread_at_signal, executed)
                    VALUES %s
                    ON CONFLICT (id) DO UPDATE SET
                        date = EXCLUDED.date,
                        current_spread = EXCLUDED.current_spread,
                        discount = EXCLUDED.discount,
                        lots_available = EXCLUDED.lots_available,
                        age_sec = EXCLUDED.age_sec,
                        last_updated = EXCLUDED.last_updated,
                        status = EXCLUDED.status
                    """,
                    [
                        (
                            row.get("id"), today, row.get("sym"), row.get("sector"),
                            row.get("lot"), row.get("initial"), row.get("current"),
                            row.get("discount"), row.get("lotsAvailable"),
                            row.get("ageSec"), row.get("expiryDays"),
                            row.get("lastUpdated"), row.get("status"),
                            row.get("spreadAtSignal"), row.get("executed", False)
                        )
                        for row in content
                    ],
                )
            elif base_table == "expired_opportunities":
                execute_values(
                    cur,
                    """
                    INSERT INTO expired_opportunities
                    (id, date, sym, sector, lot, initial_spread, current_spread, final_spread,
                     discount, lots_available, age_sec, expiry_days, last_updated, expired_at, status)
                    VALUES %s
                    ON CONFLICT (id) DO UPDATE SET
                        date = EXCLUDED.date,
                        final_spread = EXCLUDED.final_spread,
                        expired_at = EXCLUDED.expired_at,
                        status = EXCLUDED.status
                    """,
                    [
                        (
                            row.get("id"), today, row.get("sym"), row.get("sector"),
                            row.get("lot"), row.get("initial"), row.get("current"),
                            row.get("current"), row.get("discount"),
                            row.get("lotsAvailable"), row.get("ageSec"),
                            row.get("expiryDays"), row.get("lastUpdated"),
                            row.get("lastUpdated"), row.get("status", "Expired")
                        )
                        for row in content
                    ],
                )
            elif base_table == "daily_instruction_log":
                execute_values(
                    cur,
                    """
                    INSERT INTO daily_instruction_log
                    (id, date, alert_id, sym, sector, lot_size, price, expiry,
                     lots_held, lots_instructed, lots_filled, lots_partial, lots_not_filled,
                     pending_lots, avg_fill_price, final_spread, dealer_remarks, confirm_status,
                     estimated_spread, estimated_saving, confirmed_saving, missed_saving,
                     last_updated, instruction_timestamp, finalised)
                    VALUES %s
                    ON CONFLICT (id) DO UPDATE SET
                        lots_filled = EXCLUDED.lots_filled,
                        lots_partial = EXCLUDED.lots_partial,
                        lots_not_filled = EXCLUDED.lots_not_filled,
                        pending_lots = EXCLUDED.pending_lots,
                        avg_fill_price = EXCLUDED.avg_fill_price,
                        final_spread = EXCLUDED.final_spread,
                        dealer_remarks = EXCLUDED.dealer_remarks,
                        confirm_status = EXCLUDED.confirm_status,
                        confirmed_saving = EXCLUDED.confirmed_saving,
                        missed_saving = EXCLUDED.missed_saving,
                        last_updated = EXCLUDED.last_updated,
                        finalised = EXCLUDED.finalised
                    """,
                    [
                        (
                            row.get("id"), today, row.get("alertId"), row.get("sym"),
                            row.get("sector"), row.get("lotSize"), row.get("price"),
                            row.get("expiry"), row.get("lotsHeld"), row.get("lotsInstructed"),
                            row.get("lotsFilled"), row.get("lotsPartiallyFilled"),
                            row.get("lotsNotFilled"), row.get("pendingLots"),
                            row.get("avgFillPrice"), row.get("finalSpread"),
                            row.get("dealerRemarks"), row.get("confirmStatus"),
                            row.get("estimatedSpread"), row.get("estimatedSaving"),
                            row.get("confirmedSaving"), row.get("missedSaving"),
                            row.get("lastUpdated"), row.get("instructionTimestamp"),
                            row.get("finalised", False)
                        )
                        for row in content
                    ],
                )
            elif base_table == "execution_details":
                execute_values(
                    cur,
                    """
                    INSERT INTO execution_details
                    (id, date, alert_id, sym, sector, lot_size, price, expiry,
                     lots_held, lots_instructed, lots_filled, lots_partial, lots_not_filled,
                     pending_lots, avg_fill_price, final_spread, dealer_remarks, confirm_status,
                     estimated_spread, estimated_saving, confirmed_saving, missed_saving,
                     last_updated, instruction_timestamp, finalised)
                    VALUES %s
                    ON CONFLICT (id) DO UPDATE SET
                        lots_filled = EXCLUDED.lots_filled,
                        lots_partial = EXCLUDED.lots_partial,
                        lots_not_filled = EXCLUDED.lots_not_filled,
                        pending_lots = EXCLUDED.pending_lots,
                        avg_fill_price = EXCLUDED.avg_fill_price,
                        final_spread = EXCLUDED.final_spread,
                        dealer_remarks = EXCLUDED.dealer_remarks,
                        confirm_status = EXCLUDED.confirm_status,
                        confirmed_saving = EXCLUDED.confirmed_saving,
                        missed_saving = EXCLUDED.missed_saving,
                        last_updated = EXCLUDED.last_updated,
                        finalised = EXCLUDED.finalised
                    """,
                    [
                        (
                            row.get("id"), today, row.get("alertId"), row.get("sym"),
                            row.get("sector"), row.get("lotSize"), row.get("price"),
                            row.get("expiry"), row.get("lotsHeld"), row.get("lotsInstructed"),
                            row.get("lotsFilled"), row.get("lotsPartiallyFilled"),
                            row.get("lotsNotFilled"), row.get("pendingLots"),
                            row.get("avgFillPrice"), row.get("finalSpread"),
                            row.get("dealerRemarks"), row.get("confirmStatus"),
                            row.get("estimatedSpread"), row.get("estimatedSaving"),
                            row.get("confirmedSaving"), row.get("missedSaving"),
                            row.get("lastUpdated"), row.get("instructionTimestamp"),
                            True
                        )
                        for row in content
                    ],
                )
            elif base_table == "correction_history":
                execute_values(
                    cur,
                    """
                    INSERT INTO correction_history
                    (id, date, entry_id, stock, field_name, old_value, new_value, reason, timestamp)
                    VALUES %s
                    ON CONFLICT (id) DO NOTHING
                    """,
                    [
                        (
                            row.get("id"), today, row.get("entryId"), row.get("stock"),
                            row.get("field"), str(row.get("oldValue")),
                            str(row.get("newValue")), row.get("reason"),
                            row.get("timestamp")
                        )
                        for row in content
                    ],
                )
        return True

    def log_session_event(self, user_id: str, event: str, now_str: str, duration_sec=None):
        """Mirror a session event into DB. login=INSERT, logout=closes the open row (no duplicates)."""
        if not self._db_available:
            return
        self._reconnect_if_needed()
        if not self._db_available:
            return
        try:
            with self._lock:
                with self._conn.cursor() as cur:
                    if event == "login":
                        cur.execute(
                            "INSERT INTO session_log (user_id, login_at) VALUES (%s, %s)",
                            (user_id, now_str),
                        )
                    else:
                        cur.execute(
                            """
                            UPDATE session_log
                            SET logout_at = %s, duration_sec = %s
                            WHERE id = (
                                SELECT id FROM session_log
                                WHERE user_id = %s AND logout_at IS NULL
                                ORDER BY login_at DESC
                                LIMIT 1
                            )
                            """,
                            (now_str, duration_sec, user_id),
                        )
            self._rows_written_today += 1
        except Exception as e:
            self._write_errors += 1
            log.error(f"DB session log failed for {user_id}: {e}")

    def log_alert_event(self, event_type: str, sym: str, ts: str, discount=None,
                        spread=None, initial_spread=None, final_spread=None,
                        trigger_count=None, current_fut_ltp=None, next_fut_ltp=None):
        """Append one FIRED event or close the open EXPIRED event (1-row-per-episode)."""
        if not self._db_available:
            return
        self._reconnect_if_needed()
        if not self._db_available:
            return
        try:
            today = datetime.now(IST).date()
            with self._lock:
                with self._conn.cursor() as cur:
                    if event_type == "FIRED":
                        cur.execute(
                            """
                            INSERT INTO alert_events
                            (date, event, sym, discount, spread, initial_spread, final_spread,
                             trigger_count, current_fut_ltp, next_fut_ltp, event_timestamp)
                            VALUES (%s, 'FIRED', %s, %s, %s, %s, NULL, %s, %s, %s, %s)
                            """,
                            (today, sym, discount, spread, initial_spread,
                             trigger_count, current_fut_ltp, next_fut_ltp, ts),
                        )
                    else:  # EXPIRED — close the most recent open row for this stock
                        cur.execute(
                            """
                            UPDATE alert_events
                            SET final_spread = %s
                            WHERE id = (
                                SELECT id FROM alert_events
                                WHERE sym = %s AND final_spread IS NULL
                                ORDER BY event_timestamp DESC
                                LIMIT 1
                            )
                            """,
                            (final_spread, sym),
                        )
            self._rows_written_today += 1
        except Exception as e:
            self._write_errors += 1
            log.error(f"DB alert event failed for {sym}: {e}")

    def upsert_alert_active(self, record: dict):
        """Upsert into active_opportunities the moment an alert fires (server-side — no browser needed).
        id uses the frontend's ws-<SYM> convention so later frontend saves enrich the same row."""
        if not self._db_available:
            return
        self._reconnect_if_needed()
        if not self._db_available:
            return
        try:
            today = datetime.now(IST).date()
            sym = record.get("stock")
            with self._lock:
                with self._conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO active_opportunities
                        (id, date, sym, initial_spread, current_spread, discount,
                         age_sec, last_updated, status)
                        VALUES (%s, %s, %s, %s, %s, %s, 0, %s, 'Available')
                        ON CONFLICT (id) DO UPDATE SET
                            date = EXCLUDED.date,
                            current_spread = EXCLUDED.current_spread,
                            discount = EXCLUDED.discount,
                            last_updated = EXCLUDED.last_updated,
                            status = 'Available'
                        """,
                        (f"ws-{sym}", today, sym, record.get("initial_spread"),
                         record.get("spread"), record.get("discount_pct"),
                         record.get("timestamp")),
                    )
            self._rows_written_today += 1
        except Exception as e:
            self._write_errors += 1
            log.error(f"DB active alert upsert failed for {record.get('stock')}: {e}")

    def move_alert_to_expired(self, sym: str, final_spread: float, expired_at: str, orig: dict):
        """On expiry: remove from active_opportunities, upsert into expired_opportunities."""
        if not self._db_available:
            return
        self._reconnect_if_needed()
        if not self._db_available:
            return
        try:
            today = datetime.now(IST).date()
            with self._lock:
                with self._conn.cursor() as cur:
                    cur.execute("DELETE FROM active_opportunities WHERE id = %s", (f"ws-{sym}",))
                    cur.execute(
                        """
                        INSERT INTO expired_opportunities
                        (id, date, sym, initial_spread, current_spread, final_spread, discount,
                         age_sec, last_updated, expired_at, status)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, 0, %s, %s, 'Expired')
                        ON CONFLICT (id) DO UPDATE SET
                            date = EXCLUDED.date,
                            final_spread = EXCLUDED.final_spread,
                            expired_at = EXCLUDED.expired_at,
                            status = 'Expired'
                        """,
                        (f"ws-{sym}", today, sym, orig.get("initial_spread"),
                         final_spread, final_spread, orig.get("discount_pct"),
                         expired_at, expired_at),
                    )
            self._rows_written_today += 1
        except Exception as e:
            self._write_errors += 1
            log.error(f"DB expire move failed for {sym}: {e}")

    def record_baseline_session(self, stock: str, session_date, spread: float,
                                current_fut_ltp=None, next_fut_ltp=None,
                                source: str = "live", captured_at: str = None) -> bool:
        """Insert one 9:20 AM spread observation per stock per session.
        First writer wins — a duplicate (stock, session_date) is discarded, never overwritten."""
        if not self._db_available:
            return False
        self._reconnect_if_needed()
        if not self._db_available:
            return False
        try:
            with self._lock:
                with self._conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO spread_baseline
                        (stock, session_date, spread, current_fut_ltp, next_fut_ltp,
                         source, captured_at)
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                        ON CONFLICT (stock, session_date) DO NOTHING
                        """,
                        (stock, session_date, spread, current_fut_ltp, next_fut_ltp,
                         source, captured_at),
                    )
                    inserted = cur.rowcount == 1
            if inserted:
                with self._lock:
                    self._rows_written_today += 1
            return inserted
        except Exception as e:
            self._write_errors += 1
            log.error(f"DB baseline record failed for {stock} {session_date}: {e}")
            return False

    def record_discord_alert(self, row: dict) -> bool:
        """One row per bid/ask Discord alert. Duplicates are kept — each fire is an event.
        Returns False when the DB is unavailable (the alert still went to Discord)."""
        if not self._db_available:
            return False
        self._reconnect_if_needed()
        if not self._db_available:
            return False
        try:
            with self._lock:
                with self._conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO discord_alerts
                        (date, stock, fired_at, near_bid, near_bid_qty, next_ask, next_ask_qty,
                         near_ltp, exec_spread, pct_of_cmp, gate_pct, lot, near_expiry, next_expiry)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        """,
                        (row.get("date"), row.get("stock"), row.get("fired_at"),
                         row.get("near_bid"), row.get("near_bid_qty"), row.get("next_ask"),
                         row.get("next_ask_qty"), row.get("near_ltp"), row.get("exec_spread"),
                         row.get("pct_of_cmp"), row.get("gate_pct"), row.get("lot"),
                         row.get("near_expiry"), row.get("next_expiry")),
                    )
            with self._lock:
                self._rows_written_today += 1
            return True
        except Exception as e:
            self._write_errors += 1
            log.error(f"DB discord alert record failed for {row.get('stock')}: {e}")
            return False

    def mark_discord_alert_expired(self, stock: str, fired_at: str,
                                   expired_at: str, signal_age_sec: float) -> bool:
        """Stamp the matching fire row with its expiry. fired_at identifies the row,
        so a stock that fired twice in a session only updates its own row.
        expired_at IS NULL keeps a row that already expired from being rewritten."""
        if not self._db_available:
            return False
        self._reconnect_if_needed()
        if not self._db_available:
            return False
        try:
            with self._lock:
                with self._conn.cursor() as cur:
                    cur.execute(
                        """
                        UPDATE discord_alerts
                        SET expired_at = %s, signal_age_sec = %s
                        WHERE stock = %s AND fired_at = %s AND expired_at IS NULL
                        """,
                        (expired_at, signal_age_sec, stock, fired_at),
                    )
                    updated = cur.rowcount
            if updated == 0:
                log.warning("DB discord expiry matched no row for %s @ %s", stock, fired_at)
            return updated > 0
        except Exception as e:
            self._write_errors += 1
            log.error(f"DB discord alert expiry failed for {stock}: {e}")
            return False

    def load_baseline_rows(self, limit_per_stock: int = 10) -> Dict[str, List[Any]]:
        """Latest N recorded sessions per stock, newest first. Returns {} when DB is down."""
        if not self._db_available:
            return {}
        self._reconnect_if_needed()
        if not self._db_available:
            return {}
        try:
            with self._lock:
                with self._conn.cursor() as cur:
                    cur.execute(
                        """
                        SELECT stock, session_date, spread, source
                        FROM (
                            SELECT stock, session_date, spread, source,
                                   ROW_NUMBER() OVER (
                                       PARTITION BY stock ORDER BY session_date DESC
                                   ) AS rn
                            FROM spread_baseline
                        ) t
                        WHERE rn <= %s
                        ORDER BY stock, session_date DESC
                        """,
                        (limit_per_stock,),
                    )
                    rows = cur.fetchall()
            out: Dict[str, List[Any]] = {}
            for stock, session_date, spread, source in rows:
                out.setdefault(stock, []).append((session_date, spread, source))
            return out
        except Exception as e:
            self._write_errors += 1
            log.error(f"DB baseline load failed: {e}")
            return {}

    def log_db_health(self):
        """Log DB health status every 15 minutes. Call from main loop."""
        import time
        now = time.monotonic()
        if now - self._last_health_check < self._health_interval:
            return

        self._last_health_check = now

        if not self._db_available:
            log.warning("DB HEALTH: DISABLED — running in JSON-only mode")
            return

        try:
            self._reconnect_if_needed()
            if self._db_available:
                log.info(
                    f"DB HEALTH: OK — {self._rows_written_today} rows written today, "
                    f"{self._write_errors} errors"
                )
            else:
                log.warning("DB HEALTH: CONNECTION LOST — falling back to JSON-only")
        except Exception as e:
            log.error(f"DB HEALTH CHECK FAILED: {e}")

    def close(self):
        """Close database connection on shutdown."""
        self._stop_retry.set()
        if self._conn:
            try:
                self._conn.close()
                log.info("Database connection closed")
            except Exception:
                pass
