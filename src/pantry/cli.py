"""Command-line interface for the pantry inventory."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable, Sequence
from datetime import date

from pantry.inventory import DEFAULT_EXPIRING_DAYS, InventoryError, Item, parse_expiry
from pantry.store import inventory_lock, load_inventory, save_inventory, store_path

TodayFn = Callable[[], date]


def main(argv: Sequence[str] | None = None, today: TodayFn | None = None) -> int:
    """Parse arguments, run the requested command, and return a process exit code."""
    parser = _build_parser()
    args = parser.parse_args(argv)
    clock = today or date.today
    handler: Callable[[argparse.Namespace, TodayFn], int] = args.handler
    try:
        return handler(args, clock)
    except InventoryError as err:
        print(err, file=sys.stderr)
        return 1


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pantry", description="Track pantry items and expiry dates."
    )
    subparsers = parser.add_subparsers(required=True)

    add_parser = subparsers.add_parser("add", help="add an item")
    add_parser.add_argument("name", help="item name")
    add_parser.add_argument("--expires", required=True, help="expiry date as YYYY-MM-DD")
    add_parser.set_defaults(handler=_cmd_add)

    list_parser = subparsers.add_parser("list", help="list every item")
    list_parser.set_defaults(handler=_cmd_list)

    expiring_parser = subparsers.add_parser("expiring", help="list items that expire soon")
    expiring_parser.add_argument(
        "--days",
        type=int,
        default=DEFAULT_EXPIRING_DAYS,
        help=f"include items expiring within this many days (default {DEFAULT_EXPIRING_DAYS})",
    )
    expiring_parser.set_defaults(handler=_cmd_expiring)

    remove_parser = subparsers.add_parser("remove", help="remove an item")
    remove_parser.add_argument("name", help="item name")
    remove_parser.set_defaults(handler=_cmd_remove)

    return parser


def _cmd_add(args: argparse.Namespace, today: TodayFn) -> int:
    del today
    path = store_path()
    with inventory_lock(path):
        inventory = load_inventory(path)
        item = inventory.add(args.name, parse_expiry(args.expires))
        save_inventory(path, inventory)
    print(f"added {item.name} (expires {item.expires_on.isoformat()})")
    return 0


def _cmd_list(args: argparse.Namespace, today: TodayFn) -> int:
    del args
    return _print_items(load_inventory(store_path()).list_items(), today())


def _cmd_expiring(args: argparse.Namespace, today: TodayFn) -> int:
    current = today()
    items = load_inventory(store_path()).expiring(current, args.days)
    return _print_items(items, current)


def _cmd_remove(args: argparse.Namespace, today: TodayFn) -> int:
    del today
    path = store_path()
    with inventory_lock(path):
        inventory = load_inventory(path)
        item = inventory.remove(args.name)
        save_inventory(path, inventory)
    print(f"removed {item.name}")
    return 0


def _print_items(items: list[Item], today: date) -> int:
    if not items:
        print("no items")
        return 0
    for item in items:
        print(f"{item.name}\t{item.expires_on.isoformat()}\t{_status(item, today)}")
    return 0


def _status(item: Item, today: date) -> str:
    if item.expires_on < today:
        return "expired"
    if item.expires_on == today:
        return "expires today"
    return "ok"
