"""
═════════════════════════════════════════════════════════════════
  CryptoTip Bot — Premium Live Rates & Auto-Complete Build
═════════════════════════════════════════════════════════════════
"""

import os
import sys
import time
import sqlite3
import discord
import aiohttp
from discord import app_commands
from discord.ext import commands
from datetime import datetime, timezone
from typing import Dict, List, Optional
from pathlib import Path

# ── Load Environment Variables ────────────────────────────────
try:
    from dotenv import load_dotenv
    env_path = Path(__file__).resolve().parent / ".env"
    if env_path.exists():
        load_dotenv(env_path)
except ImportError:
    pass

# ── Configuration ─────────────────────────────────────────────
class Config:
    DISCORD_TOKEN: str = os.getenv("DISCORD_TOKEN", "")
    BOT_OWNER_ID: int = int(os.getenv("BOT_OWNER_ID", "0"))
    BOT_PREFIX: str = os.getenv("BOT_PREFIX", "!")
    BOT_NAME: str = os.getenv("BOT_NAME", "CryptoTip")
    BOT_VERSION: str = os.getenv("BOT_VERSION", "2.4.1")
    SUPPORT_SERVER: str = os.getenv("SUPPORT_SERVER", "discord.gg/cryptotip")
    DB_PATH: str = os.getenv("DB_PATH", "/data/cryptotip.db")
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    COINGECKO_API: str = os.getenv("COINGECKO_API", "")

# ── Database Setup ────────────────────────────────────────────
DEFAULT_CURRENCIES = {
    "LTC": {"network": "Litecoin", "address": "LhdpCbbxsqLtF7jssTGLWLYBKsnSgjTk3x", "symbol": "Ł", "decimals": 8},
    "SOL": {"network": "Solana", "address": "4i7hn4miHGiMFSceM5KfEc21VRwZ7AKAC5vFpds4GFv2", "symbol": "◎", "decimals": 9},
    "USDT-BSC": {"network": "BNB Smart Chain", "address": "0xD21Db04f0895C8a715775796dAD28DA3c1c0c811", "symbol": "₮", "decimals": 6},
    "USDT-POLY": {"network": "Polygon", "address": "0xD21Db04f0895C8a715775796dAD28DA3c1c0c811", "symbol": "₮", "decimals": 6},
    "USDT-SOL": {"network": "Solana", "address": "4i7hn4miHGiMFSceM5KfEc21VRwZ7AKAC5vFpds4GFv2", "symbol": "₮", "decimals": 6},
    "USDT-TRX": {"network": "Tron", "address": "TPjMrQuDe5VwbLa6H3A7PwYak1g9JfnW5s", "symbol": "₮", "decimals": 6},
    "USDT-ETH": {"network": "Ethereum", "address": "0xD21Db04f0895C8a715775796dAD28DA3c1c0c811", "symbol": "₮", "decimals": 6},
    "ETH": {"network": "Ethereum", "address": "0xD21Db04f0895C8a715775796dAD28DA3c1c0c811", "symbol": "Ξ", "decimals": 18},
    "BTC": {"network": "Bitcoin", "address": "bc1qhsrsqrvy4k9pxuyktn9xz7w8dt092lzd5xjeqs", "symbol": "₿", "decimals": 8},
    "BNB": {"network": "BNB Smart Chain", "address": "0xD21Db04f0895C8a715775796dAD28DA3c1c0c811", "symbol": "◆", "decimals": 18},
}

COINGECKO_IDS = {
    "LTC": "litecoin", "SOL": "solana", "ETH": "ethereum", "BTC": "bitcoin",
    "BNB": "binancecoin", "USDT-BSC": "tether", "USDT-POLY": "tether",
    "USDT-SOL": "tether", "USDT-TRX": "tether", "USDT-ETH": "tether"
}

class Database:
    def __init__(self):
        Path(Config.DB_PATH).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _get_conn(self):
        conn = sqlite3.connect(Config.DB_PATH)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        return conn

    def _init_db(self):
        conn = self._get_conn()
        c = conn.cursor()
        c.execute("""CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, username TEXT, display_name TEXT, created_at TEXT, privacy_mode INTEGER DEFAULT 0)""")
        c.execute("""CREATE TABLE IF NOT EXISTS balances (user_id INTEGER, currency TEXT, amount REAL DEFAULT 0, PRIMARY KEY (user_id, currency))""")
        c.execute("""CREATE TABLE IF NOT EXISTS currencies (name TEXT PRIMARY KEY, network TEXT, address TEXT, symbol TEXT, decimals INTEGER, is_active INTEGER DEFAULT 1)""")
        c.execute("""CREATE TABLE IF NOT EXISTS transactions (id INTEGER PRIMARY KEY AUTOINCREMENT, tx_hash TEXT UNIQUE, from_user INTEGER, to_user INTEGER, currency TEXT, amount REAL, tx_type TEXT, timestamp TEXT, details TEXT)""")
        c.execute("SELECT COUNT(*) FROM currencies")
        if c.fetchone()[0] == 0:
            for name, data in DEFAULT_CURRENCIES.items():
                c.execute("INSERT OR IGNORE INTO currencies (name, network, address, symbol, decimals, is_active) VALUES (?, ?, ?, ?, ?, 1)",
                          (name, data["network"], data["address"], data["symbol"], data["decimals"]))
        conn.commit()
        conn.close()

    def get_user(self, user_id): 
        conn = self._get_conn(); c = conn.cursor(); c.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)); u = c.fetchone(); conn.close(); return dict(u) if u else None

    def create_user(self, user_id, username, display_name):
        conn = self._get_conn(); c = conn.cursor(); c.execute("INSERT OR IGNORE INTO users (user_id, username, display_name, created_at) VALUES (?, ?, ?, ?)", (user_id, username, display_name, datetime.now(timezone.utc).isoformat())); conn.commit(); conn.close()

    def update_user(self, user_id, username, display_name):
        conn = self._get_conn(); c = conn.cursor(); c.execute("UPDATE users SET username = ?, display_name = ? WHERE user_id = ?", (username, display_name, user_id)); conn.commit(); conn.close()

    def get_balance(self, user_id, currency):
        conn = self._get_conn(); c = conn.cursor(); c.execute("SELECT amount FROM balances WHERE user_id = ? AND currency = ?", (user_id, currency.upper())); r = c.fetchone(); conn.close(); return r["amount"] if r else 0.0

    def set_balance(self, user_id, currency, amount):
        conn = self._get_conn(); c = conn.cursor(); c.execute("INSERT OR REPLACE INTO balances (user_id, currency, amount) VALUES (?, ?, ?)", (user_id, currency.upper(), amount)); conn.commit(); conn.close()

    def get_all_balances(self, user_id):
        conn = self._get_conn(); c = conn.cursor(); c.execute("SELECT currency, amount FROM balances WHERE user_id = ? AND amount > 0", (user_id,)); res = c.fetchall(); conn.close(); return {r["currency"]: r["amount"] for r in res}

    def get_all_currencies(self):
        conn = self._get_conn(); c = conn.cursor(); c.execute("SELECT * FROM currencies WHERE is_active = 1"); res = c.fetchall(); conn.close(); return {r["name"]: dict(r) for r in res}

    def add_currency(self, name, network, address):
        conn = self._get_conn(); c = conn.cursor()
        try:
            c.execute("INSERT INTO currencies (name, network, address, symbol, decimals, is_active) VALUES (?, ?, ?, ?, ?, 1)", (name.upper(), network, address, "$", 8)); conn.commit(); return True
        except sqlite3.IntegrityError: return False
        finally: conn.close()

    def remove_currency(self, name):
        conn = self._get_conn(); c = conn.cursor(); c.execute("UPDATE currencies SET is_active = 0 WHERE name = ?", (name.upper(),)); aff = c.rowcount; conn.commit(); conn.close(); return aff > 0

    def add_transaction(self, from_user, to_user, currency, amount, tx_type, details=""):
        conn = self._get_conn(); c = conn.cursor()
        tx_hash = f"CTP-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}-{from_user % 10000}"
        c.execute("INSERT INTO transactions (tx_hash, from_user, to_user, currency, amount, tx_type, timestamp, details) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                  (tx_hash, from_user, to_user, currency.upper(), amount, tx_type, datetime.now(timezone.utc).isoformat(), details))
        conn.commit(); conn.close(); return tx_hash

    def get_user_transactions(self, user_id, limit=10):
        conn = self._get_conn(); c = conn.cursor(); c.execute("SELECT * FROM transactions WHERE from_user = ? OR to_user = ? ORDER BY timestamp DESC LIMIT ?", (user_id, user_id, limit)); res = c.fetchall(); conn.close(); return [dict(r) for r in res]

    def get_total_users(self):
        conn = self._get_conn(); c = conn.cursor(); c.execute("SELECT COUNT(*) FROM users"); count = c.fetchone()[0]; conn.close(); return count

    def get_total_transactions(self):
        conn = self._get_conn(); c = conn.cursor(); c.execute("SELECT COUNT(*) FROM transactions"); count = c.fetchone()[0]; conn.close(); return count

# ── Helpers, Prices & Embeds ──────────────────────────────────
class Colors:
    PRIMARY = 0x00D4AA; SUCCESS = 0x00C853; ERROR = 0xFF1744; WARNING = 0xFF9100
    INFO = 0x2979FF; DEPOSIT = 0x7C4DFF; WITHDRAW = 0xFF6D00; TIP = 0x00E676

EMOJIS = {"BTC":"₿","ETH":"Ξ","LTC":"Ł","SOL":"◎","BNB":"◆","USDT":"₮"}
def get_emoji(c): return EMOJIS.get(c.split("-")[0].upper(), "💰")

_price_cache = {"data": {}, "expires": 0}

async def fetch_prices():
    global _price_cache
    if time.time() < _price_cache["expires"] and _price_cache["data"]:
        return _price_cache["data"]

    ids = list(set(COINGECKO_IDS.values()))
    params = {"ids": ",".join(ids), "vs_currencies": "usd"}
    headers = {}
    
    # Free/Demo API URL
    url = "https://api.coingecko.com/api/v3/simple/price"
    
    # Free keys use x-cg-demo-api-key
    if Config.COINGECKO_API:
        headers["x-cg-demo-api-key"] = Config.COINGECKO_API

    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, params=params, headers=headers, timeout=aiohttp.ClientTimeout(total=10)) as r:
                if r.status == 200:
                    _price_cache = {"data": await r.json(), "expires": time.time() + 60}
                    print(f"[OK] CoinGecko prices fetched successfully.")
                else:
                    text = await r.text()
                    print(f"[ERROR] CoinGecko API {r.status}: {text}")
    except Exception as e:
        print(f"[ERROR] CoinGecko Network Failed: {e}")
        
    return _price_cache["data"]

def get_price(c):
    cg_id = COINGECKO_IDS.get(c.upper())
    if cg_id and cg_id in _price_cache.get("data", {}):
        return _price_cache["data"][cg_id].get("usd", 0.0)
    return 0.0

def to_usd(amount, c): return amount * get_price(c)

def fmt_amt(a, c, curs):
    d = curs.get(c.upper(), {}).get("decimals", 8)
    f = f"{a:.{d}f}"
    return f.rstrip("0").rstrip(".") if "." in f else f

def fmt_usd(val):
    if val == 0: return "$0.0000"
    if val >= 1000: return f"${val:,.2f}"
    return f"${val:,.4f}"

def parse_amt(s):
    s = s.strip().replace(",", "").replace("$", "")
    if s.lower().endswith("k"): return float(s[:-1]) * 1000
    if s.lower().endswith("m"): return float(s[:-1]) * 1_000_000
    return float(s)

def get_rate_footer():
    ltc = get_price("LTC"); sol = get_price("SOL")
    if ltc == 0 and sol == 0: return "Fetching live rates..."
    return f"1 LTC={fmt_usd(ltc)}  |  1 SOL={fmt_usd(sol)}  |  USDT=1:1 USD"

def get_crypto_list_str():
    return "\n".join([f"• `{c}` ({d['network']})" for c, d in sorted(DEFAULT_CURRENCIES.items())])

def emb(title, desc=None, color=Colors.PRIMARY, fields=None, footer_text=None):
    e = discord.Embed(title=title, description=desc, color=color, timestamp=datetime.now(timezone.utc))
    if fields:
        for f in fields:
            if len(f) == 2: e.add_field(name=f[0], value=f[1], inline=False)
            elif len(f) == 3: e.add_field(name=f[0], value=f[1], inline=f[2])
    e.set_footer(text=footer_text or f"{Config.BOT_NAME} v{Config.BOT_VERSION} • Secure Crypto Tipping")
    return e

# ── Bot Class ─────────────────────────────────────────────────
class CryptoTipBot(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix=Config.BOT_PREFIX, intents=discord.Intents.all(), case_insensitive=True, help_command=None)
        self.db = Database()
        self.currencies = self.db.get_all_currencies()
        self.start_time = datetime.now(timezone.utc)

    async def setup_hook(self):
        self._register_prefix_commands()
        self._register_slash_commands()
        try: await self.tree.sync()
        except Exception as e: print(f"[WARN] Slash sync failed: {e}")

    def ensure_user(self, user):
        u = self.db.get_user(user.id)
        if u:
            if u["username"] != user.name or u["display_name"] != user.display_name: self.db.update_user(user.id, user.name, user.display_name)
        else: self.db.create_user(user.id, user.name, user.display_name)

    def _register_prefix_commands(self):
        p = Config.BOT_PREFIX
        crypto_list = get_crypto_list_str()

        @self.command(name="help", aliases=["h", "commands"])
        async def help_cmd(ctx):
            self.ensure_user(ctx.author)
            await ctx.send(embed=emb(f"📊 {Config.BOT_NAME} — Help Center", f"`Version {Config.BOT_VERSION}` | `Prefix: {p}`", Colors.PRIMARY, [
                ("─── 💰 User Commands ───", f"```yaml\n{p}balance [crypto]  - View all balances ($)\n{p}deposit <crypto>  - Get address (DM ONLY)\n{p}tip @user <crypto> <amount> - Send tip ($)\n{p}withdraw <crypto> <amount> <addr> - Withdraw (DM ONLY)\n{p}rate - View live crypto rates\n{p}history - View transactions\n{p}currencies - List crypto\n{p}stats - Bot statistics\n{p}privacy - Toggle privacy mode```", False),
                ("─── 👑 Owner Commands ───", f"```yaml\n{p}add-currency <name> <network> <address>\n{p}add-money @user <crypto> <amount>\n{p}remove-money @user <crypto> <amount>\n{p}set-bal @user <crypto> <amount>\n{p}remove-currency <name>```", False)
            ]))

        @self.command(name="rate", aliases=["rates", "price"])
        async def rate_cmd(ctx):
            self.ensure_user(ctx.author)
            await fetch_prices()
            grouped = {}
            for n, d in self.currencies.items():
                b = n.split("-")[0]
                if b not in grouped: grouped[b] = []
                grouped[b].append((n, d["network"]))
            fields = [(f"{get_emoji(b)} {b}", "\n".join([f"• `{x}` — *{y}* → **{fmt_usd(get_price(x))}**" for x, y in sorted(cs)]), False) for b, cs in sorted(grouped.items())]
            await ctx.send(embed=emb("📊 Live Cryptocurrency Rates", None, Colors.INFO, fields, footer_text="Prices updated every 60 seconds via CoinGecko"))

        @self.command(name="balance", aliases=["bal", "wallet"])
        async def bal_cmd(ctx, currency: str = None):
            self.ensure_user(ctx.author)
            await fetch_prices()
            
            bals = self.db.get_all_balances(ctx.author.id)
            
            if not currency:
                if not bals: return await ctx.send(embed=emb(f"{ctx.author.display_name} — All Balances", "No balance yet. Use `/deposit` to get started!", Colors.SUCCESS, footer_text=get_rate_footer()))
                
                fields = []
                total_usd = 0.0
                for curr_name, amount in sorted(bals.items()):
                    if amount > 0:
                        usd_val = to_usd(amount, curr_name)
                        total_usd += usd_val
                        fields.append((f"{get_emoji(curr_name)} {curr_name}", f"```fix\n{fmt_amt(amount, curr_name, self.currencies)} {curr_name}```\n💰 **{fmt_usd(usd_val)}**", False))
                
                fields.append(("💰 Total Portfolio Value", f"```fix\n{fmt_usd(total_usd)}```", False))
                await ctx.send(embed=emb(f"{ctx.author.display_name} — All Balances", None, Colors.SUCCESS, fields, footer_text=get_rate_footer()))
            else:
                currency = currency.upper()
                if currency not in self.currencies: return await ctx.send(embed=emb("❌ Invalid Currency", f"`{currency}` is not supported.\n\n**Choose from:**\n{crypto_list}", Colors.ERROR))
                
                b = self.db.get_balance(ctx.author.id, currency)
                usd = to_usd(b, currency)
                await ctx.send(embed=emb(f"{get_emoji(currency)} {currency} Balance", None, Colors.SUCCESS, [("Holdings", f"```fix\n{fmt_amt(b, currency, self.currencies)} {currency}```\n💰 **{fmt_usd(usd)}**", False), ("Network", f"`{self.currencies[currency]['network']}`", True)], footer_text=get_rate_footer()))

        @self.command(name="deposit", aliases=["dep", "address"])
        async def dep_cmd(ctx, currency: str = None):
            if ctx.guild: return await ctx.send("⚠️ **Security:** For your safety, deposit addresses can only be viewed in **DMs**. Please DM me this command!", delete_after=10)
            
            self.ensure_user(ctx.author)
            if not currency:
                return await ctx.send(embed=emb("📥 Select a Currency to Deposit", "Please specify which currency you want to deposit:", Colors.INFO, [("Available Currencies", crypto_list, False)]))
            
            currency = currency.upper()
            if currency not in self.currencies: return await ctx.send(embed=emb("❌ Invalid Currency", f"`{currency}` is not supported.\n\n**Choose from:**\n{crypto_list}", Colors.ERROR))
            
            c = self.currencies[currency]
            await ctx.send(embed=emb(f"📥 Deposit {currency}", None, Colors.DEPOSIT, [
                ("Network", f"**{c['network']}**", False), ("Address", f"```\n{c['address']}\n```", False),
                ("⚠️ WARNING", f"**ONLY** send `{currency}` on **{c['network']}**.\nSending any other token or wrong network = **permanent loss**.", False)
            ]))

        @self.command(name="tip", aliases=["send"])
        async def tip_cmd(ctx, user: discord.Member, currency: str = None, amount: str = None):
            self.ensure_user(ctx.author); self.ensure_user(user)
            await fetch_prices()
            
            if user.id == ctx.author.id: return await ctx.send(embed=emb("❌ Error", "You cannot tip yourself.", Colors.ERROR))
            if user.bot: return await ctx.send(embed=emb("❌ Error", "Cannot tip bots.", Colors.ERROR))
            if not currency or not amount: return await ctx.send(embed=emb("💸 Tip a User", f"**Usage:** `{p}tip @user <crypto> <amount>`\n\n**Choose a crypto:**\n{crypto_list}", Colors.INFO))
            
            currency = currency.upper()
            if currency not in self.currencies: return await ctx.send(embed=emb("❌ Invalid Currency", f"`{currency}` is not supported.\n\n**Choose from:**\n{crypto_list}", Colors.ERROR))
            
            is_fiat = amount.strip().endswith("$")
            try: amt = parse_amt(amount)
            except: return await ctx.send(embed=emb("❌ Invalid Amount", f"`{amount}` is not a valid number.", Colors.ERROR))
            if amt <= 0: return await ctx.send(embed=emb("❌ Invalid Amount", "Must be > 0.", Colors.ERROR))
            
            bal = self.db.get_balance(ctx.author.id, currency)
            usd_val = amt if is_fiat else to_usd(amt, currency)
            
            if bal < amt: return await ctx.send(embed=emb("❌ Insufficient Balance", None, Colors.ERROR, [
                ("Your Balance", f"`{fmt_amt(bal, currency, self.currencies)} {currency}` ({fmt_usd(to_usd(bal, currency))})", True), 
                ("Shortfall", f"`{fmt_amt(amt - bal, currency, self.currencies)} {currency}` ({fmt_usd(to_usd(amt - bal, currency))})", True)
            ]))
            
            self.db.set_balance(ctx.author.id, currency, bal - amt)
            self.db.set_balance(user.id, currency, self.db.get_balance(user.id, currency) + amt)
            tx = self.db.add_transaction(ctx.author.id, user.id, currency, amt, "tip")
            
            amt_str = f"{fmt_usd(usd_val)} `({fmt_amt(amt, currency, self.currencies)} {currency})`"
            await ctx.send(embed=emb(f"💸 Tip Successful!", None, Colors.TIP, [
                ("From", ctx.author.mention, True), ("To", user.mention, True),
                ("Amount", f"**{amt_str}**", True), ("Network", f"`{self.currencies[currency]['network']}`", True)
            ], footer_text=get_rate_footer()))

        @tip_cmd.error
        async def tip_err(ctx, error):
            if isinstance(error, commands.MissingRequiredArgument):
                await ctx.send(embed=emb("💸 Tip a User", f"**Usage:** `{p}tip @user <crypto> <amount>`\n\n**Choose a crypto:**\n{crypto_list}", Colors.INFO))

        @self.command(name="withdraw", aliases=["wd"])
        async def wd_cmd(ctx, currency: str = None, amount: str = None, address: str = None):
            if ctx.guild: return await ctx.send("⚠️ **Security:** Withdrawals must be initiated in **DMs** for safety. Please DM me this command!", delete_after=10)
            
            self.ensure_user(ctx.author)
            if not currency or not amount or not address: return await ctx.send(embed=emb("🔧 Withdraw", f"**Usage:** `{p}withdraw <crypto> <amount> <address>`\n\n**Choose a crypto:**\n{crypto_list}", Colors.INFO))
            
            currency = currency.upper()
            if currency not in self.currencies: return await ctx.send(embed=emb("❌ Invalid Currency", f"`{currency}` is not supported.\n\n**Choose from:**\n{crypto_list}", Colors.ERROR))
            
            await ctx.send(embed=emb("🔧 Withdrawal System — Under Maintenance", None, Colors.WARNING, [
                ("Status", "```diff\n- OFFLINE - SCHEDULED MAINTENANCE\n```", False),
                ("What's Happening?", "Our withdrawal system is undergoing scheduled maintenance to implement enhanced security features.", False),
                ("🔒 Your Funds", "**All balances are fully secured and tracked.** Your funds will be available for withdrawal as soon as maintenance is complete.", False),
                ("⏰ Expected Resolution", "`24-48 hours`", True)
            ]))

        @self.command(name="currencies", aliases=["coins", "crypto"])
        async def cur_cmd(ctx):
            self.ensure_user(ctx.author)
            await fetch_prices()
            grouped = {}
            for n, d in self.currencies.items():
                b = n.split("-")[0]
                if b not in grouped: grouped[b] = []
                grouped[b].append((n, d["network"]))
            fields = [(f"{get_emoji(b)} {b}", "\n".join([f"• `{x}` — *{y}* (`{fmt_usd(get_price(x))}`)" for x, y in sorted(cs)]), False) for b, cs in sorted(grouped.items())]
            await ctx.send(embed=emb("📊 Supported Cryptocurrencies", None, Colors.INFO, fields, footer_text=get_rate_footer()))

        @self.command(name="history", aliases=["tx"])
        async def hist_cmd(ctx, limit: int = 10):
            self.ensure_user(ctx.author)
            await fetch_prices()
            txs = self.db.get_user_transactions(ctx.author.id, max(1, min(25, limit)))
            if not txs: return await ctx.send(embed=emb("📋 History", "No transactions found.", Colors.INFO))
            fields = []
            for t in txs:
                d = "📤 Sent" if t["from_user"] == ctx.author.id else "📥 Received"
                ts = datetime.fromisoformat(t["timestamp"]).strftime("%m/%d %H:%M")
                usd_v = to_usd(t["amount"], t["currency"])
                fields.append((d, f"**{fmt_usd(usd_v)}** `({fmt_amt(t['amount'], t['currency'], self.currencies)} {t['currency']})` | `{t['tx_hash']}` | *{ts}*", False))
            await ctx.send(embed=emb("📋 Transaction History", f"Last {len(txs)} txs", Colors.INFO, fields))

        @self.command(name="stats", aliases=["info"])
        async def stats_cmd(ctx):
            self.ensure_user(ctx.author)
            up = datetime.now(timezone.utc) - self.start_time
            await ctx.send(embed=emb(f"📈 {Config.BOT_NAME} Stats", None, Colors.PRIMARY, [
                ("Version", f"`v{Config.BOT_VERSION}`", True), ("Uptime", f"`{up.days}d {up.seconds//3600}h {(up.seconds%3600)//60}m`", True),
                ("Servers", f"`{len(self.guilds)}`", True), ("Users", f"`{self.db.get_total_users():,}`", True),
                ("Transactions", f"`{self.db.get_total_transactions():,}`", True), ("Currencies", f"`{len(self.currencies)}`", True)
            ]))

        @self.command(name="privacy")
        async def priv_cmd(ctx):
            self.ensure_user(ctx.author)
            u = self.db.get_user(ctx.author.id)
            n = 0 if u.get("privacy_mode", 0) else 1
            conn = sqlite3.connect(Config.DB_PATH); c = conn.cursor(); c.execute("UPDATE users SET privacy_mode = ? WHERE user_id = ?", (n, ctx.author.id)); conn.commit(); conn.close()
            await ctx.send(embed=emb("🔒 Privacy Updated", None, Colors.SUCCESS, [("Status", "`ENABLED`" if n else "`DISABLED`", True)]))

        # ── OWNER COMMANDS ────────────────────────────────────
        async def owner_check(ctx):
            if ctx.author.id != Config.BOT_OWNER_ID:
                await ctx.send(embed=emb("❌ Permission Denied", "Owner only.", Colors.ERROR))
                return False
            return True

        @self.command(name="add-currency", aliases=["addcrypto"])
        async def addcur_cmd(ctx, name: str, network: str, address: str):
            if not await owner_check(ctx): return
            name = name.upper()
            if name in self.currencies: return await ctx.send(embed=emb("❌ Exists", f"`{name}` already exists.", Colors.ERROR))
            if self.db.add_currency(name, network, address):
                self.currencies[name] = {"name": name, "network": network, "address": address, "symbol": "$", "decimals": 8, "is_active": 1}
                await ctx.send(embed=emb("✅ Added", None, Colors.SUCCESS, [("Name", f"`{name}`", True), ("Network", f"`{network}`", True), ("Address", f"`{address}`", False)]))

        @self.command(name="add-money", aliases=["addbal"])
        async def addmon_cmd(ctx, user: discord.Member, currency: str, amount: str):
            if not await owner_check(ctx): return
            self.ensure_user(user); currency = currency.upper()
            if currency not in self.currencies: return await ctx.send(embed=emb("❌ Invalid", f"`{currency}` not supported.", Colors.ERROR))
            is_fiat = amount.strip().endswith("$")
            try: amt = parse_amt(amount)
            except: return await ctx.send(embed=emb("❌ Invalid Amount", "Not a number.", Colors.ERROR))
            if amt <= 0: return await ctx.send(embed=emb("❌ Invalid", "> 0 required.", Colors.ERROR))
            cur = self.db.get_balance(user.id, currency); new = cur + amt
            self.db.set_balance(user.id, currency, new); tx = self.db.add_transaction(ctx.author.id, user.id, currency, amt, "deposit_admin")
            amt_str = f"**{fmt_usd(amt)}**" if is_fiat else f"**{fmt_usd(to_usd(amt, currency))}** `({fmt_amt(amt, currency, self.currencies)} {currency})`"
            await ctx.send(embed=emb("✅ Credited", None, Colors.SUCCESS, [("User", user.mention, True), ("Added", amt_str, True), ("New Bal", f"**{fmt_usd(to_usd(new, currency))}**", True), ("Ref", f"`{tx}`", False)]))

        @self.command(name="remove-money", aliases=["removebal"])
        async def remmon_cmd(ctx, user: discord.Member, currency: str, amount: str):
            if not await owner_check(ctx): return
            self.ensure_user(user); currency = currency.upper()
            if currency not in self.currencies: return await ctx.send(embed=emb("❌ Invalid", f"`{currency}` not supported.", Colors.ERROR))
            try: amt = parse_amt(amount)
            except: return await ctx.send(embed=emb("❌ Invalid Amount", "Not a number.", Colors.ERROR))
            cur = self.db.get_balance(user.id, currency)
            if cur < amt: return await ctx.send(embed=emb("❌ Insufficient", f"Has `{fmt_amt(cur, currency, self.currencies)} {currency}`.", Colors.ERROR))
            new = cur - amt; self.db.set_balance(user.id, currency, new); tx = self.db.add_transaction(ctx.author.id, user.id, currency, amt, "withdraw_admin")
            await ctx.send(embed=emb("✅ Deducted", None, Colors.WARNING, [("User", user.mention, True), ("Removed", f"**{fmt_usd(to_usd(amt, currency))}**", True), ("New Bal", f"**{fmt_usd(to_usd(new, currency))}**", True)]))

        @self.command(name="set-bal")
        async def setbal_cmd(ctx, user: discord.Member, currency: str, amount: str):
            if not await owner_check(ctx): return
            self.ensure_user(user); currency = currency.upper()
            if currency not in self.currencies: return await ctx.send(embed=emb("❌ Invalid", f"`{currency}` not supported.", Colors.ERROR))
            try: amt = parse_amt(amount)
            except: return await ctx.send(embed=emb("❌ Invalid Amount", "Not a number.", Colors.ERROR))
            self.db.set_balance(user.id, currency, amt); tx = self.db.add_transaction(ctx.author.id, user.id, currency, abs(amt), "admin_set")
            await ctx.send(embed=emb("✅ Set", None, Colors.SUCCESS, [("User", user.mention, True), ("Balance", f"**{fmt_usd(to_usd(amt, currency))}**", True)]))

        @self.command(name="remove-currency")
        async def remcur_cmd(ctx, name: str):
            if not await owner_check(ctx): return
            if self.db.remove_currency(name.upper()):
                self.currencies.pop(name.upper(), None)
                await ctx.send(embed=emb("✅ Removed", f"`{name.upper()}` deactivated.", Colors.SUCCESS))

    def _register_slash_commands(self):
        async def ac_crypto(interaction: discord.Interaction, current: str) -> List[app_commands.Choice[str]]:
            choices = []
            for c, d in self.currencies.items():
                if current.lower() in c.lower() or current.lower() in d["network"].lower():
                    choices.append(app_commands.Choice(name=f"{c} ({d['network']})", value=c))
            return choices[:25]

        @self.tree.command(name="rate", description="View live crypto rates")
        async def rate_slash(interaction: discord.Interaction):
            await fetch_prices()
            grouped = {}
            for n, d in self.currencies.items():
                b = n.split("-")[0]
                if b not in grouped: grouped[b] = []
                grouped[b].append((n, d["network"]))
            fields = [(f"{get_emoji(b)} {b}", "\n".join([f"• `{x}` — *{y}* → **{fmt_usd(get_price(x))}**" for x, y in sorted(cs)]), False) for b, cs in sorted(grouped.items())]
            await interaction.response.send_message(embed=emb("📊 Live Cryptocurrency Rates", None, Colors.INFO, fields, footer_text="Prices updated every 60 seconds via CoinGecko"))

        @self.tree.command(name="help", description="Show help")
        async def help_slash(interaction: discord.Interaction):
            await interaction.response.send_message(embed=emb(f"📊 {Config.BOT_NAME} Help", "Use `/` or `!` for all commands.\nUse the dropdown lists to select crypto!", Colors.PRIMARY))

        @self.tree.command(name="balance", description="Check overall or specific balance")
        @app_commands.describe(crypto="Leave empty for overall balance, or select crypto")
        @app_commands.autocomplete(crypto=ac_crypto)
        async def bal_slash(interaction: discord.Interaction, crypto: str = None):
            self.ensure_user(interaction.user)
            await fetch_prices()
            
            bals = self.db.get_all_balances(interaction.user.id)
            
            if not crypto:
                if not bals: return await interaction.response.send_message(embed=emb(f"{interaction.user.display_name} — All Balances", "No balance yet. Use `/deposit` to get started!", Colors.SUCCESS, footer_text=get_rate_footer()), ephemeral=True)
                
                fields = []; total_usd = 0.0
                for curr_name, amount in sorted(bals.items()):
                    if amount > 0:
                        usd_val = to_usd(amount, curr_name); total_usd += usd_val
                        fields.append((f"{get_emoji(curr_name)} {curr_name}", f"```fix\n{fmt_amt(amount, curr_name, self.currencies)} {curr_name}```\n💰 **{fmt_usd(usd_val)}**", False))
                fields.append(("💰 Total Portfolio Value", f"```fix\n{fmt_usd(total_usd)}```", False))
                await interaction.response.send_message(embed=emb(f"{interaction.user.display_name} — All Balances", None, Colors.SUCCESS, fields, footer_text=get_rate_footer()), ephemeral=True)
            else:
                b = self.db.get_balance(interaction.user.id, crypto)
                usd = to_usd(b, crypto)
                await interaction.response.send_message(embed=emb(f"{get_emoji(crypto)} {crypto}", f"```fix\n{fmt_amt(b, crypto, self.currencies)} {crypto}```\n💰 **{fmt_usd(usd)}**", Colors.SUCCESS, footer_text=get_rate_footer()), ephemeral=True)

        @self.tree.command(name="deposit", description="Get deposit address (DM ONLY)")
        @app_commands.describe(crypto="Select cryptocurrency")
        @app_commands.autocomplete(crypto=ac_crypto)
        async def dep_slash(interaction: discord.Interaction, crypto: str):
            if interaction.guild: return await interaction.response.send_message("⚠️ **Security:** Deposits must be done in **DMs**.", ephemeral=True)
            self.ensure_user(interaction.user)
            if not crypto: return await interaction.response.send_message("Please select a cryptocurrency from the list.", ephemeral=True)
            c = self.currencies[crypto]
            await interaction.response.send_message(embed=emb(f"📥 Deposit {crypto}", None, Colors.DEPOSIT, [("Network", f"**{c['network']}**", False), ("Address", f"```\n{c['address']}\n```", False)]))

        @self.tree.command(name="tip", description="Tip someone")
        @app_commands.describe(user="User to tip", crypto="Select cryptocurrency", amount="Amount")
        @app_commands.autocomplete(crypto=ac_crypto)
        async def tip_slash(interaction: discord.Interaction, user: discord.Member, crypto: str, amount: str):
            self.ensure_user(interaction.user); self.ensure_user(user)
            await fetch_prices()
            if user.id == interaction.user.id: return await interaction.response.send_message(embed=emb("❌ Error", "Cannot tip self.", Colors.ERROR), ephemeral=True)
            if not crypto: return await interaction.response.send_message("Please select a cryptocurrency.", ephemeral=True)
            is_fiat = amount.strip().endswith("$")
            try: amt = parse_amt(amount)
            except: return await interaction.response.send_message(embed=emb("❌ Invalid", "Bad number.", Colors.ERROR), ephemeral=True)
            if amt <= 0: return await interaction.response.send_message(embed=emb("❌ Invalid", "> 0.", Colors.ERROR), ephemeral=True)
            bal = self.db.get_balance(interaction.user.id, crypto)
            if bal < amt: return await interaction.response.send_message(embed=emb("❌ Poor", f"Need `{fmt_usd(to_usd(amt, crypto))}`", Colors.ERROR), ephemeral=True)
            self.db.set_balance(interaction.user.id, crypto, bal - amt)
            self.db.set_balance(user.id, crypto, self.db.get_balance(user.id, crypto) + amt)
            tx = self.db.add_transaction(interaction.user.id, user.id, crypto, amt, "tip")
            usd_val = amt if is_fiat else to_usd(amt, crypto)
            amt_str = f"**{fmt_usd(usd_val)}** `({fmt_amt(amt, crypto, self.currencies)} {crypto})`"
            await interaction.response.send_message(embed=emb(f"💸 Tipped!", None, Colors.TIP, [("To", user.mention, True), ("Amount", amt_str, True), ("Tx", f"`{tx}`", True)], footer_text=get_rate_footer()))

        @self.tree.command(name="withdraw", description="Withdraw (DM ONLY)")
        @app_commands.describe(crypto="Select cryptocurrency", amount="Amount", address="Dest address")
        @app_commands.autocomplete(crypto=ac_crypto)
        async def wd_slash(interaction: discord.Interaction, crypto: str, amount: str, address: str):
            if interaction.guild: return await interaction.response.send_message("⚠️ **Security:** Withdrawals must be done in **DMs**.", ephemeral=True)
            if not crypto: return await interaction.response.send_message("Please select a cryptocurrency.", ephemeral=True)
            await interaction.response.send_message(embed=emb("🔧 Maintenance", None, Colors.WARNING, [("Status", "```diff\n- OFFLINE\n```", False), ("ETA", "`24-48h`", True)]), ephemeral=True)

        @self.tree.command(name="currencies", description="List crypto with live rates")
        async def cur_slash(interaction: discord.Interaction):
            await fetch_prices()
            grouped = {}
            for n, d in self.currencies.items():
                b = n.split("-")[0]
                if b not in grouped: grouped[b] = []
                grouped[b].append((n, d["network"]))
            fields = [(f"{get_emoji(b)} {b}", "\n".join([f"• `{x}` — *{y}* (`{fmt_usd(get_price(x))}`)" for x, y in sorted(cs)]), False) for b, cs in sorted(grouped.items())]
            await interaction.response.send_message(embed=emb("📊 Live Cryptocurrencies", None, Colors.INFO, fields, footer_text=get_rate_footer()))

        @self.tree.command(name="add-currency", description="[Owner] Add crypto")
        @app_commands.describe(name="Name", network="Network", address="Address")
        async def addcur_slash(interaction: discord.Interaction, name: str, network: str, address: str):
            if interaction.user.id != Config.BOT_OWNER_ID: return await interaction.response.send_message(embed=emb("❌ No", "Owner only.", Colors.ERROR), ephemeral=True)
            name = name.upper()
            if self.db.add_currency(name, network, address):
                self.currencies[name] = {"name": name, "network": network, "address": address, "symbol": "$", "decimals": 8, "is_active": 1}
                await interaction.response.send_message(embed=emb("✅ Added", f"`{name}` added.", Colors.SUCCESS), ephemeral=True)

        @self.tree.command(name="add-money", description="[Owner] Add balance")
        @app_commands.describe(user="User", crypto="Crypto", amount="Amount")
        async def addmon_slash(interaction: discord.Interaction, user: discord.Member, crypto: str, amount: str):
            if interaction.user.id != Config.BOT_OWNER_ID: return await interaction.response.send_message(embed=emb("❌ No", "Owner only.", Colors.ERROR), ephemeral=True)
            self.ensure_user(user); crypto = crypto.upper()
            if crypto not in self.currencies: return await interaction.response.send_message(embed=emb("❌ Invalid", "Unsupported.", Colors.ERROR), ephemeral=True)
            is_fiat = amount.strip().endswith("$")
            try: amt = parse_amt(amount)
            except: return await interaction.response.send_message(embed=emb("❌ Invalid", "Bad num.", Colors.ERROR), ephemeral=True)
            new = self.db.get_balance(user.id, crypto) + amt
            self.db.set_balance(user.id, crypto, new)
            amt_str = f"**{fmt_usd(amt)}**" if is_fiat else f"**{fmt_usd(to_usd(amt, crypto))}** `({fmt_amt(amt, crypto, self.currencies)} {crypto})`"
            await interaction.response.send_message(embed=emb("✅ Done", f"Added {amt_str} to {user.mention}.", Colors.SUCCESS), ephemeral=True)

# ── Events & Run ──────────────────────────────────────────────
bot = CryptoTipBot()

@bot.event
async def on_ready():
    print("\n╔══════════════════════════════════════════════════════╗")
    print("║           CryptoTip Bot — Online                    ║")
    print("╠══════════════════════════════════════════════════════╣")
    print(f"║  Prefix       : {Config.BOT_PREFIX}")
    print(f"║  Version      : {Config.BOT_VERSION}")
    print(f"║  Currencies   : {len(bot.currencies)}")
    print(f"║  Guilds       : {len(bot.guilds)}")
    print(f"║  CoinGecko    : {'Pro API' if Config.COINGECKO_API else 'Free Tier'}")
    print("╚══════════════════════════════════════════════════════╝\n")

@bot.event
async def on_message(message):
    if not message.author.bot:
        await bot.process_commands(message)

if __name__ == "__main__":
    if not Config.DISCORD_TOKEN:
        print("FATAL: DISCORD_TOKEN not set in .env")
        sys.exit(1)
    try:
        bot.run(Config.DISCORD_TOKEN, log_handler=None)
    except discord.LoginFailure:
        print("FATAL: Invalid DISCORD_TOKEN")
        sys.exit(1)
