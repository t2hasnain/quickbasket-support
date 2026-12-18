"""Setup tests for configuration and data loading."""

from __future__ import annotations

import json
from pathlib import Path

from copilot.config import store_today


def test_data_files_load() -> None:
    data_dir = Path("data")
    orders = json.loads((data_dir / "orders.json").read_text(encoding="utf-8"))
    products = json.loads((data_dir / "products.json").read_text(encoding="utf-8"))
    assert len(orders) == 25
    assert len(products) == 20


def test_store_today_from_env(monkeypatch) -> None:
    monkeypatch.setenv("STORE_TODAY", "2026-12-21")
    assert store_today() == "2026-12-21"
