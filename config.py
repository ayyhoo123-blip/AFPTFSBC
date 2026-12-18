
import os
from dotenv import load_dotenv

load_dotenv()

DISCORD_TOKEN = os.getenv("DISCORD_TOKEN", "MTU4MzQ2NzkyMTA3Njc4OTMxMQ.GANY_1.Dis-OIuLfKFgrwUcqVLa5-2TrPP30xGd-SVHAs")
CEO_ID = int(os.getenv("CEO_ID", "1538844028840181770"))

CURRENCY_NAME = "Air France Dollars"
CURRENCY_SYMBOL = "AF$"

STARTING_BALANCE = 100
GAME_REWARD = 10
DAILY_REWARD = 50
GAME_COOLDOWN = 60

STAFF_ROLE_IDS = [
    1562763590404935740
]

DATABASE_NAME = "airfrance.db"
