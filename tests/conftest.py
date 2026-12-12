"""pytest 夹具。"""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
os.environ["MLLPBENCH_DB"] = str(ROOT / "data" / "test_mllpbench.sqlite")
os.environ["MLLPBENCH_FIXTURES"] = str(ROOT / "fixtures")
os.environ["PYTHONPATH"] = str(ROOT / "backend")

from mllpbench.app import app  # noqa: E402


@pytest.fixture()
def client(tmp_path, monkeypatch):
    db_file = tmp_path / "test.sqlite"
    monkeypatch.setenv("MLLPBENCH_DB", str(db_file))
    monkeypatch.setenv("MLLPBENCH_FIXTURES", str(ROOT / "fixtures"))
    from mllpbench.api import deps

    deps.get_store.cache_clear()
    with TestClient(app) as c:
        yield c
    deps.get_store.cache_clear()