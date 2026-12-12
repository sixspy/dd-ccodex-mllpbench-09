"""仓储层。"""

from __future__ import annotations

import json
from datetime import datetime, timezone

from mllpbench.store.sqlite_store import SqliteStore


class OperatorRepo:
    def __init__(self, store: SqliteStore) -> None:
        self.store = store

    def by_login(self, login: str) -> dict | None:
        return self.store.fetchone("SELECT * FROM operators WHERE login = ?", (login,))


class SessionRepo:
    def __init__(self, store: SqliteStore) -> None:
        self.store = store

    def save(self, token: str, operator_id: int, expires_at: str) -> None:
        self.store.execute(
            "INSERT INTO sessions(token, operator_id, expires_at) VALUES (?,?,?)",
            (token, operator_id, expires_at),
        )

    def get(self, token: str) -> dict | None:
        return self.store.fetchone("SELECT * FROM sessions WHERE token = ?", (token,))

    def delete(self, token: str) -> None:
        self.store.execute("DELETE FROM sessions WHERE token = ?", (token,))


class PatientRepo:
    def __init__(self, store: SqliteStore) -> None:
        self.store = store

    def all_ids(self) -> set[str]:
        rows = self.store.fetchall("SELECT patient_id FROM patients")
        return {str(r["patient_id"]) for r in rows}

    def list(self, limit: int = 100) -> list[dict]:
        return self.store.fetchall("SELECT * FROM patients ORDER BY id LIMIT ?", (limit,))


class MessageRepo:
    def __init__(self, store: SqliteStore) -> None:
        self.store = store

    def insert(self, row: dict) -> int:
        # revision 采用原子子查询：同一事务内取 MAX(revision)+1 并写入，避免并发下
        # 先读后写拿到重复版本号。显式传入 row["revision"] 时以传入值为下限。
        explicit = int(row.get("revision", 1))
        cur = self.store.execute(
            """
            INSERT INTO messages (
                control_id, message_type, payload_text, route_profile,
                status, issues_json, byte_size, charset_code, charset_ok,
                char_count, revision, parent_id, created_at, updated_at
            ) VALUES (
                ?,?,?,?,?,?,?,?,?,?,
                MAX(?, COALESCE((SELECT MAX(revision) FROM messages WHERE control_id = ?), 0) + 1),
                ?,?,?
            )
            """,
            (
                row["control_id"],
                row["message_type"],
                row["payload_text"],
                row["route_profile"],
                row["status"],
                row.get("issues_json", "[]"),
                row.get("byte_size", 0),
                row.get("charset_code", "utf8_ok"),
                1 if row.get("charset_ok", True) else 0,
                row.get("char_count"),
                explicit,
                row["control_id"],
                row.get("parent_id"),
                row["created_at"],
                row["updated_at"],
            ),
        )
        return int(cur.lastrowid)

    def update_status(self, message_id: int, status: str) -> None:
        now = datetime.now(timezone.utc).isoformat()
        self.store.execute(
            "UPDATE messages SET status = ?, updated_at = ? WHERE id = ?",
            (status, now, message_id),
        )

    def list_by_status(self, status: str, limit: int = 50) -> list[dict]:
        return self.store.fetchall(
            "SELECT * FROM messages WHERE status = ? ORDER BY id DESC LIMIT ?",
            (status, limit),
        )

    def by_control_id(self, control_id: str) -> dict | None:
        return self.store.fetchone(
            "SELECT * FROM messages WHERE control_id = ? ORDER BY id DESC LIMIT 1",
            (control_id,),
        )

    def list_by_control_id(self, control_id: str) -> list[dict]:
        return self.store.fetchall(
            "SELECT * FROM messages WHERE control_id = ? ORDER BY id ASC",
            (control_id,),
        )

    def count_in_transit(self) -> int:
        row = self.store.fetchone(
            "SELECT COUNT(*) AS c FROM messages WHERE status = 'in_transit'"
        )
        return int(row["c"]) if row else 0

    def count(self, status: str | None = None) -> int:
        if status:
            row = self.store.fetchone(
                "SELECT COUNT(*) AS c FROM messages WHERE status = ?", (status,)
            )
        else:
            row = self.store.fetchone("SELECT COUNT(*) AS c FROM messages")
        return int(row["c"]) if row else 0

    def max_revision(self, control_id: str) -> int:
        row = self.store.fetchone(
            "SELECT MAX(revision) AS m FROM messages WHERE control_id = ?", (control_id,)
        )
        return int(row["m"]) if row and row["m"] is not None else 0


class QueueStatsRepo:
    def __init__(self, store: SqliteStore) -> None:
        self.store = store

    def snapshot(self) -> dict:
        row = self.store.fetchone("SELECT * FROM queue_stats WHERE id = 1")
        if row is None:
            data = {"depth": 0, "soft_limit": 500, "hard_limit": 800}
        else:
            data = dict(row)
        # 累计拒收以持久化拒收廊行数为准，避免热行 UPDATE 的写锁争用。
        data["rejected_total"] = self.rejected_total()
        return data

    def bump_depth(self, depth: int) -> None:
        self.store.execute(
            "INSERT INTO queue_stats(id, depth, soft_limit, hard_limit) VALUES (1,?,?,?) "
            "ON CONFLICT(id) DO UPDATE SET depth = excluded.depth",
            (depth, 500, 800),
        )

    def record_reject(self, duration_ms: float) -> None:
        """记录一次拒收耗时到进程内滑动窗口（不落库，避免热路径二次写事务）。"""
        self.store.latency.add(duration_ms)

    def rejected_total(self) -> int:
        """累计拒收以持久化的字符集拒收廊行数为准。"""
        row = self.store.fetchone(
            "SELECT COUNT(*) AS c FROM reject_corridor "
            "WHERE charset_code != '' AND charset_code != 'utf8_ok'"
        )
        return int(row["c"]) if row else 0

    def latency_stats(self, *, window: int = 2000) -> dict:
        samples = sorted(self.store.latency.snapshot()[-window:])
        total = self.rejected_total()
        if not samples:
            return {
                "rejected_total": total,
                "samples": 0,
                "median_ms": 0.0,
                "p95_ms": 0.0,
                "max_ms": 0.0,
            }
        n = len(samples)
        median = samples[n // 2] if n % 2 else (samples[n // 2 - 1] + samples[n // 2]) / 2
        p95_idx = min(n - 1, int(round(0.95 * (n - 1))))
        return {
            "rejected_total": total,
            "samples": n,
            "median_ms": round(median, 3),
            "p95_ms": round(samples[p95_idx], 3),
            "max_ms": round(samples[-1], 3),
        }


class RejectRepo:
    def __init__(self, store: SqliteStore) -> None:
        self.store = store

    def add(
        self,
        control_id: str,
        reason: str,
        detail: str = "",
        *,
        charset_code: str = "",
        byte_size: int = 0,
    ) -> int:
        now = datetime.now(timezone.utc).isoformat()
        cur = self.store.execute(
            "INSERT INTO reject_corridor(control_id, reason, detail, charset_code, byte_size, created_at) "
            "VALUES (?,?,?,?,?,?)",
            (control_id, reason, detail, charset_code, byte_size, now),
        )
        return int(cur.lastrowid)

    def recent(self, limit: int = 40) -> list[dict]:
        return self.store.fetchall(
            "SELECT * FROM reject_corridor ORDER BY id DESC LIMIT ?",
            (limit,),
        )

    def count(self) -> int:
        row = self.store.fetchone("SELECT COUNT(*) AS c FROM reject_corridor")
        return int(row["c"]) if row else 0


class QuarantineRepo:
    """乙路径：撕裂原始帧的独立冻结区。"""

    def __init__(self, store: SqliteStore) -> None:
        self.store = store

    def freeze(self, row: dict) -> int:
        now = datetime.now(timezone.utc).isoformat()
        cur = self.store.execute(
            """
            INSERT INTO torn_quarantine (
                control_id, version, payload_bytes, byte_size, charset_code,
                error_offset, torn_bytes, expected_bytes, reason, state,
                revision_of, created_at, updated_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                row["control_id"],
                int(row.get("version", 1)),
                row["payload_bytes"],
                row.get("byte_size", len(row["payload_bytes"])),
                row.get("charset_code", ""),
                row.get("error_offset"),
                int(row.get("torn_bytes", 0)),
                int(row.get("expected_bytes", 0)),
                row.get("reason", ""),
                row.get("state", "frozen"),
                row.get("revision_of"),
                now,
                now,
            ),
        )
        return int(cur.lastrowid)

    def latest_for_control(self, control_id: str) -> dict | None:
        return self.store.fetchone(
            "SELECT * FROM torn_quarantine WHERE control_id = ? ORDER BY id DESC LIMIT 1",
            (control_id,),
        )

    def list(self, limit: int = 40, state: str | None = None) -> list[dict]:
        cols = (
            "id, control_id, version, byte_size, charset_code, error_offset, "
            "torn_bytes, expected_bytes, reason, state, revision_of, created_at, updated_at"
        )
        if state:
            return self.store.fetchall(
                f"SELECT {cols} FROM torn_quarantine WHERE state = ? ORDER BY id DESC LIMIT ?",
                (state, limit),
            )
        return self.store.fetchall(
            f"SELECT {cols} FROM torn_quarantine ORDER BY id DESC LIMIT ?",
            (limit,),
        )

    def get_bytes(self, quarantine_id: int) -> dict | None:
        return self.store.fetchone(
            "SELECT * FROM torn_quarantine WHERE id = ?", (quarantine_id,)
        )

    def set_state(self, quarantine_id: int, state: str) -> None:
        now = datetime.now(timezone.utc).isoformat()
        self.store.execute(
            "UPDATE torn_quarantine SET state = ?, updated_at = ? WHERE id = ?",
            (state, now, quarantine_id),
        )

    def count(self) -> int:
        row = self.store.fetchone("SELECT COUNT(*) AS c FROM torn_quarantine")
        return int(row["c"]) if row else 0


def dumps_issues(issues: list[str]) -> str:
    return json.dumps(issues, ensure_ascii=False)