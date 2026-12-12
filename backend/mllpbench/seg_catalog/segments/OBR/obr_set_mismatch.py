"""切口 08 · 段型 OBR · obr_set_mismatch。"""
from __future__ import annotations

CUT_ID = 8
SEG_TYPE = "OBR"
SLUG = "obr_set_mismatch"
TITLE = "OBR 集号断层"
SYMPTOM = "集号跳变仍链到旧检验"
H3_AXIS = "断链拒收 vs 集号廊"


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
