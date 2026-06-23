"""
═════════════════════════════════════════════════════════════════
  CryptoTip Bot — Owner Prefix Commands
  Restricted to BOT_OWNER_ID only
═════════════════════════════════════════════════════════════════
"""

import discord
from discord.ext import commands
from datetime import datetime
from loguru import logger

from bot.config import Config
from bot.embeds import EmbedBuilder, Colors
from bot.helpers import format_amount, get_currency_emoji, parse_amount, is_valid_address


def owner_only():
    """Decorator that restricts a command to the bot owner."""
    def predicate(ctx):
        return ctx.author.id == Config.BOT_OWNER_ID
    return commands.check(predicate)


def setup_owner_commands(bot):
    """Register all owner prefix commands to the bot."""

    # ══════════════════════════════════════════════════════════
    #  !add-currency
    # ══════════════════════════════════════════════════════════

    @bot.command(name="add-currency", aliases=["addcrypto", "addcoin", "addtoken"])
    @owner_only()
    async def add_currency_cmd(ctx, name: str, network: str, address: str):
        name = name.upper()

        if name in bot.currencies:
            await ctx.send(
                embed=EmbedBuilder.error(
                    "❌ Currency Already Exists",
                    f"`{name}` is already in the system.",
                    [("Current Address", f"`{bot.currencies[name]['address']}`")],
                )
            )
            return

        if not is_valid_address(address):
            await ctx.send(
                embed=EmbedBuilder.error(
                    "❌ Invalid Address",
                    "The provided address appears to be invalid.",
                )
            )
            return

        success = bot.db.add_currency(name, network, address, ctx.author.id)

        if success:
            bot.currencies[name] = {
                "name": name,
                "network": network,
                "address": address,
                "symbol": "$",
                "decimals": 8,
                "icon": "generic",
                "is_active": 1,
                "added_at": datetime.utcnow().isoformat(),
                "added_by": ctx.author.id,
            }

            await ctx.send(
                embed=EmbedBuilder.success(
                    "✅ Currency Added Successfully",
                    None,
                    [
                        ("Name", f"`{name}`", True),
                        ("Network", f"`{network}`", True),
                        ("Address", f"`{address}`", False),
                        ("Added By", f"{ctx.author.mention}", True),
                        (
                            "Timestamp",
                            f"`{datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC`",
                            True,
                        ),
                    ],
                )
            )
            logger.info(f"Owner {ctx.author.id} added currency: {name}")
        else:
            await ctx.send(
                embed=EmbedBuilder.error(
                    "❌ Failed to Add",
                    f"Could not add `{name}`. It may already exist.",
                )
            )

    @add_currency_cmd.error
    async def add_currency_error(ctx, error):
        p = Config.BOT_PREFIX
        if isinstance(error, commands.CheckFailure):
            await ctx.send(
                embed=EmbedBuilder.error(
                    "❌ Permission Denied",
                    "This command is only available to the bot owner.",
                )
            )
        elif isinstance(error, commands.MissingRequiredArgument):
            await ctx.send(
                embed=EmbedBuilder.error(
                    "❌ Missing Arguments",
                    f"**Usage:** `{p}add-currency <name> <network> <address>`\n\n"
                    f"**Example:** `{p}add-currency DOGE Dogecoin DXYZ...`",
                )
            )

    # ══════════════════════════════════════════════════════════
    #  !add-money
    # ══════════════════════════════════════════════════════════

    @bot.command(name="add-money", aliases=["addbal", "credit", "fund"])
    @owner_only()
    async def add_money_cmd(ctx, user: discord.Member, currency: str, amount: str):
        bot.ensure_user(user)

        currency = currency.upper()

        if currency not in bot.currencies:
            await ctx.send(
                embed=EmbedBuilder.error(
                    "❌ Invalid Currency", f"`{currency}` is not supported."
                )
            )
            return

        try:
            amount_float = parse_amount(amount)
        except (ValueError, IndexError):
            await ctx.send(
                embed=EmbedBuilder.error(
                    "❌ Invalid Amount", f"`{amount}` is not a valid number."
                )
            )
            return

        if amount_float <= 0:
            await ctx.send(
                embed=EmbedBuilder.error(
                    "❌ Invalid Amount", "Amount must be greater than 0."
                )
            )
            return

        current = bot.db.get_balance(user.id, currency)
        new_balance = current + amount_float

        bot.db.set_balance(user.id, currency, new_balance)
        tx_hash = bot.db.add_transaction(
            ctx.author.id, user.id, currency, amount_float, "deposit_admin", "Admin deposit"
        )

        await ctx.send(
            embed=EmbedBuilder.success(
                "✅ Balance Added Successfully",
                None,
                [
                    ("User", f"{user.mention}", True),
                    ("Currency", f"`{currency}`", True),
                    (
                        "Amount Added",
                        f"`{format_amount(amount_float, currency, bot.currencies)} {currency}`",
                        True,
                    ),
                    (
                        "Previous Balance",
                        f"`{format_amount(current, currency, bot.currencies)} {currency}`",
                        True,
                    ),
                    (
                        "New Balance",
                        f"`{format_amount(new_balance, currency, bot.currencies)} {currency}`",
                        True,
                    ),
                    ("Reference", f"`{tx_hash}`", False),
                ],
            )
        )
        logger.info(
            f"Owner added {amount_float} {currency} to {user.id} | ref={tx_hash}"
        )

    @add_money_cmd.error
    async def add_money_error(ctx, error):
        p = Config.BOT_PREFIX
        if isinstance(error, commands.CheckFailure):
            await ctx.send(
                embed=EmbedBuilder.error(
                    "❌ Permission Denied",
                    "This command is only available to the bot owner.",
                )
            )
        elif isinstance(error, commands.MissingRequiredArgument):
            await ctx.send(
                embed=EmbedBuilder.error(
                    "❌ Missing Arguments",
                    f"**Usage:** `{p}add-money @user <currency> <amount>`\n\n"
                    f"**Example:** `{p}add-money @user BTC 0.1`",
                )
            )

    # ══════════════════════════════════════════════════════════
    #  !remove-money
    # ══════════════════════════════════════════════════════════

    @bot.command(name="remove-money", aliases=["removebal", "debit", "deduct"])
    @owner_only()
    async def remove_money_cmd(ctx, user: discord.Member, currency: str, amount: str):
        bot.ensure_user(user)

        currency = currency.upper()

        if currency not in bot.currencies:
            await ctx.send(
                embed=EmbedBuilder.error(
                    "❌ Invalid Currency", f"`{currency}` is not supported."
                )
            )
            return

        try:
            amount_float = parse_amount(amount)
        except (ValueError, IndexError):
            await ctx.send(
                embed=EmbedBuilder.error(
                    "❌ Invalid Amount", f"`{amount}` is not a valid number."
                )
            )
            return

        current = bot.db.get_balance(user.id, currency)

        if current < amount_float:
            await ctx.send(
                embed=EmbedBuilder.error(
                    "❌ Insufficient Balance",
                    f"User only has `{format_amount(current, currency, bot.currencies)} {currency}`.",
                )
            )
            return

        new_balance = current - amount_float
        bot.db.set_balance(user.id, currency, new_balance)
        tx_hash = bot.db.add_transaction(
            ctx.author.id, user.id, currency, amount_float, "withdraw_admin", "Admin withdrawal"
        )

        await ctx.send(
            embed=EmbedBuilder.warning(
                "✅ Balance Removed Successfully",
                None,
                [
                    ("User", f"{user.mention}", True),
                    ("Currency", f"`{currency}`", True),
                    (
                        "Amount Removed",
                        f"`{format_amount(amount_float, currency, bot.currencies)} {currency}`",
                        True,
                    ),
                    (
                        "Previous Balance",
                        f"`{format_amount(current, currency, bot.currencies)} {currency}`",
                        True,
                    ),
                    (
                        "New Balance",
                        f"`{format_amount(new_balance, currency, bot.currencies)} {currency}`",
                        True,
                    ),
                    ("Reference", f"`{tx_hash}`", False),
                ],
            )
        )
        logger.info(
            f"Owner removed {amount_float} {currency} from {user.id} | ref={tx_hash}"
        )

    @remove_money_cmd.error
    async def remove_money_error(ctx, error):
        if isinstance(error, commands.CheckFailure):
            await ctx.send(
                embed=EmbedBuilder.error(
                    "❌ Permission Denied",
                    "This command is only available to the bot owner.",
                )
            )

    # ══════════════════════════════════════════════════════════
    #  !remove-currency
    # ══════════════════════════════════════════════════════════

    @bot.command(name="remove-currency", aliases=["delcrypto", "delcoin"])
    @owner_only()
    async def remove_currency_cmd(ctx, name: str):
        name = name.upper()

        if name not in bot.currencies:
            await ctx.send(
                embed=EmbedBuilder.error(
                    "❌ Not Found", f"`{name}` is not in the system."
                )
            )
            return

        if bot.db.remove_currency(name):
            del bot.currencies[name]
            await ctx.send(
                embed=EmbedBuilder.success(
                    "✅ Currency Removed",
                    f"`{name}` has been deactivated from the system.",
                )
            )
            logger.info(f"Owner removed currency: {name}")

    @remove_currency_cmd.error
    async def remove_currency_error(ctx, error):
        if isinstance(error, commands.CheckFailure):
            await ctx.send(
                embed=EmbedBuilder.error(
                    "❌ Permission Denied",
                    "This command is only available to the bot owner.",
                )
            )

    # ══════════════════════════════════════════════════════════
    #  !set-bal
    # ══════════════════════════════════════════════════════════

    @bot.command(name="set-bal", aliases=["setbalance", "forcebal"])
    @owner_only()
    async def set_bal_cmd(ctx, user: discord.Member, currency: str, amount: str):
        bot.ensure_user(user)

        currency = currency.upper()

        if currency not in bot.currencies:
            await ctx.send(
                embed=EmbedBuilder.error(
                    "❌ Invalid Currency", f"`{currency}` is not supported."
                )
            )
            return

        try:
            amount_float = parse_amount(amount)
        except (ValueError, IndexError):
            await ctx.send(
                embed=EmbedBuilder.error(
                    "❌ Invalid Amount", f"`{amount}` is not a valid number."
                )
            )
            return

        bot.db.set_balance(user.id, currency, amount_float)
        tx_hash = bot.db.add_transaction(
            ctx.author.id,
            user.id,
            currency,
            abs(amount_float),
            "admin_set",
            f"Set balance to {amount_float}",
        )

        await ctx.send(
            embed=EmbedBuilder.success(
                "✅ Balance Set Successfully",
                None,
                [
                    ("User", f"{user.mention}", True),
                    ("Currency", f"`{currency}`", True),
                    (
                        "New Balance",
                        f"`{format_amount(amount_float, currency, bot.currencies)} {currency}`",
                        True,
                    ),
                    ("Reference", f"`{tx_hash}`", False),
                ],
            )
        )
        logger.info(
            f"Owner set {user.id} balance to {amount_float} {currency} | ref={tx_hash}"
        )

    @set_bal_cmd.error
    async def set_bal_error(ctx, error):
        if isinstance(error, commands.CheckFailure):
            await ctx.send(
                embed=EmbedBuilder.error(
                    "❌ Permission Denied",
                    "This command is only available to the bot owner.",
                )
            )

    logger.info("Owner prefix commands registered")
