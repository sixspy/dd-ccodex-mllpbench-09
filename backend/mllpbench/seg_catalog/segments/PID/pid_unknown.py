"""切口 05 · 段型 PID · pid_unknown。"""
from __future__ import annotations

CUT_ID = 5
SEG_TYPE = "PID"
SLUG = "pid_unknown"
TITLE = "PID 未登记仍路由"
SYMPTOM = "患者号不在名册仍送下游"
H3_AXIS = "硬拦 vs 未知患者廊"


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
