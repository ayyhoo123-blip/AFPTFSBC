
import sqlite3
from config import DATABASE_NAME, STARTING_BALANCE


def connect():
    db = sqlite3.connect(DATABASE_NAME, timeout=15)
    db.row_factory = sqlite3.Row
    return db


def setup_database():
    with connect() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS wallets (
                user_id INTEGER PRIMARY KEY,
                balance INTEGER NOT NULL DEFAULT 100
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS company_bank (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                balance INTEGER NOT NULL DEFAULT 0
            )
        """)

        db.execute("""
            INSERT OR IGNORE INTO company_bank (id, balance)
            VALUES (1, 0)
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                actor_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                amount INTEGER NOT NULL,
                reason TEXT NOT NULL,
                transaction_type TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS cooldowns (
                user_id INTEGER NOT NULL,
                command TEXT NOT NULL,
                last_used REAL NOT NULL,
                PRIMARY KEY (user_id, command)
            )
        """)

        db.commit()


def ensure_wallet(db, user_id):
    db.execute(
        "INSERT OR IGNORE INTO wallets (user_id, balance) VALUES (?, ?)",
        (user_id, STARTING_BALANCE)
    )


def get_balance(user_id):
    with connect() as db:
        ensure_wallet(db, user_id)
        row = db.execute(
            "SELECT balance FROM wallets WHERE user_id = ?",
            (user_id,)
        ).fetchone()
        return row["balance"]


def get_bank_balance():
    with connect() as db:
        row = db.execute(
            "SELECT balance FROM company_bank WHERE id = 1"
        ).fetchone()
        return row["balance"]


def get_leaderboard(limit=10):
    with connect() as db:
        return db.execute("""
            SELECT user_id, balance FROM wallets
            ORDER BY balance DESC LIMIT ?
        """, (limit,)).fetchall()


def record_transaction(db, actor_id, user_id, amount, reason, kind):
    db.execute("""
        INSERT INTO transactions
        (actor_id, user_id, amount, reason, transaction_type)
        VALUES (?, ?, ?, ?, ?)
    """, (actor_id, user_id, amount, reason, kind))


def get_history(limit=15):
    with connect() as db:
        return db.execute("""
            SELECT * FROM transactions
            ORDER BY id DESC LIMIT ?
        """, (limit,)).fetchall()
