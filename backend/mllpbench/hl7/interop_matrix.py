"""互操作矩阵：版本 × 消息类型。"""

from __future__ import annotations

VERSIONS = ("2.3.1", "2.4", "2.5", "2.5.1", "2.7")

MATRIX: dict[str, dict[str, bool]] = {}
for version in VERSIONS:
    MATRIX[version] = {
        "ADT^A01": True,
        "ADT^A03": version >= "2.4",
        "ORU^R01": True,
        "ORM^O01": True,
        "MDM^T02": version >= "2.5",
        "SIU^S12": version >= "2.5.1",
    }


def supports(version: str, message_type: str) -> bool:
    bucket = MATRIX.get(version)
    if bucket is None:
        return False
    return bool(bucket.get(message_type, False))


MATRIX_NOTES: list[str] = []
for i in range(60):
    MATRIX_NOTES.append(
        f"互操作备忘 {i + 1}：空版本字段不得默认提升到最高互操作级别。"
    )