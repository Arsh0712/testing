"""
═════════════════════════════════════════════════════════════════
  CryptoTip Bot — User Prefix Commands
  All commands available to regular users
═════════════════════════════════════════════════════════════════
"""

import discord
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


def setup_user_commands(bot):
    """Register all user prefix commands to the bot."""

    # ══════════════════════════════════════════════════════════
    #  !help
    # ══════════════════════════════════════════════════════════

    @bot.command(name="help", aliases=["h", "commands", "cmd"])
    async def help_cmd(ctx):
        bot.ensure_user(ctx.author)

        p = Config.BOT_PREFIX

        embed = EmbedBuilder.create(
            f"📊 {Config.BOT_NAME} — Help Center",
            f"Secure and instant cryptocurrency tipping on Discord\n"
            f"`Version {Config.BOT_VERSION}` | `Prefix: {p}`",
            Colors.PRIMARY,
        )

        embed.add_field(
            name="─── 💰 User Commands ───",
            value=(
                f"```yaml\n"
                f"{p}balance [crypto]  — View your balances\n"
                f"{p}bal [crypto]      — Short for balance\n"
                f"{p}deposit [crypto]  — Get deposit address\n"
                f"{p}dep [crypto]      — Short for deposit\n"
                f"{p}tip @user <crypto> <amount> — Send a tip\n"
                f"{p}withdraw <crypto> <amount> <addr> — Withdraw\n"
                f"{p}wd <crypto> <amount> <addr> — Short for withdraw\n"
                f"{p}history           — View transaction history\n"
                f"{p}currencies        — List supported crypto\n"
                f"{p}coins             — Short for currencies\n"
                f"{p}stats             — View bot statistics\n"
                f"{p}privacy           — Toggle privacy mode\n"
                f"```"
            ),
            inline=False,
        )

        embed.add_field(
            name="─── 👑 Owner Commands ───",
            value=(
                f"```yaml\n"
                f"{p}add-currency <name> <network> <address>\n"
                f"{p}add-money @user <crypto> <amount>\n"
                f"{p}remove-money @user <crypto> <amount>\n"
                f"{p}remove-currency <name>\n"
                f"{p}set-bal @user <crypto> <amount>\n"
                f"```"
            ),
            inline=False,
        )

        embed.add_field(
            name="─── 📝 Examples ───",
            value=(
                f"```\n"
                f"{p}deposit BTC        → Get BTC deposit address\n"
                f"{p}tip @user BTC 0.01 → Tip 0.01 BTC\n"
                f"{p}balance ETH        → Check ETH balance\n"
                f"{p}bal                → View all balances\n"
                f"```"
            ),
            inline=False,
        )

        embed.add_field(
            name="─── ⚠️ Important ───",
            value=(
                "• Only send supported currencies to deposit addresses\n"
                "• Always verify the network before sending\n"
                "• Withdrawals are temporarily under maintenance\n"
                "• All tips are instant and irreversible"
            ),
            inline=False,
        )

        await ctx.send(embed=embed)

    # ══════════════════════════════════════════════════════════
    #  !balance
    # ══════════════════════════════════════════════════════════

    @bot.command(name="balance", aliases=["bal", "wallet"])
    async def balance_cmd(ctx, currency: str = None):
        bot.ensure_user(ctx.author)

        if currency:
            currency = currency.upper()
            if currency not in bot.currencies:
                await ctx.send(
                    embed=EmbedBuilder.error(
                        "❌ Invalid Currency",
                        f"`{currency}` is not a supported currency.\n\n"
                        f'Use `{Config.BOT_PREFIX}currencies` to see all supported cryptocurrencies.',
                    )
                )
                return

            balance = bot.db.get_balance(ctx.author.id, currency)
            curr = bot.currencies[currency]
            emoji = get_currency_emoji(currency)

            embed = EmbedBuilder.create(
                f"{emoji} {currency} Balance",
                None,
                Colors.SUCCESS,
            )
            embed.add_field(
                name="Available Balance",
                value=f"```{format_amount(balance, currency, bot.currencies)} {currency}```",
                inline=False,
            )
            embed.add_field(name="Network", value=f"`{curr['network']}`", inline=True)
            embed.add_field(name="Symbol", value=f"`{curr['symbol']}`", inline=True)
            embed.add_field(name="Decimals", value=f"`{curr['decimals']}`", inline=True)

        else:
            balances = bot.db.get_all_balances(ctx.author.id)

            embed = EmbedBuilder.create("💰 Your Wallet", None, Colors.SUCCESS)

            if not balances:
                embed.description = (
                    f"You have no balance yet.\n\n"
                    f"Use `{Config.BOT_PREFIX}deposit <crypto>` to get your "
                    f"deposit address and start receiving tips!"
                )
            else:
                lines = []
                for curr_name, amount in sorted(balances.items()):
                    if amount > 0:
                        emoji = get_currency_emoji(curr_name)
                        lines.append(
                            f"  {emoji} `{format_amount(amount, curr_name, bot.currencies)}` **{curr_name}**"
                        )
                embed.add_field(name="Holdings", value="\n".join(lines), inline=False)
                embed.add_field(
                    name="Total Currencies", value=f"`{len(balances)}`", inline=True
                )

        await ctx.send(embed=embed)

    # ══════════════════════════════════════════════════════════
    #  !deposit
    # ══════════════════════════════════════════════════════════

    @bot.command(name="deposit", aliases=["dep", "address", "addr"])
    async def deposit_cmd(ctx, currency: str = None):
        bot.ensure_user(ctx.author)

        if currency:
            currency = currency.upper()
            if currency not in bot.currencies:
                await ctx.send(
                    embed=EmbedBuilder.error(
                        "❌ Invalid Currency",
                        f"`{currency}` is not supported.\n"
                        f'Use `{Config.BOT_PREFIX}currencies` to see supported currencies.',
                    )
                )
                return

            curr = bot.currencies[currency]
            emoji = get_currency_emoji(currency)

            embed = EmbedBuilder.create(
                f"📥 Deposit {currency}",
                None,
                Colors.DEPOSIT,
            )
            embed.add_field(
                name="Network", value=f"**{curr['network']}**", inline=False
            )
            embed.add_field(
                name="Deposit Address",
                value=f"```\n{curr['address']}\n```",
                inline=False,
            )
            embed.add_field(
                name="⚠️ IMPORTANT WARNING",
                value=(
                    f"**ONLY** send `{currency}` on the **{curr['network']}** network.\n"
                    f"Sending any other token or using the wrong network will result "
                    f"in **permanent loss of funds**."
                ),
                inline=False,
            )
            embed.add_field(
                name="Minimum Deposit", value=f"`0.0001 {currency}`", inline=True
            )
            embed.add_field(
                name="Required Confirmations", value="`3-6 blocks`", inline=True
            )
            embed.add_field(
                name="Expected Credit Time", value="`~5-30 minutes`", inline=True
            )
        else:
            embed = EmbedBuilder.create(
                "📥 Deposit Addresses",
                "Send cryptocurrency to the appropriate address below.\n"
                f'Use `{Config.BOT_PREFIX}deposit <currency>` for detailed information.',
                Colors.DEPOSIT,
            )

            # Group currencies by address
            address_groups: dict = {}
            for name, data in bot.currencies.items():
                addr = data["address"]
                if addr not in address_groups:
                    address_groups[addr] = {"networks": [], "currencies": []}
                address_groups[addr]["currencies"].append(name)
                address_groups[addr]["networks"].append(data["network"])

            for addr, info in list(address_groups.items())[:6]:
                short_addr = truncate_address(addr, 12, 8)
                curr_list = " • ".join(
                    [f"`{c}`" for c in info["currencies"][:4]]
                )
                if len(info["currencies"]) > 4:
                    curr_list += f" +{len(info['currencies']) - 4} more"

                embed.add_field(
                    name=f"🏷️ {short_addr}",
                    value=f"{curr_list}\n*{', '.join(set(info['networks'][:2]))}*",
                    inline=False,
                )

            if len(address_groups) > 6:
                embed.add_field(
                    name="📝 More Available",
                    value=f'Use `{Config.BOT_PREFIX}deposit <currency>` for specific currencies',
                    inline=False,
                )

        await ctx.send(embed=embed)

    # ══════════════════════════════════════════════════════════
    #  !tip
    # ══════════════════════════════════════════════════════════

    @bot.command(name="tip", aliases=["send", "transfer"])
    async def tip_cmd(ctx, user: discord.Member, currency: str, amount: str):
        bot.ensure_user(ctx.author)
        bot.ensure_user(user)

        currency = currency.upper()

        # Validate user
        if user.id == ctx.author.id:
            await ctx.send(
                embed=EmbedBuilder.error(
                    "❌ Self-Tip Not Allowed",
                    "You cannot tip yourself. Find someone else to tip!",
                )
            )
            return

        if user.bot:
            await ctx.send(
                embed=EmbedBuilder.error(
                    "❌ Invalid Recipient", "You cannot tip bots."
                )
            )
            return

        # Validate currency
        if currency not in bot.currencies:
            await ctx.send(
                embed=EmbedBuilder.error(
                    "❌ Invalid Currency",
                    f"`{currency}` is not supported.\n"
                    f'Use `{Config.BOT_PREFIX}currencies` to see supported currencies.',
                )
            )
            return

        # Parse amount
        try:
            amount_float = parse_amount(amount)
        except (ValueError, IndexError):
            await ctx.send(
                embed=EmbedBuilder.error(
                    "❌ Invalid Amount",
                    f'`{amount}` is not a valid number.\n'
                    f'Please use a numeric value like `0.001` or `1.5`.',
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

        # Check balance
        sender_balance = bot.db.get_balance(ctx.author.id, currency)

        if sender_balance < amount_float:
            await ctx.send(
                embed=EmbedBuilder.error(
                    "❌ Insufficient Balance",
                    None,
                    [
                        (
                            "Your Balance",
                            f"`{format_amount(sender_balance, currency, bot.currencies)} {currency}`",
                        ),
                        (
                            "Attempted to Tip",
                            f"`{format_amount(amount_float, currency, bot.currencies)} {currency}`",
                        ),
                        (
                            "Shortfall",
                            f"`{format_amount(amount_float - sender_balance, currency, bot.currencies)} {currency}`",
                        ),
                    ],
                )
            )
            return

        # Process tip
        new_sender_balance = sender_balance - amount_float
        receiver_balance = bot.db.get_balance(user.id, currency)
        new_receiver_balance = receiver_balance + amount_float

        bot.db.set_balance(ctx.author.id, currency, new_sender_balance)
        bot.db.set_balance(user.id, currency, new_receiver_balance)

        tx_hash = bot.db.add_transaction(
            ctx.author.id,
            user.id,
            currency,
            amount_float,
            "tip",
            f"Tip from {ctx.author.name} to {user.name}",
        )

        curr = bot.currencies[currency]
        emoji = get_currency_emoji(currency)

        embed = EmbedBuilder.create(
            f"{emoji} Tip Successful!",
            None,
            Colors.TIP,
        )
        embed.add_field(name="From", value=f"{ctx.author.mention}", inline=True)
        embed.add_field(name="To", value=f"{user.mention}", inline=True)
        embed.add_field(
            name="Amount",
            value=f"**`{format_amount(amount_float, currency, bot.currencies)} {currency}`**",
            inline=True,
        )
        embed.add_field(name="Network", value=f"`{curr['network']}`", inline=True)
        embed.add_field(name="Transaction ID", value=f"`{tx_hash}`", inline=True)
        embed.add_field(
            name="New Sender Balance",
            value=f"`{format_amount(new_sender_balance, currency, bot.currencies)} {currency}`",
            inline=True,
        )

        await ctx.send(embed=embed)

    @tip_cmd.error
    async def tip_error(ctx, error):
        p = Config.BOT_PREFIX
        if isinstance(error, commands.MissingRequiredArgument):
            await ctx.send(
                embed=EmbedBuilder.error(
                    "❌ Missing Arguments",
                    f"**Usage:** `{p}tip @user <currency> <amount>`\n\n"
                    f"**Examples:**\n"
                    f"`{p}tip @user BTC 0.001`\n"
                    f"`{p}tip @user ETH 0.1`\n"
                    f"`{p}tip @user USDT-BSC 50`",
                )
            )
        elif isinstance(error, commands.BadArgument):
            await ctx.send(
                embed=EmbedBuilder.error(
                    "❌ Invalid Arguments",
                    f"**Usage:** `{p}tip @user <currency> <amount>`\n\n"
                    f"Please ensure you @mention the user and use valid values.",
                )
            )

    # ══════════════════════════════════════════════════════════
    #  !withdraw  (always shows maintenance)
    # ══════════════════════════════════════════════════════════

    @bot.command(name="withdraw", aliases=["wd", "cashout", "sendout"])
    async def withdraw_cmd(ctx, currency: str, amount: str, address: str = None):
        bot.ensure_user(ctx.author)

        currency = currency.upper()

        if currency not in bot.currencies:
            await ctx.send(
                embed=EmbedBuilder.error(
                    "❌ Invalid Currency",
                    f"`{currency}` is not supported.\n"
                    f'Use `{Config.BOT_PREFIX}currencies` to see supported currencies.',
                )
            )
            return

        # Always show maintenance message
        embed = EmbedBuilder.create(
            "🔧 Withdrawal System — Under Maintenance",
            None,
            Colors.WARNING,
        )
        embed.add_field(
            name="System Status",
            value="```diff\n- OFFLINE — SCHEDULED MAINTENANCE\n```",
            inline=False,
        )
        embed.add_field(
            name="📋 What's Happening?",
            value=(
                "Our withdrawal system is currently undergoing scheduled "
                "maintenance to implement enhanced security features and "
                "improve processing reliability."
            ),
            inline=False,
        )
        embed.add_field(
            name="🔒 Your Funds Are Safe",
            value=(
                "**All balances are fully secured and tracked.** "
                "Your funds will be available for withdrawal as soon as "
                "maintenance is complete. No funds have been affected."
            ),
            inline=False,
        )
        embed.add_field(
            name="⏰ Expected Resolution", value="`24-48 hours`", inline=True
        )
        embed.add_field(
            name="📊 Maintenance ID",
            value=f"`MAINT-{datetime.utcnow().strftime('%Y%m%d')}-{ctx.author.id % 10000}`",
            inline=True,
        )
        embed.add_field(
            name="💬 Need Help?",
            value=f"Join our support server for real-time updates: `{Config.SUPPORT_SERVER}`",
            inline=False,
        )

        await ctx.send(embed=embed)

    @withdraw_cmd.error
    async def withdraw_error(ctx, error):
        p = Config.BOT_PREFIX
        if isinstance(error, commands.MissingRequiredArgument):
            await ctx.send(
                embed=EmbedBuilder.error(
                    "❌ Missing Arguments",
                    f"**Usage:** `{p}withdraw <currency> <amount> <address>`\n\n"
                    f"**Example:** `{p}withdraw BTC 0.001 bc1q...`",
                )
            )

    # ══════════════════════════════════════════════════════════
    #  !currencies
    # ══════════════════════════════════════════════════════════

    @bot.command(name="currencies", aliases=["coins", "crypto", "list", "markets"])
    async def currencies_cmd(ctx):
        bot.ensure_user(ctx.author)

        embed = EmbedBuilder.create(
            "📊 Supported Cryptocurrencies", None, Colors.INFO
        )

        # Group by base currency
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
                    f"  • `{c[0]}` — *{c[1]['network']}*"
                    for c in sorted(currencies, key=lambda x: x[1]["network"])
                ]
            )
            embed.add_field(name=f"{emoji} {base}", value=curr_list, inline=False)

        network_count = len(set(d["network"] for d in bot.currencies.values()))
        embed.add_field(
            name="📊 Summary",
            value=f"**{len(bot.currencies)}** currencies across **{network_count}** networks",
            inline=False,
        )
        embed.add_field(
            name="💡 Tip",
            value=f'Use `{Config.BOT_PREFIX}deposit <currency>` to get the deposit address for a specific currency.',
            inline=False,
        )

        await ctx.send(embed=embed)

    # ══════════════════════════════════════════════════════════
    #  !history
    # ══════════════════════════════════════════════════════════

    @bot.command(name="history", aliases=["tx", "transactions", "txs"])
    async def history_cmd(ctx, limit: int = 10):
        bot.ensure_user(ctx.author)

        limit = max(1, min(25, limit))
        transactions = bot.db.get_user_transactions(ctx.author.id, limit)

        if not transactions:
            embed = EmbedBuilder.info(
                "📋 Transaction History",
                "No transactions found.\nStart by depositing or receiving tips!",
            )
        else:
            embed = EmbedBuilder.create(
                "📋 Transaction History",
                f"Showing last {len(transactions)} transactions",
                Colors.INFO,
            )

            for tx in transactions:
                if tx["tx_type"] == "tip":
                    if tx["from_user"] == ctx.author.id:
                        direction = "📤 Sent"
                        indicator = "🔴"
                    else:
                        direction = "📥 Received"
                        indicator = "🟢"
                elif tx["tx_type"] == "deposit_admin":
                    direction = "📥 Deposited (Admin)"
                    indicator = "🟢"
                elif tx["tx_type"] == "withdraw_admin":
                    direction = "📤 Withdrawn (Admin)"
                    indicator = "🔴"
                elif tx["tx_type"] == "admin_set":
                    direction = "⚙️ Balance Set (Admin)"
                    indicator = "⚪"
                else:
                    direction = f"📝 {tx['tx_type']}"
                    indicator = "⚪"

                timestamp = datetime.fromisoformat(tx["timestamp"]).strftime("%m/%d %H:%M")
                embed.add_field(
                    name=f"{indicator} {direction}",
                    value=(
                        f"`{format_amount(tx['amount'], tx['currency'], bot.currencies)} {tx['currency']}` "
                        f"| `{tx['tx_hash']}` | *{timestamp}*"
                    ),
                    inline=False,
                )

        await ctx.send(embed=embed)

    # ══════════════════════════════════════════════════════════
    #  !stats
    # ══════════════════════════════════════════════════════════

    @bot.command(name="stats", aliases=["botstats", "info", "about"])
    async def stats_cmd(ctx):
        bot.ensure_user(ctx.author)

        uptime = datetime.utcnow() - bot.start_time
        uptime_str = format_uptime(uptime)

        total_users = bot.db.get_total_users()
        total_tx = bot.db.get_total_transactions()

        embed = EmbedBuilder.create(
            f"📈 {Config.BOT_NAME} Statistics", None, Colors.PRIMARY
        )
        embed.add_field(name="🤖 Bot Version", value=f"`v{Config.BOT_VERSION}`", inline=True)
        embed.add_field(name="⏱️ Uptime", value=f"`{uptime_str}`", inline=True)
        embed.add_field(name="🌍 Servers", value=f"`{len(bot.guilds)}`", inline=True)
        embed.add_field(name="👥 Registered Users", value=f"`{total_users:,}`", inline=True)
        embed.add_field(name="📊 Total Transactions", value=f"`{total_tx:,}`", inline=True)
        embed.add_field(name="💻 Currencies", value=f"`{len(bot.currencies)}`", inline=True)
        embed.add_field(name="🔧 Prefix", value=f"`{Config.BOT_PREFIX}`", inline=True)
        embed.add_field(name="💬 Support", value=f"`{Config.SUPPORT_SERVER}`", inline=True)

        await ctx.send(embed=embed)

    # ══════════════════════════════════════════════════════════
    #  !privacy
    # ══════════════════════════════════════════════════════════

    @bot.command(name="privacy", aliases=["private", "anon"])
    async def privacy_cmd(ctx):
        bot.ensure_user(ctx.author)

        import sqlite3

        user = bot.db.get_user(ctx.author.id)
        current = user.get("privacy_mode", 0)
        new_mode = 0 if current else 1

        conn = sqlite3.connect(Config.DB_PATH)
        c = conn.cursor()
        c.execute(
            "UPDATE users SET privacy_mode = ? WHERE user_id = ?",
            (new_mode, ctx.author.id),
        )
        conn.commit()
        conn.close()

        status = "ENABLED" if new_mode else "DISABLED"
        embed = EmbedBuilder.success(
            "🔒 Privacy Settings Updated",
            None,
            [
                ("Status", f"`{status}`"),
                (
                    "Effect",
                    "Your balance will be hidden from other users"
                    if new_mode
                    else "Your balance is visible to others",
                ),
            ],
        )

        await ctx.send(embed=embed)

    logger.info("User prefix commands registered")
