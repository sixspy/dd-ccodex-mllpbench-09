"""冷启动种子。"""

from __future__ import annotations

import json
from pathlib import Path

from mllpbench.security.auth import hash_password
from mllpbench.store.schema import SCHEMA_SQL
from mllpbench.store.sqlite_store import SqliteStore


def apply_schema(store: SqliteStore) -> None:
    store.connect().executescript(SCHEMA_SQL)
    store.connect().commit()
    migrate_schema(store)


# 旧库缺列时按此表补齐（CREATE TABLE IF NOT EXISTS 不会给已存在的表加列）。
_MESSAGE_COLUMNS = {
    "charset_code": "TEXT NOT NULL DEFAULT 'utf8_ok'",
    "charset_ok": "INTEGER NOT NULL DEFAULT 1",
    "char_count": "INTEGER",
    "revision": "INTEGER NOT NULL DEFAULT 1",
    "parent_id": "INTEGER",
}
_REJECT_COLUMNS = {
    "charset_code": "TEXT NOT NULL DEFAULT ''",
    "byte_size": "INTEGER NOT NULL DEFAULT 0",
}
_QUEUE_COLUMNS: dict[str, str] = {}


def _existing_columns(store: SqliteStore, table: str) -> set[str]:
    rows = store.fetchall(f"PRAGMA table_info({table})")
    return {str(row["name"]) for row in rows}


def _add_missing(store: SqliteStore, table: str, columns: dict[str, str]) -> None:
    have = _existing_columns(store, table)
    for name, decl in columns.items():
        if name not in have:
            store.execute(f"ALTER TABLE {table} ADD COLUMN {name} {decl}")


def migrate_schema(store: SqliteStore) -> None:
    _add_missing(store, "messages", _MESSAGE_COLUMNS)
    _add_missing(store, "reject_corridor", _REJECT_COLUMNS)
    _add_missing(store, "queue_stats", _QUEUE_COLUMNS)


def seed_operators(store: SqliteStore) -> None:
    row = store.fetchone("SELECT id FROM operators WHERE login = ?", ("mllp01",))
    if row is not None:
        return
    store.execute(
        """
        INSERT INTO operators(login, password_hash, display_name, role)
        VALUES (?,?,?,?)
        """,
        ("mllp01", hash_password("mllp01"), "接口机值班员", "operator"),
    )


def seed_patients(store: SqliteStore, fixtures_dir: Path) -> None:
    path = fixtures_dir / "patients.json"
    if not path.is_file():
        return
    payload = json.loads(path.read_text(encoding="utf-8"))
    for item in payload:
        exists = store.fetchone("SELECT id FROM patients WHERE patient_id = ?", (item["patient_id"],))
        if exists:
            continue
        store.execute(
            "INSERT INTO patients(patient_id, display_name, ward) VALUES (?,?,?)",
            (item["patient_id"], item["display_name"], item.get("ward", "")),
        )


def seed_archive_samples(store: SqliteStore, fixtures_dir: Path) -> None:
    manifest = fixtures_dir / "archive_manifest.json"
    if not manifest.is_file():
        return
    rows = json.loads(manifest.read_text(encoding="utf-8"))
    for row in rows:
        dup = store.fetchone("SELECT id FROM archive_ledger WHERE control_id = ?", (row["control_id"],))
        if dup:
            continue
        text_path = fixtures_dir / row["file"]
        payload = text_path.read_text(encoding="utf-8")
        store.execute(
            """
            INSERT INTO archive_ledger(control_id, message_type, payload_text, byte_size, archived_at)
            VALUES (?,?,?,?,?)
            """,
            (
                row["control_id"],
                row["message_type"],
                payload,
                len(payload.encode("utf-8")),
                row["archived_at"],
            ),
        )


def seed_queue_stats(store: SqliteStore) -> None:
    store.execute(
        "INSERT OR IGNORE INTO queue_stats(id, depth, soft_limit, hard_limit) VALUES (1, 0, 500, 800)"
    )


def bootstrap_store(store: SqliteStore, fixtures_dir: Path) -> None:
    apply_schema(store)
    seed_operators(store)
    seed_patients(store, fixtures_dir)
    seed_archive_samples(store, fixtures_dir)
    seed_queue_stats(store)