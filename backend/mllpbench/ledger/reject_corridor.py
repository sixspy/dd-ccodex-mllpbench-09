"""拒收廊记录。"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass
class RejectEntry:
    control_id: str
    reason: str
    detail: str
    created_at: str


class RejectCorridor:
    def __init__(self) -> None:
        self._rows: list[RejectEntry] = []

    def push(self, control_id: str, reason: str, detail: str = "") -> RejectEntry:
        row = RejectEntry(
            control_id=control_id,
            reason=reason,
            detail=detail,
            created_at=datetime.now(timezone.utc).isoformat(),
        )
        self._rows.append(row)
        return row

    def list(self, limit: int = 50) -> list[RejectEntry]:
        return list(reversed(self._rows[-limit:]))