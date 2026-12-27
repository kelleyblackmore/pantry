"""Tests for the pantry command-line interface."""

import os
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

from pantry.cli import main
from pantry.store import inventory_lock, load_inventory, save_inventory

TODAY = date(2026, 12, 27)


@pytest.fixture
def pantry_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("PANTRY_HOME", str(tmp_path))
    return tmp_path


def run_cli(*args: str) -> int:
    return main(args, today=lambda: TODAY)


def test_add_list_and_remove_item(pantry_home: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run_cli("add", "milk", "--expires", "2026-12-30") == 0
    assert run_cli("list") == 0
    listed = capsys.readouterr().out
    assert "milk" in listed
    assert "2026-12-30" in listed

    assert run_cli("remove", "milk") == 0
    assert run_cli("list") == 0
    assert "no items" in capsys.readouterr().out
    assert (pantry_home / "inventory.json").is_file()


def test_expiring_lists_only_soon_items(
    pantry_home: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    del pantry_home
    assert run_cli("add", "milk", "--expires", "2026-12-28") == 0
    assert run_cli("add", "rice", "--expires", "2027-06-01") == 0
    capsys.readouterr()

    assert run_cli("expiring", "--days", "3") == 0
    output = capsys.readouterr().out
    assert "milk" in output
    assert "rice" not in output


def test_add_rejects_bad_date(pantry_home: Path, capsys: pytest.CaptureFixture[str]) -> None:
    del pantry_home

    assert run_cli("add", "milk", "--expires", "tomorrow") == 1
    assert "YYYY-MM-DD" in capsys.readouterr().err


def test_remove_missing_item_fails(pantry_home: Path, capsys: pytest.CaptureFixture[str]) -> None:
    del pantry_home

    assert run_cli("remove", "milk") == 1
    assert "not found" in capsys.readouterr().err


def test_expiring_reports_date_overflow(
    pantry_home: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    del pantry_home

    assert run_cli("expiring", "--days", "3650000") == 1
    assert "supported date range" in capsys.readouterr().err


def test_list_reports_invalid_utf8(pantry_home: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (pantry_home / "inventory.json").write_bytes(b"\xff")

    assert run_cli("list") == 1
    assert "could not read inventory" in capsys.readouterr().err


def test_add_reports_invalid_home(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    home = tmp_path / "file"
    home.write_text("not a directory", encoding="utf-8")
    monkeypatch.setenv("PANTRY_HOME", str(home))

    assert run_cli("add", "milk", "--expires", "2026-12-30") == 1
    assert "could not lock inventory" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        (["add", "rice", "--expires", "2027-01-01"], ["eggs", "milk", "rice"]),
        (["remove", "milk"], ["eggs"]),
    ],
)
def test_updates_wait_for_transaction_lock(
    pantry_home: Path, command: list[str], expected: list[str]
) -> None:
    path = pantry_home / "inventory.json"
    assert run_cli("add", "milk", "--expires", "2026-12-30") == 0
    env = os.environ.copy()
    env["PYTHONPATH"] = str(Path(__file__).resolve().parents[1] / "src")
    code = "import sys; from pantry.cli import main; print('ready', flush=True); sys.exit(main())"

    process = None
    try:
        with inventory_lock(path):
            process = subprocess.Popen(  # noqa: S603
                [sys.executable, "-c", code, *command],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                env=env,
            )
            assert process.stdout is not None
            assert process.stdout.readline().strip() == "ready"
            with pytest.raises(subprocess.TimeoutExpired):
                process.wait(timeout=0.5)
            inventory = load_inventory(path)
            inventory.add("eggs", date(2026, 12, 29))
            save_inventory(path, inventory)
        stdout, stderr = process.communicate(timeout=10)
        assert process.returncode == 0, (stdout, stderr)
    finally:
        if process is not None:
            if process.poll() is None:
                process.kill()
            process.communicate()
    assert sorted(item.name for item in load_inventory(path).list_items()) == expected
