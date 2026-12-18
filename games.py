
import random
import time

from database import connect, ensure_wallet, record_transaction
from config import GAME_REWARD, GAME_COOLDOWN


def play_game(user_id, choice):
    choices = ["rock", "paper", "scissors"]

    if choice not in choices:
        return False, "Choose rock, paper or scissors."

    now = time.time()

    with connect() as db:
        ensure_wallet(db, user_id)

        previous = db.execute("""
            SELECT last_used FROM cooldowns
            WHERE user_id = ? AND command = 'game'
        """, (user_id,)).fetchone()

        if previous and now - previous["last_used"] < GAME_COOLDOWN:
            remaining = int(
                GAME_COOLDOWN - (now - previous["last_used"])
            )
            return False, f"Wait {remaining} seconds before playing again."

        bot_choice = random.choice(choices)

        if choice == bot_choice:
            result = "Draw! No reward this time."

        elif (
            (choice == "rock" and bot_choice == "scissors")
            or (choice == "paper" and bot_choice == "rock")
            or (choice == "scissors" and bot_choice == "paper")
        ):
            db.execute("""
                UPDATE wallets SET balance = balance + ?
                WHERE user_id = ?
            """, (GAME_REWARD, user_id))

            record_transaction(
                db, user_id, user_id, GAME_REWARD,
                "Won Rock Paper Scissors", "game_reward"
            )

            result = f"You won! You earned AF${GAME_REWARD}."

        else:
            result = "The bot won! Try again next time."

        db.execute("""
            INSERT OR REPLACE INTO cooldowns
            (user_id, command, last_used)
            VALUES (?, 'game', ?)
        """, (user_id, now))

        return True, f"You chose {choice}. Bot chose {bot_choice}. {result}"
