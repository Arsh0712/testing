"""
═════════════════════════════════════════════════════════════════
  CryptoTip Bot — Database Manager
  SQLite database for all persistent storage
═════════════════════════════════════════════════════════════════
"""

import sqlite3
from datetime import datetime
from typing import Dict, List, Optional
from loguru import logger

from bot.config import Config

# ═══════════════════════════════════════════════════════════════
#  Default Currencies
# ═══════════════════════════════════════════════════════════════
DEFAULT_CURRENCIES = {
    "LTC": {
        "network": "Litecoin",
        "address": "LhdpCbbxsqLtF7jssTGLWLYBKsnSgjTk3x",
        "symbol": "Ł",
        "decimals": 8,
        "icon": "litecoin",
    },
    "SOL": {
        "network": "Solana",
        "address": "4i7hn4miHGiMFSceM5KfEc21VRwZ7AKAC5vFpds4GFv2",
        "symbol": "◎",
        "decimals": 9,
        "icon": "solana",
    },
    "USDT-BSC": {
        "network": "BNB Smart Chain",
        "address": "0xD21Db04f0895C8a715775796dAD28DA3c1c0c811",
        "symbol": "₮",
        "decimals": 6,
        "icon": "tether",
    },
    "USDT-POLY": {
        "network": "Polygon",
        "address": "0xD21Db04f0895C8a715775796dAD28DA3c1c0c811",
        "symbol": "₮",
        "decimals": 6,
        "icon": "tether",
    },
    "USDT-SOL": {
        "network": "Solana",
        "address": "4i7hn4miHGiMFSceM5KfEc21VRwZ7AKAC5vFpds4GFv2",
        "symbol": "₮",
        "decimals": 6,
        "icon": "tether",
    },
    "USDT-TRX": {
        "network": "Tron",
        "address": "TPjMrQuDe5VwbLa6H3A7PwYak1g9JfnW5s",
        "symbol": "₮",
        "decimals": 6,
        "icon": "tether",
    },
    "USDT-ETH": {
        "network": "Ethereum",
        "address": "0xD21Db04f0895C8a715775796dAD28DA3c1c0c811",
        "symbol": "₮",
        "decimals": 6,
        "icon": "tether",
    },
    "ETH": {
        "network": "Ethereum",
        "address": "0xD21Db04f0895C8a715775796dAD28DA3c1c0c811",
        "symbol": "Ξ",
        "decimals": 18,
        "icon": "ethereum",
    },
    "BTC": {
        "network": "Bitcoin",
        "address": "bc1qhsrsqrvy4k9pxuyktn9xz7w8dt092lzd5xjeqs",
        "symbol": "₿",
        "decimals": 8,
        "icon": "bitcoin",
    },
    "BNB": {
        "network": "BNB Smart Chain",
        "address": "0xD21Db04f0895C8a715775796dAD28DA3c1c0c811",
        "symbol": "◆",
        "decimals": 18,
        "icon": "bnb",
    },
}


class Database:
    """SQLite database manager with all CRUD operations."""

    def __init__(self):
        self.db_path = Config.DB_PATH
        self._init_db()
        logger.info(f"Database initialized at {self.db_path}")

    def _get_conn(self) -> sqlite3.Connection:
        """Get a new database connection."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def _init_db(self):
        """Create all tables and seed default data."""
        conn = self._get_conn()
        c = conn.cursor()

        c.execute(
            """CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                display_name TEXT,
                created_at TEXT,
                privacy_mode INTEGER DEFAULT 0,
                total_tips_sent REAL DEFAULT 0,
                total_tips_received REAL DEFAULT 0
            )"""
        )

        c.execute(
            """CREATE TABLE IF NOT EXISTS balances (
                user_id INTEGER,
                currency TEXT,
                amount REAL DEFAULT 0,
                PRIMARY KEY (user_id, currency),
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )"""
        )

        c.execute(
            """CREATE TABLE IF NOT EXISTS currencies (
                name TEXT PRIMARY KEY,
                network TEXT,
                address TEXT,
                symbol TEXT,
                decimals INTEGER,
                icon TEXT,
                is_active INTEGER DEFAULT 1,
                added_at TEXT,
                added_by INTEGER
            )"""
        )

        c.execute(
            """CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tx_hash TEXT UNIQUE,
                from_user INTEGER,
                to_user INTEGER,
                currency TEXT,
                amount REAL,
                tx_type TEXT,
                status TEXT DEFAULT 'completed',
                timestamp TEXT,
                details TEXT,
                metadata TEXT
            )"""
        )

        c.execute(
            """CREATE TABLE IF NOT EXISTS deposits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                currency TEXT,
                tx_hash TEXT,
                amount REAL,
                confirmations INTEGER DEFAULT 0,
                required_confirmations INTEGER DEFAULT 3,
                status TEXT DEFAULT 'pending',
                timestamp TEXT
            )"""
        )

        # Seed default currencies on first run
        c.execute("SELECT COUNT(*) FROM currencies")
        if c.fetchone()[0] == 0:
            for name, data in DEFAULT_CURRENCIES.items():
                c.execute(
                    """INSERT OR IGNORE INTO currencies
                       (name, network, address, symbol, decimals, icon, is_active, added_at, added_by)
                       VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?)""",
                    (
                        name,
                        data["network"],
                        data["address"],
                        data["symbol"],
                        data["decimals"],
                        data["icon"],
                        datetime.utcnow().isoformat(),
                        Config.BOT_OWNER_ID,
                    ),
                )
            logger.info(f"Seeded {len(DEFAULT_CURRENCIES)} default currencies")

        conn.commit()
        conn.close()

    # ══════════════════════════════════════════════════════════
    #  User Operations
    # ══════════════════════════════════════════════════════════

    def get_user(self, user_id: int) -> Optional[Dict]:
        conn = self._get_conn()
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        user = c.fetchone()
        conn.close()
        return dict(user) if user else None

    def create_user(self, user_id: int, username: str, display_name: str):
        conn = self._get_conn()
        c = conn.cursor()
        c.execute(
            """INSERT OR IGNORE INTO users (user_id, username, display_name, created_at)
               VALUES (?, ?, ?, ?)""",
            (user_id, username, display_name, datetime.utcnow().isoformat()),
        )
        conn.commit()
        conn.close()

    def update_user(self, user_id: int, username: str, display_name: str):
        conn = self._get_conn()
        c = conn.cursor()
        c.execute(
            "UPDATE users SET username = ?, display_name = ? WHERE user_id = ?",
            (username, display_name, user_id),
        )
        conn.commit()
        conn.close()

    # ══════════════════════════════════════════════════════════
    #  Balance Operations
    # ══════════════════════════════════════════════════════════

    def get_balance(self, user_id: int, currency: str) -> float:
        conn = self._get_conn()
        c = conn.cursor()
        c.execute(
            "SELECT amount FROM balances WHERE user_id = ? AND currency = ?",
            (user_id, currency.upper()),
        )
        result = c.fetchone()
        conn.close()
        return result["amount"] if result else 0.0

    def set_balance(self, user_id: int, currency: str, amount: float):
        conn = self._get_conn()
        c = conn.cursor()
        c.execute(
            """INSERT OR REPLACE INTO balances (user_id, currency, amount)
               VALUES (?, ?, ?)""",
            (user_id, currency.upper(), amount),
        )
        conn.commit()
        conn.close()

    def get_all_balances(self, user_id: int) -> Dict[str, float]:
        conn = self._get_conn()
        c = conn.cursor()
        c.execute(
            "SELECT currency, amount FROM balances WHERE user_id = ? AND amount > 0",
            (user_id,),
        )
        results = c.fetchall()
        conn.close()
        return {row["currency"]: row["amount"] for row in results}

    # ══════════════════════════════════════════════════════════
    #  Currency Operations
    # ══════════════════════════════════════════════════════════

    def get_all_currencies(self) -> Dict[str, Dict]:
        conn = self._get_conn()
        c = conn.cursor()
        c.execute("SELECT * FROM currencies WHERE is_active = 1")
        results = c.fetchall()
        conn.close()
        return {row["name"]: dict(row) for row in results}

    def get_currency(self, name: str) -> Optional[Dict]:
        conn = self._get_conn()
        c = conn.cursor()
        c.execute(
            "SELECT * FROM currencies WHERE name = ? AND is_active = 1",
            (name.upper(),),
        )
        result = c.fetchone()
        conn.close()
        return dict(result) if result else None

    def add_currency(self, name: str, network: str, address: str, added_by: int) -> bool:
        conn = self._get_conn()
        c = conn.cursor()
        try:
            c.execute(
                """INSERT INTO currencies
                   (name, network, address, symbol, decimals, icon, is_active, added_at, added_by)
                   VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?)""",
                (
                    name.upper(),
                    network,
                    address,
                    "$",
                    8,
                    "generic",
                    datetime.utcnow().isoformat(),
                    added_by,
                ),
            )
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False
        finally:
            conn.close()

    def remove_currency(self, name: str) -> bool:
        conn = self._get_conn()
        c = conn.cursor()
        c.execute("UPDATE currencies SET is_active = 0 WHERE name = ?", (name.upper(),))
        affected = c.rowcount
        conn.commit()
        conn.close()
        return affected > 0

    # ══════════════════════════════════════════════════════════
    #  Transaction Operations
    # ══════════════════════════════════════════════════════════

    def add_transaction(
        self,
        from_user: int,
        to_user: int,
        currency: str,
        amount: float,
        tx_type: str,
        details: str = "",
        metadata: str = "",
    ) -> str:
        conn = self._get_conn()
        c = conn.cursor()
        tx_hash = (
            f"CTP-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}-{from_user % 10000}"
        )
        c.execute(
            """INSERT INTO transactions
               (tx_hash, from_user, to_user, currency, amount, tx_type, timestamp, details, metadata)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                tx_hash,
                from_user,
                to_user,
                currency.upper(),
                amount,
                tx_type,
                datetime.utcnow().isoformat(),
                details,
                metadata,
            ),
        )
        conn.commit()
        conn.close()
        return tx_hash

    def get_user_transactions(self, user_id: int, limit: int = 10) -> List[Dict]:
        conn = self._get_conn()
        c = conn.cursor()
        c.execute(
            """SELECT * FROM transactions
               WHERE from_user = ? OR to_user = ?
               ORDER BY timestamp DESC LIMIT ?""",
            (user_id, user_id, limit),
        )
        results = c.fetchall()
        conn.close()
        return [dict(row) for row in results]

    # ══════════════════════════════════════════════════════════
    #  Aggregate Queries
    # ══════════════════════════════════════════════════════════

    def get_total_users(self) -> int:
        conn = self._get_conn()
        c = conn.cursor()
        c.execute("SELECT COUNT(*) FROM users")
        count = c.fetchone()[0]
        conn.close()
        return count

    def get_total_transactions(self) -> int:
        conn = self._get_conn()
        c = conn.cursor()
        c.execute("SELECT COUNT(*) FROM transactions")
        count = c.fetchone()[0]
        conn.close()
        return count

    def get_total_volume(self) -> float:
        conn = self._get_conn()
        c = conn.cursor()
        c.execute("SELECT COALESCE(SUM(amount), 0) FROM transactions")
        total = c.fetchone()[0]
        conn.close()
        return total

    def get_top_holders(self, currency: str, limit: int = 10) -> List[Dict]:
        conn = self._get_conn()
        c = conn.cursor()
        c.execute(
            """SELECT b.user_id, u.username, u.display_name, b.amount
               FROM balances b
               JOIN users u ON b.user_id = u.user_id
               WHERE b.currency = ? AND b.amount > 0
               ORDER BY b.amount DESC LIMIT ?""",
            (currency.upper(), limit),
        )
        results = c.fetchall()
        conn.close()
        return [dict(row) for row in results]
