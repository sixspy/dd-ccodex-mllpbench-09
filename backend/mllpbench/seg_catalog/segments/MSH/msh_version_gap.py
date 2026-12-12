"""切口 06 · 段型 MSH · msh_version_gap。"""
from __future__ import annotations

CUT_ID = 6
SEG_TYPE = "MSH"
SLUG = "msh_version_gap"
TITLE = "版本字段空洞"
SYMPTOM = "MSH-12 空仍按最新互操作"
H3_AXIS = "拒消息 vs 默认版本廊"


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
