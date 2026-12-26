"""Access to the SQLite database."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, email TEXT, password TEXT,
    is_admin INTEGER, reset_code TEXT);
CREATE TABLE IF NOT EXISTS sessions (token TEXT PRIMARY KEY, user_id INTEGER, expires_at REAL);
CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY, name TEXT, price REAL,
    capacity INTEGER, sold INTEGER DEFAULT 0, sale_closes TEXT, starts_at TEXT);
CREATE TABLE IF NOT EXISTS promos (code TEXT PRIMARY KEY, percent REAL, max_uses INTEGER,
    uses INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY, user_id INTEGER, event_id INTEGER,
    quantity INTEGER, total REAL, status TEXT, payment_id TEXT, created_at TEXT);
"""

_connection = None


def connect(path="shop.db"):
    global _connection
    _connection = sqlite3.connect(path, check_same_thread=False)
    _connection.row_factory = sqlite3.Row
    _connection.executescript(SCHEMA)
    return _connection


def execute(sql, args=()):
    cursor = _connection.execute(sql, args)
    _connection.commit()
    return cursor.lastrowid


def one(sql, args=()):
    row = _connection.execute(sql, args).fetchone()
    return dict(row) if row else None


def many(sql, args=()):
    return [dict(r) for r in _connection.execute(sql, args).fetchall()]


def search_events(text, order_by="starts_at"):
    return many(f"SELECT * FROM events WHERE name LIKE ? ORDER BY {order_by}", (f"%{text}%",))
