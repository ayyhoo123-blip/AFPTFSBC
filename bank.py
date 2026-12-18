
from database import connect, record_transaction


def withdraw(ceo_id, amount):
    if amount <= 0:
        return False, "Amount must be greater than zero."

    with connect() as db:
        bank = db.execute(
            "SELECT balance FROM company_bank WHERE id = 1"
        ).fetchone()

        if bank["balance"] < amount:
            return False, "Not enough money in the CEO Safe."

        db.execute("""
            UPDATE company_bank SET balance = balance - ?
            WHERE id = 1
        """, (amount,))

        record_transaction(
            db, ceo_id, ceo_id, amount,
            "CEO withdrawal", "withdrawal"
        )

        return True, "Withdrawal completed."


def deposit(ceo_id, amount):
    if amount <= 0:
        return False, "Amount must be greater than zero."

    with connect() as db:
        db.execute("""
            UPDATE company_bank SET balance = balance + ?
            WHERE id = 1
        """, (amount,))

        record_transaction(
            db, ceo_id, ceo_id, amount,
            "CEO deposit", "deposit"
        )

        return True, "Deposit completed."
