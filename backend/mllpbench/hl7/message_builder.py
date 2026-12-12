"""构造标准院内样本消息。"""

from __future__ import annotations

from datetime import datetime, timezone


def _ts() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")


def build_oru_r01(
    *,
    control_id: str,
    patient_id: str,
    patient_name: str,
    placer_order: str,
    obx_value: str,
    version: str = "2.5.1",
) -> str:
    ts = _ts()
    lines = [
        f"MSH|^~\\&|LIS|LAB|HIS|WARD|{ts}||ORU^R01|{control_id}|P|{version}|||AL|NE",
        f"PID|1||{patient_id}^^^HOSP||{patient_name}||19880512|M",
        f"OBR|1|{placer_order}|{placer_order}^LAB|CBC^Complete Blood Count|||{ts}|||||||||DR01",
        f"OBX|1|NM|WBC^Leukocytes|1|{obx_value}|10^9/L|4.0-10.0|N|||F",
    ]
    return "\r".join(lines)


def build_ack(control_id: str, ack_code: str = "AA", text: str = "OK") -> str:
    ts = _ts()
    return "\r".join(
        [
            f"MSH|^~\\&|HIS|WARD|LIS|LAB|{ts}||ACK|ACK^{control_id}|P|2.5.1",
            f"MSA|{ack_code}|{control_id}|{text}",
        ]
    )


def build_adt_a01(*, control_id: str, patient_id: str, name: str) -> str:
    ts = _ts()
    return "\r".join(
        [
            f"MSH|^~\\&|ADT|REG|HIS|BED|{ts}||ADT^A01|{control_id}|P|2.5.1",
            f"PID|1||{patient_id}^^^HOSP||{name}||19900101|F",
            "PV1|1|I|3W^301^A|||DOC01^Primary^Doctor",
        ]
    )