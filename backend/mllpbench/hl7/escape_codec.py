"""HL7 转义编解码。"""

from __future__ import annotations

from mllpbench.framing.constants import COMPONENT_SEP, ESCAPE_CHAR, FIELD_SEP, REPETITION_SEP, SUBCOMPONENT_SEP


_ESCAPE_TO_CHAR = {
    "F": FIELD_SEP,
    "S": "^",
    "T": "&",
    "R": "~",
    "E": ESCAPE_CHAR,
    ".br": "\n",
    ".sp": " ",
}

_CHAR_TO_ESCAPE = {v: k for k, v in _ESCAPE_TO_CHAR.items() if len(k) == 1}


class EscapeStallError(ValueError):
    """转义序列半截。"""


def unescape_field(text: str, *, strict: bool = True) -> tuple[str, list[str]]:
    """反转义一个字段，返回诊断。"""
    out: list[str] = []
    issues: list[str] = []
    i = 0
    while i < len(text):
        ch = text[i]
        if ch != ESCAPE_CHAR:
            out.append(ch)
            i += 1
            continue
        j = i + 1
        if j >= len(text):
            issues.append("escape_stall")
            if strict:
                raise EscapeStallError("转义未闭合")
            out.append(ESCAPE_CHAR)
            break
        if text[j] == ESCAPE_CHAR:
            out.append(ESCAPE_CHAR)
            i += 2
            continue
        k = j
        while k < len(text) and text[k] != ESCAPE_CHAR:
            k += 1
        token = text[j:k]
        if k >= len(text):
            issues.append("escape_stall")
            if strict:
                raise EscapeStallError("转义未闭合")
            out.append(text[i:])
            break
        mapped = _ESCAPE_TO_CHAR.get(token)
        if mapped is None:
            issues.append(f"unknown_escape:{token}")
            out.append(token)
        else:
            out.append(mapped)
        i = k + 1
    return "".join(out), issues


def escape_field(text: str) -> str:
    buf: list[str] = []
    for ch in text:
        code = _CHAR_TO_ESCAPE.get(ch)
        if code:
            buf.append(ESCAPE_CHAR + code + ESCAPE_CHAR)
        else:
            buf.append(ch)
    return "".join(buf)


def split_components(field: str) -> list[str]:
    return field.split(COMPONENT_SEP) if field else []


def split_repetitions(field: str) -> list[str]:
    return field.split(REPETITION_SEP) if field else []


def split_subcomponents(component: str) -> list[str]:
    return component.split(SUBCOMPONENT_SEP) if component else []