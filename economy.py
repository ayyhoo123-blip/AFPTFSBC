
from database import (
    connect,
    ensure_wallet,
    record_transaction
)


def pay_member(sender_id, receiver_id, amount):
    if amount <= 0 or sender_id == receiver_id:
        return False, "Invalid payment."

    with connect() as db:
        ensure_wallet(db, sender_id)
        ensure_wallet(db, receiver_id)

        sender = db.execute(
            "SELECT balance FROM wallets WHERE user_id = ?",
            (sender_id,)
        ).fetchone()

        if sender["balance"] < amount:
            return False, "You don't have enough money."

        db.execute(
            "UPDATE wallets SET balance = balance - ? WHERE user_id = ?",
            (amount, sender_id)
        )

        db.execute(
            "UPDATE wallets SET balance = balance + ? WHERE user_id = ?",
            (amount, receiver_id)
        )

        record_transaction(
            db, sender_id, sender_id, amount,
            f"Payment to {receiver_id}", "member_payment"
        )
        record_transaction(
            db, sender_id, receiver_id, amount,
            f"Payment from {sender_id}", "member_received"
        )

        return True, "Payment completed."


def daily_reward(user_id, amount):
    import time

    now = time.time()

    with connect() as db:
        ensure_wallet(db, user_id)

        previous = db.execute("""
            SELECT last_used FROM cooldowns
            WHERE user_id = ? AND command = 'daily'
        """, (user_id,)).fetchone()

        if previous and now - previous["last_used"] < 86400:
            remaining = int(86400 - (now - previous["last_used"]))
            return False, remaining

        db.execute("""
            UPDATE wallets SET balance = balance + ?
            WHERE user_id = ?
        """, (amount, user_id))

        db.execute("""
            INSERT OR REPLACE INTO cooldowns
            (user_id, command, last_used)
            VALUES (?, 'daily', ?)
        """, (user_id, now))

        record_transaction(
            db, user_id, user_id, amount,
            "Daily reward", "daily"
        )

        return True, amount
