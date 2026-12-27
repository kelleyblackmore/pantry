"""Load and save the pantry inventory as JSON."""

from __future__ import annotations

import json
import os
import sys
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from pantry.inventory import Inventory, InventoryError, Item, parse_expiry

if sys.platform == "win32":
    import msvcrt
else:
    import fcntl

STORE_FILENAME = "inventory.json"
HOME_ENV = "PANTRY_HOME"


class StoreError(InventoryError):
    """Raised when the inventory file cannot be read or written."""


def store_path() -> Path:
    """Return the inventory file path from PANTRY_HOME or the user home folder."""
    configured = os.environ.get(HOME_ENV)
    root = Path(configured) if configured else Path.home() / ".pantry"
    return root / STORE_FILENAME


def load_inventory(path: Path) -> Inventory:
    """Load inventory from ``path``. A missing file is an empty inventory."""
    if not path.exists():
        return Inventory()
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as err:
        raise StoreError(f"could not read inventory from {path}") from err
    return Inventory(_items_from_json(raw, path))


@contextmanager
def inventory_lock(path: Path) -> Iterator[None]:
    """Lock the inventory across a complete read-modify-write transaction."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with (path.parent / f".{path.name}.lock").open("a+b") as handle:
            if sys.platform == "win32":
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK, 1)
            else:
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                if sys.platform == "win32":
                    handle.seek(0)
                    msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
                else:
                    fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
    except OSError as err:
        raise StoreError(f"could not lock inventory at {path}") from err


def save_inventory(path: Path, inventory: Inventory) -> None:
    """Write inventory to ``path`` using a replace-in-place temp file."""
    payload = {
        "items": [
            {"name": item.name, "expires_on": item.expires_on.isoformat()}
            for item in inventory.list_items()
        ]
    }
    encoded = json.dumps(payload, indent=2) + "\n"
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=".inventory-",
            suffix=".tmp",
            delete=False,
        ) as handle:
            handle.write(encoded)
            temp_name = handle.name
        Path(temp_name).replace(path)
    except OSError as err:
        raise StoreError(f"could not write inventory to {path}") from err


def _items_from_json(raw: object, path: Path) -> list[Item]:
    if not isinstance(raw, dict) or not isinstance(raw.get("items"), list):
        raise StoreError(f"inventory file {path} must contain an items list")
    items: list[Item] = []
    for index, entry in enumerate(raw["items"]):
        if not isinstance(entry, dict):
            raise StoreError(f"inventory file {path} has a non-object item at index {index}")
        name = entry.get("name")
        expires_on = entry.get("expires_on")
        if not isinstance(name, str) or not isinstance(expires_on, str):
            raise StoreError(f"inventory file {path} has an invalid item at index {index}")
        items.append(Item(name=name, expires_on=parse_expiry(expires_on)))
    return items
