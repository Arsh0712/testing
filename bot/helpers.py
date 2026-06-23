"""
═════════════════════════════════════════════════════════════════
  CryptoTip Bot — Helper Utilities
  Formatting, validation, and misc helpers
═════════════════════════════════════════════════════════════════
"""

from typing import Dict


CURRENCY_EMOJIS = {
    "BTC": "₿",
    "ETH": "Ξ",
    "LTC": "Ł",
    "SOL": "◎",
    "BNB": "◆",
    "USDT": "₮",
    "USDC": "💲",
    "XRP": "✕",
    "DOGE": "Ð",
    "ADA": "₳",
    "MATIC": "⬡",
    "AVAX": "▲",
    "DOT": "●",
    "TRX": "⟁",
}


def get_currency_emoji(currency: str) -> str:
    """Get the emoji/symbol for a currency."""
    base = currency.split("-")[0].upper()
    return CURRENCY_EMOJIS.get(base, "💰")


def format_amount(amount: float, currency: str, currencies: Dict) -> str:
    """
    Format a crypto amount with proper decimal places.

    Args:
        amount: The numeric amount
        currency: Currency ticker (e.g. 'BTC', 'USDT-BSC')
        currencies: Dict of all currency configs

    Returns:
        Formatted string like '0.001' or '1.5'
    """
    curr = currencies.get(currency.upper(), {})
    decimals = curr.get("decimals", 8)

    if decimals <= 2:
        return f"{amount:,.{decimals}f}"
    elif decimals <= 6:
        formatted = f"{amount:.{decimals}f}"
        return formatted.rstrip("0").rstrip(".") if "." in formatted else formatted
    else:
        formatted = f"{amount:.8f}"
        return formatted.rstrip("0").rstrip(".") if "." in formatted else formatted


def is_valid_address(address: str) -> bool:
    """Basic address validation."""
    if not address or len(address) < 10 or len(address) > 200:
        return False
    # Basic character check
    allowed = set("0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ")
    return all(c in allowed for c in address)


def parse_amount(amount_str: str) -> float:
    """
    Parse a user-provided amount string.

    Args:
        amount_str: String like '0.001', '1,500.5', '1k'

    Returns:
        Parsed float

    Raises:
        ValueError: If the string cannot be parsed
    """
    cleaned = amount_str.strip().replace(",", "")

    # Handle 'k' suffix (thousands)
    if cleaned.lower().endswith("k"):
        cleaned = cleaned[:-1]
        return float(cleaned) * 1000

    # Handle 'm' suffix (millions)
    if cleaned.lower().endswith("m"):
        cleaned = cleaned[:-1]
        return float(cleaned) * 1_000_000

    return float(cleaned)


def truncate_address(address: str, start: int = 8, end: int = 6) -> str:
    """Truncate an address for display."""
    if len(address) <= start + end + 3:
        return address
    return f"{address[:start]}...{address[-end:]}"


def format_uptime(delta) -> str:
    """Format a timedelta into a human-readable uptime string."""
    days = delta.days
    hours, remainder = divmod(delta.seconds, 3600)
    minutes, seconds = divmod(remainder, 60)

    parts = []
    if days:
        parts.append(f"{days}d")
    if hours:
        parts.append(f"{hours}h")
    if minutes:
        parts.append(f"{minutes}m")
    if not parts:
        parts.append(f"{seconds}s")

    return " ".join(parts)
