"""切口 07 · 段型 CTL · dup_control_id。"""
from __future__ import annotations

CUT_ID = 7
SEG_TYPE = "CTL"
SLUG = "dup_control_id"
TITLE = "控制 ID 并发双投"
SYMPTOM = "同一控制号两路同时落地"
H3_AXIS = "后者拒 vs 合并廊"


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
