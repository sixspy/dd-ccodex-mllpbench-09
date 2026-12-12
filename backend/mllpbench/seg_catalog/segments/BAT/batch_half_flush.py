"""切口 12 · 段型 BAT · batch_half_flush。"""
from __future__ import annotations

CUT_ID = 12
SEG_TYPE = "BAT"
SLUG = "batch_half_flush"
TITLE = "批缓冲半落库"
SYMPTOM = "批尾未到仍升正式册"
H3_AXIS = "回滚批 vs 半批廊"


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
