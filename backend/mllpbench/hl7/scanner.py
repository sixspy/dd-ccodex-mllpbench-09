"""HL7 段扫描器。"""

from __future__ import annotations

from dataclasses import dataclass, field

from mllpbench.framing.constants import MAX_SEGMENTS_PER_MESSAGE
from mllpbench.hl7.fields import EncodingDelimiters, field_count_declared, parse_msh_delimiters, split_segment


class Hl7ScanError(ValueError):
    pass


@dataclass
class Hl7Segment:
    name: str
    raw: str
    fields: list[str]
    index: int
    issues: list[str] = field(default_factory=list)


@dataclass
class Hl7Message:
    segments: list[Hl7Segment]
    delimiters: EncodingDelimiters
    encoding_guess: str = "utf-8"
    issues: list[str] = field(default_factory=list)

    def segment(self, name: str) -> Hl7Segment | None:
        for seg in self.segments:
            if seg.name == name:
                return seg
        return None

    def control_id(self) -> str:
        msh = self.segment("MSH")
        if msh is None:
            return ""
        if len(msh.fields) > 9:
            return msh.fields[9]
        return ""

    def message_type(self) -> str:
        msh = self.segment("MSH")
        if msh is None:
            return ""
        if len(msh.fields) > 8:
            return msh.fields[8]
        return ""


def normalize_lines(text: str) -> list[str]:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    return lines


def scan_message(text: str) -> Hl7Message:
    lines = normalize_lines(text)
    if not lines:
        raise Hl7ScanError("空消息")
    if not lines[0].startswith("MSH"):
        raise Hl7ScanError("首段必须是 MSH")
    delims = parse_msh_delimiters(lines[0])
    segments: list[Hl7Segment] = []
    issues: list[str] = []
    for idx, raw in enumerate(lines):
        if idx >= MAX_SEGMENTS_PER_MESSAGE:
            issues.append("segment_cap_hit")
            break
        parts = split_segment(raw, delims)
        name = parts[0] if parts else ""
        seg = Hl7Segment(name=name, raw=raw, fields=parts, index=idx)
        declared = field_count_declared(name, parts)
        if declared is not None and declared < 11:
            seg.issues.append("msh_short")
        if name and len(name) != 3:
            seg.issues.append("bad_segment_name")
        segments.append(seg)
    return Hl7Message(segments=segments, delimiters=delims, issues=issues)