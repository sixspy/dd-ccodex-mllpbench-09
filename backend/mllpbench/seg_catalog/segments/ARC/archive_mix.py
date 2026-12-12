"""切口 15 · 段型 ARC · archive_mix。"""
from __future__ import annotations

CUT_ID = 15
SEG_TYPE = "ARC"
SLUG = "archive_mix"
TITLE = "归档册与在途混读"
SYMPTOM = "只读卷与在途同屏"
H3_AXIS = "禁混读 vs 标签分册"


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
