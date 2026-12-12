"""切口 09 · 段型 ENC · utf8_mid_break。"""
from __future__ import annotations

CUT_ID = 9
SEG_TYPE = "ENC"
SLUG = "utf8_mid_break"
TITLE = "多字节字符撕裂"
SYMPTOM = "患者姓名 UTF-8 中断仍展示"
H3_AXIS = "拒展示 vs 替换符廊"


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
