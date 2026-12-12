"""字节十六进制预览。"""

from __future__ import annotations


def hex_dump(data: bytes, *, width: int = 16, max_bytes: int = 512) -> str:
    chunk = data[:max_bytes]
    lines: list[str] = []
    for offset in range(0, len(chunk), width):
        row = chunk[offset : offset + width]
        hex_part = " ".join(f"{b:02x}" for b in row)
        ascii_part = "".join(chr(b) if 32 <= b < 127 else "." for b in row)
        lines.append(f"{offset:08x}  {hex_part:<{width * 3}}  {ascii_part}")
    if len(data) > max_bytes:
        lines.append(f"... trimmed {len(data) - max_bytes} bytes ...")
    return "\n".join(lines)