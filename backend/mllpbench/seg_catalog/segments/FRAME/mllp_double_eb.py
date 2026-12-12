"""切口 02 · 段型 FRAME · mllp_double_eb。"""
from __future__ import annotations

CUT_ID = 2
SEG_TYPE = "FRAME"
SLUG = "mllp_double_eb"
TITLE = "双结束块粘连"
SYMPTOM = "连续 FS 仍只记一帧"
H3_AXIS = "截断第二帧 vs 粘连廊"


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
