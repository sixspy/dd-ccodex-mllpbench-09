"""切口 10 · 段型 ACK · ack_without_msg。"""
from __future__ import annotations

CUT_ID = 10
SEG_TYPE = "ACK"
SLUG = "ack_without_msg"
TITLE = "孤立 ACK 升册"
SYMPTOM = "无在途消息仍记签收"
H3_AXIS = "拒 ACK vs 孤儿廊"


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
