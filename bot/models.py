"""
═════════════════════════════════════════════════════════════════
  CryptoTip Bot — Data Models
  Typed data structures for type safety
═════════════════════════════════════════════════════════════════
"""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any


@dataclass
class User:
    """Represents a registered user in the database."""

    user_id: int
    username: str
    display_name: str
    created_at: str
    privacy_mode: int = 0
    total_tips_sent: float = 0.0
    total_tips_received: float = 0.0

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "User":
        return cls(
            user_id=data["user_id"],
            username=data["username"],
            display_name=data["display_name"],
            created_at=data["created_at"],
            privacy_mode=data.get("privacy_mode", 0),
            total_tips_sent=data.get("total_tips_sent", 0.0),
            total_tips_received=data.get("total_tips_received", 0.0),
        )


@dataclass
class Currency:
    """Represents a supported cryptocurrency."""

    name: str
    network: str
    address: str
    symbol: str
    decimals: int
    icon: str
    is_active: int = 1
    added_at: Optional[str] = None
    added_by: Optional[int] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Currency":
        return cls(
            name=data["name"],
            network=data["network"],
            address=data["address"],
            symbol=data["symbol"],
            decimals=data["decimals"],
            icon=data.get("icon", "generic"),
            is_active=data.get("is_active", 1),
            added_at=data.get("added_at"),
            added_by=data.get("added_by"),
        )


@dataclass
class Transaction:
    """Represents a transaction record."""

    id: Optional[int]
    tx_hash: str
    from_user: int
    to_user: int
    currency: str
    amount: float
    tx_type: str
    status: str = "completed"
    timestamp: Optional[str] = None
    details: Optional[str] = None
    metadata: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Transaction":
        return cls(
            id=data.get("id"),
            tx_hash=data["tx_hash"],
            from_user=data["from_user"],
            to_user=data["to_user"],
            currency=data["currency"],
            amount=data["amount"],
            tx_type=data["tx_type"],
            status=data.get("status", "completed"),
            timestamp=data.get("timestamp"),
            details=data.get("details"),
            metadata=data.get("metadata"),
        )

    @property
    def is_outgoing(self, user_id: int) -> bool:
        return self.from_user == user_id

    @property
    def is_incoming(self, user_id: int) -> bool:
        return self.to_user == user_id


@dataclass
class BalanceEntry:
    """A single balance entry for a user."""

    currency: str
    amount: float

    @classmethod
    def from_dict(cls, currency: str, amount: float) -> "BalanceEntry":
        return cls(currency=currency, amount=amount)
