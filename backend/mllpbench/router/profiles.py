"""院内路由档案。"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RouteProfile:
    code: str
    title: str
    facility: str
    next_hop: str
    message_types: tuple[str, ...]


PROFILES: tuple[RouteProfile, ...] = (
    RouteProfile("LAB_ORU", "检验结果回传", "LAB", "HIS_CORE", ("ORU^R01",)),
    RouteProfile("ADT_REG", "入院登记", "REG", "HIS_CORE", ("ADT^A01", "ADT^A08")),
    RouteProfile("ADT_DIS", "出院登记", "REG", "HIS_CORE", ("ADT^A03",)),
    RouteProfile("RIS_ORM", "放射医嘱", "RIS", "HIS_CORE", ("ORM^O01",)),
    RouteProfile("ACK_LOOP", "ACK 回环测试", "TEST", "TEST", ("ACK",)),
)


def profile_for_type(message_type: str) -> RouteProfile | None:
    for row in PROFILES:
        if message_type in row.message_types:
            return row
    if message_type.startswith("ORU"):
        return PROFILES[0]
    if message_type.startswith("ADT"):
        return PROFILES[1]
    return None