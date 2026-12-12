"""ACK / NACK 生成。"""

from __future__ import annotations

from mllpbench.hl7.message_builder import build_ack
from mllpbench.framing.mllp_codec import wrap_hl7_body


def build_positive_ack(control_id: str) -> bytes:
    body = build_ack(control_id, ack_code="AA", text="应用接受")
    return wrap_hl7_body(body)


def build_negative_ack(control_id: str, text: str) -> bytes:
    body = build_ack(control_id, ack_code="AE", text=text)
    return wrap_hl7_body(body)