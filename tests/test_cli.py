"""Tests for the pantry command-line interface."""

from datetime import date
from pathlib import Path

import pytest

from pantry.cli import main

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
