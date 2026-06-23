"""
═════════════════════════════════════════════════════════════════
  CryptoTip Bot — Embed Builder
  Consistent, professional embed formatting
═════════════════════════════════════════════════════════════════
"""

import discord
from datetime import datetime
from typing import List, Optional, Dict, Any

from bot.config import Config


class Colors:
    """Centralized embed color palette."""

    PRIMARY = 0x00D4AA
    SUCCESS = 0x00C853
    ERROR = 0xFF1744
    WARNING = 0xFF9100
    INFO = 0x2979FF
    DEPOSIT = 0x7C4DFF
    WITHDRAW = 0xFF6D00
    TIP = 0x00E676
    OWNER = 0xFFD700
    DARK = 0x1A1A2E
    CARD = 0x16213E


class EmbedBuilder:
    """Factory class for building consistent Discord embeds."""

    FOOTER_TEXT = f"{Config.BOT_NAME} v{Config.BOT_VERSION} • Secure Crypto Tipping"
    FOOTER_ICON = (
        "https://cdn.discordapp.com/emojis/1086344586789515364.png"
    )

    @staticmethod
    def create(
        title: str,
        description: Optional[str] = None,
        color: int = Colors.PRIMARY,
        fields: Optional[List] = None,
        footer: Optional[str] = None,
        thumbnail: Optional[str] = None,
        author: Optional[Dict[str, str]] = None,
        image: Optional[str] = None,
    ) -> discord.Embed:
        """
        Create a standardized embed.

        Args:
            title: Embed title
            description: Embed description
            color: Embed color (use Colors class)
            fields: List of (name, value) or (name, value, inline) tuples
            footer: Custom footer text
            thumbnail: Thumbnail URL
            author: Dict with 'name' and optional 'icon' keys
            image: Image URL
        """
        embed = discord.Embed(
            title=title,
            description=description,
            color=color,
            timestamp=datetime.utcnow(),
        )

        if author:
            embed.set_author(
                name=author.get("name", ""),
                icon_url=author.get("icon"),
            )

        if fields:
            for field in fields:
                if len(field) == 2:
                    embed.add_field(name=field[0], value=field[1], inline=False)
                elif len(field) == 3:
                    embed.add_field(
                        name=field[0], value=field[1], inline=field[2]
                    )

        if thumbnail:
            embed.set_thumbnail(url=thumbnail)

        if image:
            embed.set_image(url=image)

        embed.set_footer(
            text=footer or EmbedBuilder.FOOTER_TEXT,
            icon_url=EmbedBuilder.FOOTER_ICON,
        )

        return embed

    @staticmethod
    def success(
        title: str,
        description: Optional[str] = None,
        fields: Optional[List] = None,
    ) -> discord.Embed:
        return EmbedBuilder.create(title, description, Colors.SUCCESS, fields)

    @staticmethod
    def error(
        title: str,
        description: Optional[str] = None,
        fields: Optional[List] = None,
    ) -> discord.Embed:
        return EmbedBuilder.create(title, description, Colors.ERROR, fields)

    @staticmethod
    def warning(
        title: str,
        description: Optional[str] = None,
        fields: Optional[List] = None,
    ) -> discord.Embed:
        return EmbedBuilder.create(title, description, Colors.WARNING, fields)

    @staticmethod
    def info(
        title: str,
        description: Optional[str] = None,
        fields: Optional[List] = None,
    ) -> discord.Embed:
        return EmbedBuilder.create(title, description, Colors.INFO, fields)
