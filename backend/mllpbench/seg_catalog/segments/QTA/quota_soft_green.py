"""切口 14 · 段型 QTA · quota_soft_green。"""
from __future__ import annotations

CUT_ID = 14
SEG_TYPE = "QTA"
SLUG = "quota_soft_green"
TITLE = "队列超限假绿"
SYMPTOM = "深度超限仍显示畅通"
H3_AXIS = "硬背压 vs 软绿廊"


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
