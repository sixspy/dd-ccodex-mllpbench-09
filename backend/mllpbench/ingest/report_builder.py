"""入站报告汇总（审计打印）。"""

from __future__ import annotations

from mllpbench.ingest.pipeline import IngestReport


def summarize_reports(reports: list[IngestReport]) -> dict:
    accepted = sum(1 for r in reports if r.status in ("landed", "in_transit"))
    rejected = sum(1 for r in reports if r.status == "rejected")
    issues: list[str] = []
    for rep in reports:
        issues.extend(rep.issues)
    return {
        "frame_count": len(reports),
        "accepted": accepted,
        "rejected": rejected,
        "unique_issues": sorted(set(issues)),
    }


REPORT_FOOTNOTES: list[str] = [
    "若 quota_soft 出现但 UI 仍显示绿灯，应对应 quota_soft_green 切口。",
    "ack_without_msg 不得在 ingest_ack_only 返回成功落册。",
    "route_loop 出现时 next_hop 链应被标记在 issues 内。",
]

for idx in range(55):
    REPORT_FOOTNOTES.append(
        f"报告脚注 {idx + 1}：MLLP 帧必须先于 HL7 段扫描完成边界判定。"
    )
REPORT_FOOTNOTES.append(
    "utf8_mid_break 表示患者姓名字段的多字节 UTF-8 在帧界被劈开，须按整机口径单一路径处置。"
)
