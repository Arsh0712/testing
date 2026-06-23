"""
═════════════════════════════════════════════════════════════════
  CryptoTip Bot — Configuration
  All settings loaded from environment variables
═════════════════════════════════════════════════════════════════
"""

import os


class Config:
    """Centralized configuration from environment variables."""

    # ── Discord ────────────────────────────────────────────────
    DISCORD_TOKEN: str = os.getenv("DISCORD_TOKEN", "")

    # ── Bot Identity ───────────────────────────────────────────
    BOT_OWNER_ID: int = int(os.getenv("BOT_OWNER_ID", "0"))
    BOT_PREFIX: str = os.getenv("BOT_PREFIX", "!")
    BOT_NAME: str = os.getenv("BOT_NAME", "CryptoTip")
    BOT_VERSION: str = os.getenv("BOT_VERSION", "2.4.1")
    SUPPORT_SERVER: str = os.getenv("SUPPORT_SERVER", "discord.gg/cryptotip")

    # ── Database ───────────────────────────────────────────────
    DB_PATH: str = os.getenv("DB_PATH", "/data/cryptotip.db")

    # ── Logging ────────────────────────────────────────────────
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    # ── Security ───────────────────────────────────────────────
    ALLOWED_GUILDS: list = [
        int(g.strip())
        for g in os.getenv("ALLOWED_GUILDS", "").split(",")
        if g.strip().isdigit()
    ]

    # ── Validation ─────────────────────────────────────────────
    @classmethod
    def validate(cls) -> bool:
        """Check if required config values are present."""
        errors = []
        if not cls.DISCORD_TOKEN:
            errors.append("DISCORD_TOKEN is required")
        if not cls.BOT_OWNER_ID:
            errors.append("BOT_OWNER_ID is required")

        if errors:
            for err in errors:
                print(f"  ✗ {err}")
            return False
        return True
