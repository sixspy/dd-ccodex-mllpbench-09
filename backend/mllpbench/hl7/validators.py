"""消息合法性检查。"""

from __future__ import annotations

from mllpbench.hl7.constants import ACK_CODES
from mllpbench.hl7.scanner import Hl7Message


def validate_structure(msg: Hl7Message) -> list[str]:
    errors: list[str] = []
    if msg.segment("MSH") is None:
        errors.append("missing_msh")
    types = [seg.name for seg in msg.segments]
    if types.count("MSH") > 1:
        errors.append("duplicate_msh")
    return errors


def validate_version(msg: Hl7Message, *, expected: str = "2.5.1") -> list[str]:
    msh = msg.segment("MSH")
    if msh is None:
        return ["missing_msh"]
    if len(msh.fields) <= 11:
        return ["version_gap"]
    version = msh.fields[11]
    if not version:
        return ["version_empty"]
    if version != expected:
        return [f"version_mismatch:{version}"]
    return []


def validate_pid_registered(msg: Hl7Message, known_ids: set[str]) -> list[str]:
    pid = msg.segment("PID")
    if pid is None:
        return []
    if len(pid.fields) <= 3:
        return ["pid_missing_id"]
    token = pid.fields[3].split("^")[0]
    if token and token not in known_ids:
        return [f"pid_unknown:{token}"]
    return []


def validate_ack_code(code: str) -> list[str]:
    if code not in ACK_CODES:
        return [f"ack_unknown:{code}"]
    return []


def validate_obr_chain(msg: Hl7Message) -> list[str]:
    prev = None
    issues: list[str] = []
    for seg in msg.segments:
        if seg.name != "OBR":
            continue
        set_id = seg.fields[1] if len(seg.fields) > 1 else ""
        if prev is not None and set_id:
            try:
                if int(set_id) != int(prev) + 1:
                    issues.append(f"obr_set_jump:{prev}->{set_id}")
            except ValueError:
                issues.append("obr_set_non_numeric")
        prev = set_id or prev
    return issues