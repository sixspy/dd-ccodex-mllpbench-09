"""切口 04 · 段型 ESC · field_escape_stall。"""
from __future__ import annotations

CUT_ID = 4
SEG_TYPE = "ESC"
SLUG = "field_escape_stall"
TITLE = "转义半截"
SYMPTOM = "反斜杠后无闭合仍升册"
H3_AXIS = "拒字段 vs 半截廊"


def wired() -> bool:
    return False


def fault_card() -> dict:
    return {
        "cut_id": CUT_ID,
        "seg_type": SEG_TYPE,
        "slug": SLUG,
        "title": TITLE,
        "symptom": SYMPTOM,
        "h3_axis": H3_AXIS,
        "wired": wired(),
    }
