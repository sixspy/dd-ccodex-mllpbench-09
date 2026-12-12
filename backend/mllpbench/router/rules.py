"""路由规则与环检测。"""

from __future__ import annotations

from mllpbench.router.profiles import PROFILES


def detect_route_loop(hops: list[str]) -> bool:
    seen: set[str] = set()
    for hop in hops:
        if hop in seen:
            return True
        seen.add(hop)
    return False


def expand_hop_chain(start: str, message_type: str) -> list[str]:
    hops = [start]
    for profile in PROFILES:
        if profile.next_hop not in hops and message_type in profile.message_types:
            hops.append(profile.next_hop)
    return hops


def default_next_hop(facility: str, message_type: str) -> str:
    for profile in PROFILES:
        if profile.facility == facility and message_type in profile.message_types:
            return profile.next_hop
    if facility == "LAB":
        return "HIS_CORE"
    return "REJECT_CORRIDOR"