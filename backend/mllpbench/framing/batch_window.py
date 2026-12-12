"""批接收窗口：多帧暂存后再落册。"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from mllpbench.framing.mllp_codec import MllpFrame


@dataclass
class BatchSlot:
    key: str
    frames: list[MllpFrame] = field(default_factory=list)
    opened_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    flushed: bool = False

    def append(self, frame: MllpFrame) -> None:
        self.frames.append(frame)

    def byte_total(self) -> int:
        return sum(len(item.payload) for item in self.frames)


class BatchWindow:
    def __init__(self, *, limit: int = 16) -> None:
        self._limit = limit
        self._slots: dict[str, BatchSlot] = {}

    def open(self, key: str) -> BatchSlot:
        slot = self._slots.get(key)
        if slot is None:
            slot = BatchSlot(key=key)
            self._slots[key] = slot
        return slot

    def append(self, key: str, frame: MllpFrame) -> BatchSlot:
        slot = self.open(key)
        if len(slot.frames) >= self._limit:
            raise ValueError("批槽已满")
        slot.append(frame)
        return slot

    def flush(self, key: str) -> list[MllpFrame]:
        slot = self._slots.get(key)
        if slot is None:
            return []
        slot.flushed = True
        frames = list(slot.frames)
        del self._slots[key]
        return frames

    def peek(self, key: str) -> BatchSlot | None:
        return self._slots.get(key)

    def pending_keys(self) -> list[str]:
        return sorted(self._slots.keys())