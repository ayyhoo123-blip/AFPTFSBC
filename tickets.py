
from database import connect, ensure_wallet, record_transaction


def charge_passenger(staff_id, passenger_id, amount, reason):
    if amount <= 0:
        return False, "The amount must be greater than zero."

    if not reason or len(reason) > 200:
        return False, "Please provide a reason (maximum 200 characters)."

    with connect() as db:
        ensure_wallet(db, passenger_id)

        passenger = db.execute(
            "SELECT balance FROM wallets WHERE user_id = ?",
            (passenger_id,)
        ).fetchone()

        if passenger["balance"] < amount:
            return False, "The passenger doesn't have enough money."

        db.execute("""
            UPDATE wallets SET balance = balance - ?
            WHERE user_id = ?
        """, (amount, passenger_id))

        db.execute("""
            UPDATE company_bank SET balance = balance + ?
            WHERE id = 1
        """, (amount,))

        record_transaction(
            db, staff_id, passenger_id, amount,
            reason, "ticket_payment"
        )

        return True, "Payment received and deposited into the CEO Safe."


def refund_passenger(ceo_id, passenger_id, amount, reason):
    if amount <= 0:
        return False, "Amount must be greater than zero."

    with connect() as db:
        ensure_wallet(db, passenger_id)

        bank = db.execute(
            "SELECT balance FROM company_bank WHERE id = 1"
        ).fetchone()

        if bank["balance"] < amount:
            return False, "The CEO Safe does not have enough money."

        db.execute("""
            UPDATE company_bank SET balance = balance - ?
            WHERE id = 1
        """, (amount,))

        db.execute("""
            UPDATE wallets SET balance = balance + ?
            WHERE user_id = ?
        """, (amount, passenger_id))

        record_transaction(
            db, ceo_id, passenger_id, amount,
            reason, "refund"
        )

        return True, "Refund completed."
