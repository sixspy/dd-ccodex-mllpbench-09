"""切口 03 · 段型 SEG · seg_len_lie。"""
from __future__ import annotations

CUT_ID = 3
SEG_TYPE = "SEG"
SLUG = "seg_len_lie"
TITLE = "段声明长度不实"
SYMPTOM = "自报字段数与实扫不符"
H3_AXIS = "拒段 vs 宽松段廊"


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
