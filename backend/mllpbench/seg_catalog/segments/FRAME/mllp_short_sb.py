"""切口 01 · 段型 FRAME · mllp_short_sb。"""
from __future__ import annotations

CUT_ID = 1
SEG_TYPE = "FRAME"
SLUG = "mllp_short_sb"
TITLE = "起始块缺失仍解包"
SYMPTOM = "VT 前缺字节仍被当成整帧"
H3_AXIS = "拒收整流 vs 廊道暂存"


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
