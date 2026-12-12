"""切口 13 · 段型 RTE · route_loop。"""
from __future__ import annotations

CUT_ID = 13
SEG_TYPE = "RTE"
SLUG = "route_loop"
TITLE = "路由环仍记账"
SYMPTOM = "下一跳指回源仍记成功"
H3_AXIS = "环检测拒 vs 环廊挂起"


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
