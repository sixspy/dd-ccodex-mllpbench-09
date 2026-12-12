"""字节流上连续切 MLLP 帧。"""

from __future__ import annotations

from dataclasses import dataclass, field

from mllpbench.framing.constants import CR, EB, SB
from mllpbench.framing.mllp_codec import MllpFrame, MllpFrameError, unwrap_single


@dataclass
class ScanStats:
    frames: int = 0
    bytes_consumed: int = 0
    skipped_leading: int = 0
    double_eb_hits: int = 0


@dataclass
class StreamScanResult:
    frames: list[MllpFrame] = field(default_factory=list)
    leftover: bytes = b""
    stats: ScanStats = field(default_factory=ScanStats)
    issues: list[str] = field(default_factory=list)


def scan_stream(blob: bytes, *, max_frames: int = 32) -> StreamScanResult:
    """扫描字节块，抽取尽可能多的完整帧。"""
    result = StreamScanResult()
    cursor = 0
    buf = blob
    while cursor < len(buf) and len(result.frames) < max_frames:
        chunk = buf[cursor:]
        if SB not in chunk:
            result.leftover = chunk
            break
        lead = chunk.index(SB)
        if lead > 0:
            result.stats.skipped_leading += lead
            result.issues.append(f"skipped_{lead}_bytes_before_sb")
            cursor += lead
            chunk = buf[cursor:]
        try:
            frame, rest = unwrap_single(chunk)
        except MllpFrameError as err:
            result.issues.append(str(err))
            result.leftover = chunk
            break
        result.frames.append(frame)
        result.stats.frames += 1
        consumed = len(chunk) - len(rest)
        result.stats.bytes_consumed += consumed
        cursor += consumed
        if rest.startswith(bytes([EB])):
            result.stats.double_eb_hits += 1
            result.issues.append("double_eb_hint")
    if cursor < len(buf) and not result.leftover:
        result.leftover = buf[cursor:]
    return result


def peek_frame_count(blob: bytes) -> int:
    return len(scan_stream(blob, max_frames=64).frames)