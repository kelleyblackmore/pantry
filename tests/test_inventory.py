"""Tests for pantry inventory rules."""

from datetime import date, timedelta

import pytest

from pantry.inventory import Inventory, InventoryError, parse_expiry

TODAY = date(2026, 12, 27)


def test_add_and_list_sorts_by_expiry_then_name() -> None:
    inventory = Inventory()

    inventory.add("yogurt", date(2026, 12, 29))
    inventory.add("milk", date(2026, 12, 28))
    inventory.add("apples", date(2026, 12, 28))

    names = [item.name for item in inventory.list_items()]
    assert names == ["apples", "milk", "yogurt"]


def test_add_rejects_duplicate_names_ignoring_case() -> None:
    inventory = Inventory()
    inventory.add("Milk", TODAY)

    with pytest.raises(InventoryError, match="already exists"):
        inventory.add("milk", TODAY + timedelta(days=1))


def test_add_rejects_blank_name() -> None:
    inventory = Inventory()

    with pytest.raises(InventoryError, match="name is required"):
        inventory.add("   ", TODAY)


def test_remove_missing_item_fails() -> None:
    inventory = Inventory()

    with pytest.raises(InventoryError, match="not found"):
        inventory.remove("milk")


def test_remove_deletes_the_named_item() -> None:
    inventory = Inventory()
    inventory.add("milk", TODAY)
    inventory.add("eggs", TODAY)

    removed = inventory.remove("MILK")

    assert removed.name == "milk"
    assert [item.name for item in inventory.list_items()] == ["eggs"]


@pytest.mark.parametrize(
    ("expires_on", "within_days", "included"),
    [
        (TODAY - timedelta(days=1), 3, True),
        (TODAY, 0, True),
        (TODAY + timedelta(days=3), 3, True),
        (TODAY + timedelta(days=4), 3, False),
    ],
)
def test_expiring_includes_boundary_dates(
    expires_on: date, within_days: int, included: bool
) -> None:
    inventory = Inventory()
    inventory.add("milk", expires_on)

    names = [item.name for item in inventory.expiring(TODAY, within_days)]

    assert ("milk" in names) is included


def test_expiring_rejects_negative_days() -> None:
    inventory = Inventory()

    with pytest.raises(InventoryError, match="zero or greater"):
        inventory.expiring(TODAY, -1)


@pytest.mark.parametrize("days", [1, 1_000_000_000])
def test_expiring_rejects_date_overflow(days: int) -> None:
    with pytest.raises(InventoryError, match="supported date range"):
        Inventory().expiring(date.max, days)


def test_expiring_accepts_date_max_boundary() -> None:
    inventory = Inventory()
    inventory.add("milk", date.max)

    assert inventory.expiring(date.max, 0) == inventory.list_items()


def test_parse_expiry_rejects_non_iso_dates() -> None:
    with pytest.raises(InventoryError, match="YYYY-MM-DD"):
        parse_expiry("12/30/2026")
