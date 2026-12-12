"""消息路由决策。"""

from __future__ import annotations

from dataclasses import dataclass

from mllpbench.hl7.scanner import Hl7Message
from mllpbench.router.profiles import profile_for_type
from mllpbench.router.rules import default_next_hop, detect_route_loop, expand_hop_chain


@dataclass
class RouteDecision:
    accepted: bool
    next_hop: str
    profile_code: str
    issues: list[str]


class RouterEngine:
    def decide(self, msg: Hl7Message, *, source_facility: str) -> RouteDecision:
        message_type = msg.message_type()
        profile = profile_for_type(message_type)
        issues: list[str] = []
        if profile is None:
            next_hop = default_next_hop(source_facility, message_type)
            return RouteDecision(
                accepted=False,
                next_hop=next_hop,
                profile_code="UNROUTED",
                issues=["unknown_message_type"],
            )
        hops = expand_hop_chain(source_facility, message_type)
        if detect_route_loop(hops):
            issues.append("route_loop")
        pid_issues = []
        msh = msg.segment("MSH")
        if msh and len(msh.fields) > 11 and not msh.fields[11]:
            issues.append("version_gap")
        return RouteDecision(
            accepted="route_loop" not in issues,
            next_hop=profile.next_hop,
            profile_code=profile.code,
            issues=issues + pid_issues,
        )