"""In-memory pantry inventory rules."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

MAX_NAME_LENGTH = 80
DEFAULT_EXPIRING_DAYS = 3


class InventoryError(ValueError):
    """Raised when an inventory operation cannot be completed."""


@dataclass(frozen=True)
class Item:
    """A named pantry item with a calendar expiry date."""

    name: str
    expires_on: date


def normalize_name(name: str) -> str:
    """Return a stripped item name, or raise if it is empty or too long."""
    cleaned = name.strip()
    if not cleaned:
        raise InventoryError("item name is required")
    if len(cleaned) > MAX_NAME_LENGTH:
        raise InventoryError(f"item name must be at most {MAX_NAME_LENGTH} characters")
    return cleaned


def parse_expiry(value: str) -> date:
    """Parse an ISO calendar date (YYYY-MM-DD)."""
    try:
        return date.fromisoformat(value)
    except ValueError as err:
        raise InventoryError(f"expiry date must be YYYY-MM-DD, got {value!r}") from err


class Inventory:
    """A collection of pantry items keyed by case-insensitive name."""

    def __init__(self, items: list[Item] | None = None) -> None:
        self._items: dict[str, Item] = {}
        for item in items or []:
            self.add(item.name, item.expires_on)

    def add(self, name: str, expires_on: date) -> Item:
        """Add an item. Duplicate names are rejected."""
        item = Item(name=normalize_name(name), expires_on=expires_on)
        key = item.name.casefold()
        if key in self._items:
            raise InventoryError(f"item already exists: {item.name}")
        self._items[key] = item
        return item

    def remove(self, name: str) -> Item:
        """Remove and return the named item."""
        cleaned = normalize_name(name)
        key = cleaned.casefold()
        try:
            return self._items.pop(key)
        except KeyError as err:
            raise InventoryError(f"item not found: {cleaned}") from err

    def list_items(self) -> list[Item]:
        """Return items sorted by expiry date, then name."""
        return sorted(
            self._items.values(), key=lambda item: (item.expires_on, item.name.casefold())
        )

    def expiring(self, today: date, within_days: int = DEFAULT_EXPIRING_DAYS) -> list[Item]:
        """Return items that expire on or before ``today + within_days``."""
        if within_days < 0:
            raise InventoryError("days must be zero or greater")
        try:
            deadline = today + timedelta(days=within_days)
        except OverflowError as err:
            raise InventoryError("days exceeds the supported date range") from err
        return [item for item in self.list_items() if item.expires_on <= deadline]
