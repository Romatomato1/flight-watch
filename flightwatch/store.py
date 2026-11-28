"""SQLite price history + alert de-duplication."""
from __future__ import annotations

import sqlite3
import statistics
import time

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS obs (ts INTEGER, dest TEXT, price INTEGER, depart TEXT, ret TEXT,
                                airline TEXT, stops INTEGER, link TEXT);
CREATE INDEX IF NOT EXISTS obs_dest ON obs(dest, ts);
CREATE TABLE IF NOT EXISTS alerts (dest TEXT PRIMARY KEY, price INTEGER, ts INTEGER);
CREATE TABLE IF NOT EXISTS runs (ts INTEGER, n_fares INTEGER, n_deals INTEGER, error TEXT);
"""


def connect(demo: bool = False) -> sqlite3.Connection:
    config.HOME.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(config.HOME / ("history-demo.db" if demo else "history.db"))
    db.row_factory = sqlite3.Row
    db.executescript(SCHEMA)
    return db


def record(db, fares: list[dict]) -> None:
    now = int(time.time())
    db.executemany("INSERT INTO obs VALUES (?,?,?,?,?,?,?,?)",
                   [(now, f["dest"], f["price"], f["depart"], f["return"], f["airline"], f["stops"], f["link"])
                    for f in fares])
    db.commit()


def recent_median(db, dest: str, days: int = 60, before: int | None = None) -> tuple[float | None, int]:
    before = before or int(time.time())
    rows = db.execute("SELECT price FROM obs WHERE dest=? AND ts>=? AND ts<?",
                      (dest, before - days * 86400, before)).fetchall()
    prices = [r["price"] for r in rows]
    return (statistics.median(prices) if prices else None, len(prices))


def history(db, dest: str, days: int = 90) -> list[dict]:
    rows = db.execute("SELECT ts, price, depart, ret, airline, stops FROM obs WHERE dest=? AND ts>=? ORDER BY ts",
                      (dest.upper(), int(time.time()) - days * 86400)).fetchall()
    return [dict(r) for r in rows]


def last_price(db, dest: str) -> int | None:
    row = db.execute("SELECT price FROM obs WHERE dest=? ORDER BY ts DESC LIMIT 1", (dest,)).fetchone()
    return row["price"] if row else None


def daily_lows(db, dest: str, days: int = 30) -> list[int]:
    rows = db.execute("SELECT date(ts,'unixepoch') d, MIN(price) p FROM obs WHERE dest=? AND ts>=? "
                      "GROUP BY d ORDER BY d", (dest, int(time.time()) - days * 86400)).fetchall()
    return [r["p"] for r in rows]


def last_alert(db, dest: str):
    return db.execute("SELECT price, ts FROM alerts WHERE dest=?", (dest,)).fetchone()


def mark_alerted(db, dest: str, price: int) -> None:
    db.execute("INSERT OR REPLACE INTO alerts VALUES (?,?,?)", (dest, price, int(time.time())))
    db.commit()


def log_run(db, n_fares: int, n_deals: int, error: str = "") -> None:
    db.execute("INSERT INTO runs VALUES (?,?,?,?)", (int(time.time()), n_fares, n_deals, error))
    db.commit()
