"""消息落地册写入。"""

from __future__ import annotations

from datetime import datetime, timezone

from mllpbench.ledger.status_codes import BATCH_PENDING, IN_TRANSIT, LANDED, REJECTED
from mllpbench.store.repos import MessageRepo
from mllpbench.store.sqlite_store import SqliteStore


class LandingBook:
    def __init__(self, store: SqliteStore) -> None:
        self.store = store
        self.messages = MessageRepo(store)

    def record_inbound(
        self,
        *,
        control_id: str,
        message_type: str,
        payload_text: str,
        route_profile: str,
        status: str = IN_TRANSIT,
        issues_json: str = "[]",
        charset_code: str = "utf8_ok",
        charset_ok: bool = True,
        char_count: int | None = None,
        revision: int = 1,
        parent_id: int | None = None,
    ) -> int:
        now = datetime.now(timezone.utc).isoformat()
        return self.messages.insert(
            {
                "control_id": control_id,
                "message_type": message_type,
                "payload_text": payload_text,
                "route_profile": route_profile,
                "status": status,
                "issues_json": issues_json,
                "byte_size": len(payload_text.encode("utf-8")),
                "charset_code": charset_code,
                "charset_ok": charset_ok,
                "char_count": char_count,
                "revision": revision,
                "parent_id": parent_id,
                "created_at": now,
                "updated_at": now,
            }
        )

    def promote_landed(self, message_id: int) -> None:
        self.messages.update_status(message_id, LANDED)

    def move_reject(self, message_id: int) -> None:
        self.messages.update_status(message_id, REJECTED)

    def mark_batch_pending(self, message_id: int) -> None:
        self.messages.update_status(message_id, BATCH_PENDING)

    def list_in_transit(self, limit: int = 50) -> list[dict]:
        return self.messages.list_by_status(IN_TRANSIT, limit=limit)

    def by_control(self, control_id: str) -> dict | None:
        return self.messages.by_control_id(control_id)