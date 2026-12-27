"""Tests for JSON inventory persistence."""

from datetime import date
from pathlib import Path

import pytest

from pantry.inventory import Inventory
from pantry.store import StoreError, load_inventory, save_inventory


def test_missing_file_loads_as_empty_inventory(tmp_path: Path) -> None:
    inventory = load_inventory(tmp_path / "inventory.json")

    assert inventory.list_items() == []


def test_round_trip_preserves_items(tmp_path: Path) -> None:
    path = tmp_path / "nested" / "inventory.json"
    inventory = Inventory()
    inventory.add("milk", date(2026, 12, 30))

    save_inventory(path, inventory)
    loaded = load_inventory(path)

    items = loaded.list_items()
    assert len(items) == 1
    assert items[0].name == "milk"
    assert items[0].expires_on == date(2026, 12, 30)


def test_corrupt_json_fails_loudly(tmp_path: Path) -> None:
    path = tmp_path / "inventory.json"
    path.write_text("{not json", encoding="utf-8")

    with pytest.raises(StoreError, match="could not read inventory"):
        load_inventory(path)


def test_invalid_utf8_fails_loudly(tmp_path: Path) -> None:
    path = tmp_path / "inventory.json"
    path.write_bytes(b"\xff")

    with pytest.raises(StoreError, match="could not read inventory"):
        load_inventory(path)


def test_save_reports_directory_creation_failure(tmp_path: Path) -> None:
    parent = tmp_path / "file"
    parent.write_text("not a directory", encoding="utf-8")

    with pytest.raises(StoreError, match="could not write inventory"):
        save_inventory(parent / "inventory.json", Inventory())


def test_invalid_shape_fails_loudly(tmp_path: Path) -> None:
    path = tmp_path / "inventory.json"
    path.write_text('{"items": "milk"}', encoding="utf-8")

    with pytest.raises(StoreError, match="items list"):
        load_inventory(path)
