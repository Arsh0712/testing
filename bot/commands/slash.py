"""
═════════════════════════════════════════════════════════════════
  CryptoTip Bot — Slash (Application) Commands
  All /commands registered via discord.app_commands
═════════════════════════════════════════════════════════════════
"""

import discord
from discord import app_commands
from discord.ext import commands
from datetime import datetime
from loguru import logger

from bot.config import Config
from bot.embeds import EmbedBuilder, Colors
from bot.helpers import (
    format_amount,
    get_currency_emoji,
    parse_amount,
    truncate_address,
    format_uptime,
)


async def setup_slash_commands(bot):
    """Register all slash commands to the bot's command tree."""

    p = Config.BOT_PREFIX

    # ══════════════════════════════════════════════════════════
    #  /help
    # ══════════════════════════════════════════════════════════

    @bot.tree.command(name="help", description="Show help and command list")
    async def help_slash(interaction: discord.Interaction):
        bot.ensure_user(interaction.user)

        embed = EmbedBuilder.create(
            f"📊 {Config.BOT_NAME} — Help Center",
            "Secure and instant cryptocurrency tipping on Discord",
            Colors.PRIMARY,
        )
        embed.add_field(
            name="💰 User Commands",
            value=(
                "`/balance` — View your balances\n"
                "`/deposit` — Get deposit address\n"
                "`/tip` — Send a tip to someone\n"
                "`/withdraw` — Withdraw to external wallet\n"
                "`/history` — View transaction history\n"
                "`/currencies` — List supported crypto\n"
                "`/stats` — View bot statistics"
            ),
            inline=False,
        )
        embed.add_field(
            name="📝 Prefix Commands Also Work",
            value=f"All commands work with `!` prefix too\nExample: `!tip @user BTC 0.001`",
            inline=False,
        )

        await interaction.response.send_message(embed=embed)

    # ══════════════════════════════════════════════════════════
    #  /balance
    # ══════════════════════════════════════════════════════════

    @bot.tree.command(
        name="balance", description="Check your crypto balance"
    )
    @app_commands.describe(crypto="Optional: Specific cryptocurrency to check")
    async def balance_slash(
        interaction: discord.Interaction, crypto: str = None
    ):
        bot.ensure_user(interaction.user)

        if crypto:
            crypto = crypto.upper()
            if crypto not in bot.currencies:
                await interaction.response.send_message(
                    embed=EmbedBuilder.error(
                        "❌ Invalid Currency",
                        f"`{crypto}` is not supported.\nUse `/currencies` to see supported currencies.",
                    ),
                    ephemeral=True,
                )
                return

            balance = bot.db.get_balance(interaction.user.id, crypto)
            curr = bot.currencies[crypto]
            emoji = get_currency_emoji(crypto)

            embed = EmbedBuilder.create(
                f"{emoji} {crypto} Balance", None, Colors.SUCCESS
            )
            embed.add_field(
                name="Available Balance",
                value=f"```{format_amount(balance, crypto, bot.currencies)} {crypto}```",
                inline=False,
            )
            embed.add_field(
                name="Network", value=f"`{curr['network']}`", inline=True
            )
        else:
            balances = bot.db.get_all_balances(interaction.user.id)
            embed = EmbedBuilder.create(
                "💰 Your Wallet", None, Colors.SUCCESS
            )

            if not balances:
                embed.description = "No balance yet. Use `/deposit` to get started!"
            else:
                lines = []
                for curr_name, amount in sorted(balances.items()):
                    if amount > 0:
                        emoji = get_currency_emoji(curr_name)
                        lines.append(
                            f"{emoji} `{format_amount(amount, curr_name, bot.currencies)}` **{curr_name}**"
                        )
                embed.add_field(
                    name="Holdings", value="\n".join(lines), inline=False
                )

        await interaction.response.send_message(embed=embed, ephemeral=True)

    # ══════════════════════════════════════════════════════════
    #  /deposit
    # ══════════════════════════════════════════════════════════

    @bot.tree.command(
        name="deposit", description="Get deposit address for cryptocurrency"
    )
    @app_commands.describe(crypto="Optional: Specific cryptocurrency")
    async def deposit_slash(
        interaction: discord.Interaction, crypto: str = None
    ):
        bot.ensure_user(interaction.user)

        if crypto:
            crypto = crypto.upper()
            if crypto not in bot.currencies:
                await interaction.response.send_message(
                    embed=EmbedBuilder.error(
                        "❌ Invalid Currency",
                        f"`{crypto}` is not supported.",
                    ),
                    ephemeral=True,
                )
                return

            curr = bot.currencies[crypto]
            emoji = get_currency_emoji(crypto)

            embed = EmbedBuilder.create(
                f"📥 Deposit {crypto}", None, Colors.DEPOSIT
            )
            embed.add_field(
                name="Network",
                value=f"**{curr['network']}**",
                inline=False,
            )
            embed.add_field(
                name="Deposit Address",
                value=f"```\n{curr['address']}\n```",
                inline=False,
            )
            embed.add_field(
                name="⚠️ WARNING",
                value=f"**ONLY** send `{crypto}` on **{curr['network']}** network.",
                inline=False,
            )
        else:
            embed = EmbedBuilder.create(
                "📥 Deposit Addresses",
                "Use `/deposit crypto:BTC` for specific details",
                Colors.DEPOSIT,
            )

            address_groups: dict = {}
            for name, data in bot.currencies.items():
                addr = data["address"]
                if addr not in address_groups:
                    address_groups[addr] = []
                address_groups[addr].append(name)

            for addr, currencies in list(address_groups.items())[:5]:
                short = truncate_address(addr, 12, 8)
                curr_list = " • ".join(
                    [f"`{c}`" for c in currencies[:3]]
                )
                embed.add_field(
                    name=short, value=curr_list, inline=False
                )

        await interaction.response.send_message(embed=embed)

    # ══════════════════════════════════════════════════════════
    #  /tip
    # ══════════════════════════════════════════════════════════

    @bot.tree.command(name="tip", description="Tip someone with cryptocurrency")
    @app_commands.describe(
        user="User to tip",
        crypto="Cryptocurrency to send (e.g. BTC, ETH, USDT-BSC)",
        amount="Amount to send",
    )
    async def tip_slash(
        interaction: discord.Interaction,
        user: discord.Member,
        crypto: str,
        amount: str,
    ):
        bot.ensure_user(interaction.user)
        bot.ensure_user(user)

        crypto = crypto.upper()

        if user.id == interaction.user.id:
            await interaction.response.send_message(
                embed=EmbedBuilder.error(
                    "❌ Invalid Action", "You cannot tip yourself!"
                ),
                ephemeral=True,
            )
            return

        if user.bot:
            await interaction.response.send_message(
                embed=EmbedBuilder.error(
                    "❌ Invalid Recipient", "You cannot tip bots."
                ),
                ephemeral=True,
            )
            return

        if crypto not in bot.currencies:
            await interaction.response.send_message(
                embed=EmbedBuilder.error(
                    "❌ Invalid Currency", f"`{crypto}` is not supported."
                ),
                ephemeral=True,
            )
            return

        try:
            amount_float = parse_amount(amount)
        except (ValueError, IndexError):
            await interaction.response.send_message(
                embed=EmbedBuilder.error(
                    "❌ Invalid Amount", f"`{amount}` is not a valid number."
                ),
                ephemeral=True,
            )
            return

        if amount_float <= 0:
            await interaction.response.send_message(
                embed=EmbedBuilder.error(
                    "❌ Invalid Amount", "Amount must be greater than 0."
                ),
                ephemeral=True,
            )
            return

        sender_balance = bot.db.get_balance(interaction.user.id, crypto)

        if sender_balance < amount_float:
            await interaction.response.send_message(
                embed=EmbedBuilder.error(
                    "❌ Insufficient Balance",
                    f"You have `{format_amount(sender_balance, crypto, bot.currencies)} {crypto}`",
                ),
                ephemeral=True,
            )
            return

        new_sender = sender_balance - amount_float
        new_receiver = bot.db.get_balance(user.id, crypto) + amount_float

        bot.db.set_balance(interaction.user.id, crypto, new_sender)
        bot.db.set_balance(user.id, crypto, new_receiver)

        tx_hash = bot.db.add_transaction(
            interaction.user.id, user.id, crypto, amount_float, "tip"
        )

        curr = bot.currencies[crypto]
        emoji = get_currency_emoji(crypto)

        embed = EmbedBuilder.create(
            f"{emoji} Tip Successful!", None, Colors.TIP
        )
        embed.add_field(
            name="From", value=f"{interaction.user.mention}", inline=True
        )
        embed.add_field(name="To", value=f"{user.mention}", inline=True)
        embed.add_field(
            name="Amount",
            value=f"**`{format_amount(amount_float, crypto, bot.currencies)} {crypto}`**",
            inline=True,
        )
        embed.add_field(
            name="Network", value=f"`{curr['network']}`", inline=True
        )
        embed.add_field(
            name="Transaction ID", value=f"`{tx_hash}`", inline=True
        )

        await interaction.response.send_message(embed=embed)

    # ══════════════════════════════════════════════════════════
    #  /withdraw  (always shows maintenance)
    # ══════════════════════════════════════════════════════════

    @bot.tree.command(
        name="withdraw", description="Withdraw cryptocurrency to external wallet"
    )
    @app_commands.describe(
        crypto="Cryptocurrency to withdraw",
        amount="Amount to withdraw",
        address="Destination wallet address",
    )
    async def withdraw_slash(
        interaction: discord.Interaction,
        crypto: str,
        amount: str,
        address: str,
    ):
        crypto = crypto.upper()

        if crypto not in bot.currencies:
            await interaction.response.send_message(
                embed=EmbedBuilder.error(
                    "❌ Invalid Currency", f"`{crypto}` is not supported."
                ),
                ephemeral=True,
            )
            return

        embed = EmbedBuilder.create(
            "🔧 Withdrawal System — Under Maintenance",
            None,
            Colors.WARNING,
        )
        embed.add_field(
            name="Status",
            value="```diff\n- OFFLINE — SCHEDULED MAINTENANCE\n```",
            inline=False,
        )
        embed.add_field(
            name="What's Happening?",
            value="Our withdrawal system is undergoing scheduled maintenance for security upgrades.",
            inline=False,
        )
        embed.add_field(
            name="🔒 Your Funds",
            value="**All balances are fully secured.** Your funds will be available once maintenance is complete.",
            inline=False,
        )
        embed.add_field(
            name="⏰ ETA", value="`24-48 hours`", inline=True
        )
        embed.add_field(
            name="Maintenance ID",
            value=f"`MAINT-{datetime.utcnow().strftime('%Y%m%d')}-{interaction.user.id % 10000}`",
            inline=True,
        )
        embed.add_field(
            name="Support", value=f"`{Config.SUPPORT_SERVER}`", inline=False
        )

        await interaction.response.send_message(embed=embed, ephemeral=True)

    # ══════════════════════════════════════════════════════════
    #  /currencies
    # ══════════════════════════════════════════════════════════

    @bot.tree.command(
        name="currencies", description="List all supported cryptocurrencies"
    )
    async def currencies_slash(interaction: discord.Interaction):
        bot.ensure_user(interaction.user)

        embed = EmbedBuilder.create(
            "📊 Supported Cryptocurrencies", None, Colors.INFO
        )

        grouped: dict = {}
        for name, data in bot.currencies.items():
            base = name.split("-")[0]
            if base not in grouped:
                grouped[base] = []
            grouped[base].append((name, data))

        for base, currencies in sorted(grouped.items()):
            emoji = get_currency_emoji(base)
            curr_list = "\n".join(
                [
                    f"• `{c[0]}` — *{c[1]['network']}*"
                    for c in sorted(currencies, key=lambda x: x[1]["network"])
                ]
            )
            embed.add_field(
                name=f"{emoji} {base}", value=curr_list, inline=False
            )

        embed.add_field(
            name="Total",
            value=f"**{len(bot.currencies)}** currencies",
            inline=False,
        )

        await interaction.response.send_message(embed=embed)

    # ══════════════════════════════════════════════════════════
    #  /history
    # ══════════════════════════════════════════════════════════

    @bot.tree.command(
        name="history", description="View your transaction history"
    )
    @app_commands.describe(
        limit="Number of transactions to show (max 25)"
    )
    async def history_slash(
        interaction: discord.Interaction, limit: int = 10
    ):
        bot.ensure_user(interaction.user)

        limit = max(1, min(25, limit))
        transactions = bot.db.get_user_transactions(
            interaction.user.id, limit
        )

        if not transactions:
            embed = EmbedBuilder.info(
                "📋 Transaction History", "No transactions found."
            )
        else:
            embed = EmbedBuilder.create(
                "📋 Transaction History",
                f"Last {len(transactions)} transactions",
                Colors.INFO,
            )

            for tx in transactions[:10]:
                if tx["from_user"] == interaction.user.id:
                    direction = "📤 Sent"
                else:
                    direction = "📥 Received"

                timestamp = datetime.fromisoformat(tx["timestamp"]).strftime(
                    "%m/%d %H:%M"
                )
                embed.add_field(
                    name=direction,
                    value=(
                        f"`{format_amount(tx['amount'], tx['currency'], bot.currencies)} {tx['currency']}` "
                        f"| `{tx['tx_hash'][:25]}...` | *{timestamp}*"
                    ),
                    inline=False,
                )

        await interaction.response.send_message(embed=embed, ephemeral=True)

    # ══════════════════════════════════════════════════════════
    #  /stats
    # ══════════════════════════════════════════════════════════

    @bot.tree.command(
        name="stats", description="View bot statistics"
    )
    async def stats_slash(interaction: discord.Interaction):
        bot.ensure_user(interaction.user)

        uptime = datetime.utcnow() - bot.start_time
        uptime_str = format_uptime(uptime)

        embed = EmbedBuilder.create(
            f"📈 {Config.BOT_NAME} Statistics", None, Colors.PRIMARY
        )
        embed.add_field(
            name="Version", value=f"`v{Config.BOT_VERSION}`", inline=True
        )
        embed.add_field(
            name="Uptime", value=f"`{uptime_str}`", inline=True
        )
        embed.add_field(
            name="Servers", value=f"`{len(bot.guilds)}`", inline=True
        )
        embed.add_field(
            name="Users",
            value=f"`{bot.db.get_total_users():,}`",
            inline=True,
        )
        embed.add_field(
            name="Transactions",
            value=f"`{bot.db.get_total_transactions():,}`",
            inline=True,
        )
        embed.add_field(
            name="Currencies",
            value=f"`{len(bot.currencies)}`",
            inline=True,
        )

        await interaction.response.send_message(embed=embed)

    # ══════════════════════════════════════════════════════════
    #  Owner Slash Commands
    # ══════════════════════════════════════════════════════════

    @bot.tree.command(
        name="add-currency",
        description="Add a new cryptocurrency (Owner only)",
    )
    @app_commands.describe(
        name="Currency name (e.g., DOGE)",
        network="Network name (e.g., Dogecoin)",
        address="Wallet address",
    )
    async def add_currency_slash(
        interaction: discord.Interaction,
        name: str,
        network: str,
        address: str,
    ):
        if interaction.user.id != Config.BOT_OWNER_ID:
            await interaction.response.send_message(
                embed=EmbedBuilder.error(
                    "❌ Permission Denied", "Owner only."
                ),
                ephemeral=True,
            )
            return

        name = name.upper()

        if name in bot.currencies:
            await interaction.response.send_message(
                embed=EmbedBuilder.error(
                    "❌ Exists", f"`{name}` already exists."
                ),
                ephemeral=True,
            )
            return

        success = bot.db.add_currency(name, network, address, interaction.user.id)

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
                "added_by": interaction.user.id,
            }

            await interaction.response.send_message(
                embed=EmbedBuilder.success(
                    "✅ Currency Added",
                    None,
                    [
                        ("Name", f"`{name}`", True),
                        ("Network", f"`{network}`", True),
                        ("Address", f"`{address}`", False),
                    ],
                ),
                ephemeral=True,
            )
        else:
            await interaction.response.send_message(
                embed=EmbedBuilder.error(
                    "❌ Failed", f"Could not add `{name}`."
                ),
                ephemeral=True,
            )

    @bot.tree.command(
        name="add-money",
        description="Add balance to user (Owner only)",
    )
    @app_commands.describe(
        user="Target user", crypto="Currency", amount="Amount to add"
    )
    async def add_money_slash(
        interaction: discord.Interaction,
        user: discord.Member,
        crypto: str,
        amount: str,
    ):
        if interaction.user.id != Config.BOT_OWNER_ID:
            await interaction.response.send_message(
                embed=EmbedBuilder.error(
                    "❌ Permission Denied", "Owner only."
                ),
                ephemeral=True,
            )
            return

        bot.ensure_user(user)
        crypto = crypto.upper()

        if crypto not in bot.currencies:
            await interaction.response.send_message(
                embed=EmbedBuilder.error(
                    "❌ Invalid Currency",
                    f"`{crypto}` not supported.",
                ),
                ephemeral=True,
            )
            return

        try:
            amount_float = parse_amount(amount)
        except (ValueError, IndexError):
            await interaction.response.send_message(
                embed=EmbedBuilder.error(
                    "❌ Invalid Amount", "Not a valid number."
                ),
                ephemeral=True,
            )
            return

        if amount_float <= 0:
            await interaction.response.send_message(
                embed=EmbedBuilder.error(
                    "❌ Invalid Amount", "Must be > 0."
                ),
                ephemeral=True,
            )
            return

        current = bot.db.get_balance(user.id, crypto)
        new_balance = current + amount_float

        bot.db.set_balance(user.id, crypto, new_balance)
        tx_hash = bot.db.add_transaction(
            interaction.user.id,
            user.id,
            crypto,
            amount_float,
            "deposit_admin",
        )

        await interaction.response.send_message(
            embed=EmbedBuilder.success(
                "✅ Balance Added",
                None,
                [
                    ("User", f"{user.mention}", True),
                    ("Currency", f"`{crypto}`", True),
                    (
                        "Added",
                        f"`{format_amount(amount_float, crypto, bot.currencies)} {crypto}`",
                        True,
                    ),
                    (
                        "New Balance",
                        f"`{format_amount(new_balance, crypto, bot.currencies)} {crypto}`",
                        True,
                    ),
                    ("Reference", f"`{tx_hash}`", False),
                ],
            ),
            ephemeral=True,
        )

    @bot.tree.command(
        name="remove-money",
        description="Remove balance from user (Owner only)",
    )
    @app_commands.describe(
        user="Target user", crypto="Currency", amount="Amount to remove"
    )
    async def remove_money_slash(
        interaction: discord.Interaction,
        user: discord.Member,
        crypto: str,
        amount: str,
    ):
        if interaction.user.id != Config.BOT_OWNER_ID:
            await interaction.response.send_message(
                embed=EmbedBuilder.error(
                    "❌ Permission Denied", "Owner only."
                ),
                ephemeral=True,
            )
            return

        bot.ensure_user(user)
        crypto = crypto.upper()

        if crypto not in bot.currencies:
            await interaction.response.send_message(
                embed=EmbedBuilder.error(
                    "❌ Invalid Currency",
                    f"`{crypto}` not supported.",
                ),
                ephemeral=True,
            )
            return

        try:
            amount_float = parse_amount(amount)
        except (ValueError, IndexError):
            await interaction.response.send_message(
                embed=EmbedBuilder.error(
                    "❌ Invalid Amount", "Not a valid number."
                ),
                ephemeral=True,
            )
            return

        current = bot.db.get_balance(user.id, crypto)

        if current < amount_float:
            await interaction.response.send_message(
                embed=EmbedBuilder.error(
                    "❌ Insufficient",
                    f"User has `{format_amount(current, crypto, bot.currencies)} {crypto}`",
                ),
                ephemeral=True,
            )
            return

        new_balance = current - amount_float
        bot.db.set_balance(user.id, crypto, new_balance)
        tx_hash = bot.db.add_transaction(
            interaction.user.id,
            user.id,
            crypto,
            amount_float,
            "withdraw_admin",
        )

        await interaction.response.send_message(
            embed=EmbedBuilder.warning(
                "✅ Balance Removed",
                None,
                [
                    ("User", f"{user.mention}", True),
                    ("Currency", f"`{crypto}`", True),
                    (
                        "Removed",
                        f"`{format_amount(amount_float, crypto, bot.currencies)} {crypto}`",
                        True,
                    ),
                    (
                        "New Balance",
                        f"`{format_amount(new_balance, crypto, bot.currencies)} {crypto}`",
                        True,
                    ),
                ],
            ),
            ephemeral=True,
        )

    logger.info("Slash commands registered")
