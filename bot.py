
import discord
from discord import app_commands
from discord.ext import commands

from config import (
    DISCORD_TOKEN,
    CEO_ID,
    STAFF_ROLE_IDS,
    CURRENCY_SYMBOL,
    GAME_REWARD,
    DAILY_REWARD
)

from database import (
    setup_database,
    get_balance,
    get_bank_balance,
    get_leaderboard,
    get_history
)

from economy import pay_member, daily_reward
from games import play_game
from tickets import charge_passenger, refund_passenger
from bank import withdraw, deposit


intents = discord.Intents.default()

bot = commands.Bot(command_prefix="!", intents=intents)


def is_ceo(interaction):
    return interaction.user.id == CEO_ID


def is_staff(interaction):
    if is_ceo(interaction):
        return True

    if not isinstance(interaction.user, discord.Member):
        return False

    return any(
        role.id in STAFF_ROLE_IDS
        for role in interaction.user.roles
    )


def staff_only():
    async def predicate(interaction):
        if not is_staff(interaction):
            raise app_commands.CheckFailure(
                "You need the Staff role to use this command."
            )
        return True

    return app_commands.check(predicate)


def ceo_only():
    async def predicate(interaction):
        if not is_ceo(interaction):
            raise app_commands.CheckFailure(
                "Only the CEO can use this command."
            )
        return True

    return app_commands.check(predicate)


@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")

    setup_database()

    try:
        synced = await bot.tree.sync()
        print(f"Synced {len(synced)} slash commands.")
    except Exception as error:
        print(f"Command sync failed: {error}")


@bot.tree.command(name="balance", description="Check your AF$ balance")
async def balance(interaction: discord.Interaction):
    amount = get_balance(interaction.user.id)

    await interaction.response.send_message(
        f"💶 Your balance: **{CURRENCY_SYMBOL}{amount:,}**",
        ephemeral=True
    )


@bot.tree.command(name="pay", description="Send money to another member")
@app_commands.describe(member="Who receives the money", amount="Amount to send")
async def pay(
    interaction: discord.Interaction,
    member: discord.Member,
    amount: app_commands.Range[int, 1, 100000000]
):
    success, message = pay_member(
        interaction.user.id, member.id, amount
    )

    await interaction.response.send_message(
        ("✅ " if success else "❌ ") + message,
        ephemeral=True
    )


@bot.tree.command(name="daily", description="Collect your daily reward")
async def daily(interaction: discord.Interaction):
    success, result = daily_reward(
        interaction.user.id, DAILY_REWARD
    )

    if success:
        message = f"🎁 You received AF${result}!"
    else:
        hours = result // 3600
        minutes = (result % 3600) // 60
        message = f"⏳ Come back in {hours}h {minutes}m."

    await interaction.response.send_message(message, ephemeral=True)


@bot.tree.command(name="game", description="Play Rock Paper Scissors")
@app_commands.choices(choice=[
    app_commands.Choice(name="Rock", value="rock"),
    app_commands.Choice(name="Paper", value="paper"),
    app_commands.Choice(name="Scissors", value="scissors")
])
async def game(
    interaction: discord.Interaction,
    choice: app_commands.Choice[str]
):
    success, message = play_game(
        interaction.user.id, choice.value
    )

    await interaction.response.send_message(
        ("🎮 " if success else "⏳ ") + message
    )


@bot.tree.command(name="games", description="See available games")
async def games(interaction: discord.Interaction):
    await interaction.response.send_message(
        "🎮 **Air France Games**\n"
        "• `/game` — Rock Paper Scissors\n"
        f"• Win a game to earn AF${GAME_REWARD}\n"
        "• `/daily` — Collect your daily reward of AF$"
        + str(DAILY_REWARD),
        ephemeral=True
    )


@bot.tree.command(name="leaderboard", description="Richest members")
async def leaderboard(interaction: discord.Interaction):
    rows = get_leaderboard()

    lines = ["🏆 **AIR FRANCE WEALTHIEST MEMBERS**"]

    for position, row in enumerate(rows, start=1):
        lines.append(
            f"**{position}.** <@{row['user_id']}> — "
            f"AF${row['balance']:,}"
        )

    await interaction.response.send_message("\n".join(lines))


@bot.tree.command(name="charge", description="Charge a passenger for a ticket")
@app_commands.describe(
    member="Passenger paying for the ticket",
    amount="Ticket price in AF$",
    reason="Destination or reason for payment"
)
@staff_only()
async def charge(
    interaction: discord.Interaction,
    member: discord.Member,
    amount: app_commands.Range[int, 1, 100000000],
    reason: str
):
    if member.bot:
        await interaction.response.send_message(
            "❌ You cannot charge a bot.",
            ephemeral=True
        )
        return

    success, message = charge_passenger(
        interaction.user.id, member.id, amount, reason
    )

    if success:
        await interaction.response.send_message(
            f"✅ **Payment successful!**\n"
            f"Passenger: {member.mention}\n"
            f"Ticket: {reason}\n"
            f"Amount: AF${amount:,}\n"
            f"Destination of funds: CEO Safe."
        )
    else:
        await interaction.response.send_message(
            f"❌ {message}", ephemeral=True
        )


@bot.tree.command(name="safe", description="View the CEO Safe")
@ceo_only()
async def safe(interaction: discord.Interaction):
    amount = get_bank_balance()

    await interaction.response.send_message(
        f"🏦 **AIR FRANCE CEO SAFE**\n"
        f"Balance: **AF${amount:,}**",
        ephemeral=True
    )


@bot.tree.command(name="withdraw", description="Withdraw from the CEO Safe")
@app_commands.describe(amount="Amount to withdraw")
@ceo_only()
async def withdraw_command(
    interaction: discord.Interaction,
    amount: app_commands.Range[int, 1, 100000000]
):
    success, message = withdraw(interaction.user.id, amount)

    await interaction.response.send_message(
        ("✅ " if success else "❌ ") + message,
        ephemeral=True
    )


@bot.tree.command(name="deposit", description="Deposit money into the CEO Safe")
@app_commands.describe(amount="Amount to deposit")
@ceo_only()
async def deposit_command(
    interaction: discord.Interaction,
    amount: app_commands.Range[int, 1, 100000000]
):
    success, message = deposit(interaction.user.id, amount)

    await interaction.response.send_message(
        ("✅ " if success else "❌ ") + message,
        ephemeral=True
    )


@bot.tree.command(name="refund", description="Refund a passenger")
@app_commands.describe(
    member="Passenger receiving the refund",
    amount="Refund amount",
    reason="Refund reason"
)
@ceo_only()
async def refund_command(
    interaction: discord.Interaction,
    member: discord.Member,
    amount: app_commands.Range[int, 1, 100000000],
    reason: str
):
    success, message = refund_passenger(
        interaction.user.id, member.id, amount, reason
    )

    await interaction.response.send_message(
        ("✅ " if success else "❌ ") + message,
        ephemeral=True
    )


@bot.tree.command(name="history", description="View recent transactions")
@ceo_only()
async def history(interaction: discord.Interaction):
    rows = get_history()

    if not rows:
        await interaction.response.send_message(
            "No transactions yet.", ephemeral=True
        )
        return

    lines = ["📜 **AIR FRANCE TRANSACTION HISTORY**"]

    for row in rows:
        lines.append(
            f"#{row['id']} | {row['transaction_type']} | "
            f"AF${row['amount']:,} | {row['reason']}"
        )

    await interaction.response.send_message(
        "\n".join(lines), ephemeral=True
    )


@bot.tree.command(name="give", description="Give money to a member")
@app_commands.describe(member="Recipient", amount="Amount to give")
@ceo_only()
async def give(
    interaction: discord.Interaction,
    member: discord.Member,
    amount: app_commands.Range[int, 1, 100000000]
):
    from database import connect, ensure_wallet, record_transaction

    with connect() as db:
        ensure_wallet(db, member.id)

        db.execute(
            "UPDATE wallets SET balance = balance + ? WHERE user_id = ?",
            (amount, member.id)
        )

        record_transaction(
            db, interaction.user.id, member.id, amount,
            "CEO money grant", "ceo_give"
        )

    await interaction.response.send_message(
        f"✅ Gave AF${amount:,} to {member.mention}."
    )


@bot.tree.command(name="remove", description="Remove money from a member")
@app_commands.describe(member="Member", amount="Amount to remove")
@ceo_only()
async def remove(
    interaction: discord.Interaction,
    member: discord.Member,
    amount: app_commands.Range[int, 1, 100000000]
):
    from database import connect, ensure_wallet, record_transaction

    with connect() as db:
        ensure_wallet(db, member.id)

        row = db.execute(
            "SELECT balance FROM wallets WHERE user_id = ?",
            (member.id,)
        ).fetchone()

        if row["balance"] < amount:
            await interaction.response.send_message(
                "❌ That member doesn't have enough money.",
                ephemeral=True
            )
            return

        db.execute(
            "UPDATE wallets SET balance = balance - ? WHERE user_id = ?",
            (amount, member.id)
        )

        record_transaction(
            db, interaction.user.id, member.id, amount,
            "CEO money removal", "ceo_remove"
        )

    await interaction.response.send_message(
        f"✅ Removed AF${amount:,} from {member.mention}."
    )


@bot.tree.command(name="help", description="Show Air France bot commands")
async def help_command(interaction: discord.Interaction):
    message = (
        "🇫🇷 **AIR FRANCE BANK AND CURRENCY**\n\n"
        "**Members:**\n"
        "`/balance` `/pay` `/daily` `/game` `/games` `/leaderboard`\n\n"
        "**Staff:**\n"
        "`/charge`\n\n"
        "**CEO:**\n"
        "`/safe` `/withdraw` `/deposit` `/refund` "
        "`/history` `/give` `/remove`\n\n"
        "All commands are also available to the CEO."
    )

    await interaction.response.send_message(
        message, ephemeral=True
    )


@bot.tree.error
async def on_app_command_error(
    interaction: discord.Interaction,
    error: app_commands.AppCommandError
):
    message = "❌ Something went wrong."

    if isinstance(error, app_commands.CheckFailure):
        message = "❌ You don't have permission to use this command."

    if interaction.response.is_done():
        await interaction.followup.send(message, ephemeral=True)
    else:
        await interaction.response.send_message(
            message, ephemeral=True
        )


if not DISCORD_TOKEN:
    raise RuntimeError("DISCORD_TOKEN is missing from your .env file.")

if CEO_ID == 0:
    raise RuntimeError("CEO_ID is missing from your .env file.")

bot.run(DISCORD_TOKEN)
