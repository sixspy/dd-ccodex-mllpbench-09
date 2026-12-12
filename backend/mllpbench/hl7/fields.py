"""段字段切分与 MSH 分隔符提取。"""

from __future__ import annotations

from dataclasses import dataclass

from mllpbench.framing.constants import ENCODING_CHARS, FIELD_SEP


@dataclass(frozen=True)
class EncodingDelimiters:
    field: str = FIELD_SEP
    component: str = "^"
    repetition: str = "~"
    escape: str = "\\"
    subcomponent: str = "&"


def parse_msh_delimiters(msh_line: str) -> EncodingDelimiters:
    if not msh_line.startswith("MSH"):
        return EncodingDelimiters()
    if len(msh_line) < 8:
        return EncodingDelimiters()
    field_sep = msh_line[3]
    enc = msh_line[4:8]
    if len(enc) < 4:
        enc = (enc + ENCODING_CHARS)[:4]
    return EncodingDelimiters(
        field=field_sep,
        component=enc[0],
        repetition=enc[1],
        escape=enc[2],
        subcomponent=enc[3],
    )


def split_segment(segment_line: str, delims: EncodingDelimiters) -> list[str]:
    if not segment_line:
        return []
    return segment_line.split(delims.field)


def field_count_declared(segment_name: str, fields: list[str]) -> int | None:
    if segment_name != "MSH":
        return None
    if len(fields) < 2:
        return None
    return len(fields) - 1


def extract_msh_control_id(fields: list[str]) -> str:
    if len(fields) > 9:
        return fields[9]
    return ""


def extract_msh_version(fields: list[str]) -> str:
    if len(fields) > 11:
        return fields[11]
    return ""


def extract_pid_patient_id(fields: list[str]) -> str:
    if len(fields) > 3:
        return fields[3].split("^")[0]
    return ""


def extract_obr_set_id(fields: list[str]) -> str:
    if len(fields) > 1:
        return fields[1]
    return ""