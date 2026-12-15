import os
import sqlite3
from datetime import date

from werkzeug.security import generate_password_hash

CATEGORIES = ["Food", "Transport", "Bills", "Health", "Entertainment", "Shopping", "Other"]

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "expense_tracker.db")


def get_db():
    """Return a SQLite connection with dict-like rows and foreign keys enforced."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Create all tables if they do not already exist."""
    conn = get_db()
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                name          TEXT NOT NULL,
                email         TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at    TEXT NOT NULL DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS expenses (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER NOT NULL,
                amount      REAL NOT NULL,
                category    TEXT NOT NULL,
                date        TEXT NOT NULL,
                description TEXT,
                created_at  TEXT NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY (user_id) REFERENCES users(id)
            );
            """
        )
        conn.commit()
    finally:
        conn.close()


def get_user_by_id(user_id):
    """Return the user row (id, name, email, created_at) or None."""
    conn = get_db()
    try:
        return conn.execute(
            "SELECT id, name, email, created_at FROM users WHERE id = ?", (user_id,)
        ).fetchone()
    finally:
        conn.close()


def _date_clause(start, end):
    """Return (sql_fragment, params) bounding `date` inclusively. Values are always bound."""
    sql, params = "", []
    if start:
        sql += " AND date >= ?"
        params.append(start)
    if end:
        sql += " AND date <= ?"
        params.append(end)
    return sql, params


def get_user_expenses(user_id, limit=None, start=None, end=None):
    """Return a user's expenses, newest first. Optionally capped at `limit` rows
    and bounded inclusively by ISO dates `start` / `end`."""
    clause, clause_params = _date_clause(start, end)
    sql = (
        "SELECT id, amount, category, date, description FROM expenses "
        "WHERE user_id = ?" + clause + " ORDER BY date DESC, id DESC"
    )
    params = [user_id] + clause_params
    if limit is not None:
        sql += " LIMIT ?"
        params.append(limit)
    conn = get_db()
    try:
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()


def get_user_stats(user_id, start=None, end=None):
    """Return total_spent, transaction_count and top_category (None if no expenses),
    optionally restricted to the inclusive date range `start`..`end`."""
    clause, clause_params = _date_clause(start, end)
    params = [user_id] + clause_params
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT COALESCE(SUM(amount), 0) AS total_spent, COUNT(*) AS transaction_count "
            "FROM expenses WHERE user_id = ?" + clause,
            params,
        ).fetchone()
        top = conn.execute(
            "SELECT category FROM expenses WHERE user_id = ?" + clause +
            " GROUP BY category ORDER BY SUM(amount) DESC, category LIMIT 1",
            params,
        ).fetchone()
        return {
            "total_spent": float(row["total_spent"]),
            "transaction_count": row["transaction_count"],
            "top_category": top["category"] if top else None,
        }
    finally:
        conn.close()


def get_category_breakdown(user_id, start=None, end=None):
    """Return [{'category', 'total'}] for a user, highest total first,
    optionally restricted to the inclusive date range `start`..`end`."""
    clause, clause_params = _date_clause(start, end)
    conn = get_db()
    try:
        rows = conn.execute(
            "SELECT category, SUM(amount) AS total FROM expenses WHERE user_id = ?" + clause +
            " GROUP BY category ORDER BY total DESC, category",
            [user_id] + clause_params,
        ).fetchall()
        return [{"category": r["category"], "total": float(r["total"])} for r in rows]
    finally:
        conn.close()


def seed_db():
    """Insert sample development data. Does nothing if users already exist."""
    conn = get_db()
    try:
        if conn.execute("SELECT 1 FROM users LIMIT 1").fetchone():
            return

        cur = conn.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            ("Demo User", "demo@spendly.com", generate_password_hash("demo123")),
        )
        user_id = cur.lastrowid

        # Spread across the current month, never later than today.
        today = date.today()
        samples = [
            (12.50, "Food", 1, "Lunch"),
            (45.00, "Transport", 2, "Monthly bus pass"),
            (120.00, "Bills", 3, "Electricity"),
            (30.00, "Health", 5, "Pharmacy"),
            (15.00, "Entertainment", 7, "Movie ticket"),
            (89.99, "Shopping", 9, "Headphones"),
            (10.00, "Other", 11, "Miscellaneous"),
            (32.40, "Food", 13, "Groceries"),
        ]
        expenses = [
            (user_id, amount, category, today.replace(day=min(day, today.day)).isoformat(), desc)
            for amount, category, day, desc in samples
        ]
        conn.executemany(
            "INSERT INTO expenses (user_id, amount, category, date, description) "
            "VALUES (?, ?, ?, ?, ?)",
            expenses,
        )
        conn.commit()
    finally:
        conn.close()
