"""落册状态码。"""

from __future__ import annotations

IN_TRANSIT = "in_transit"
LANDED = "landed"
REJECTED = "rejected"
ARCHIVED = "archived"
ACKED = "acked"
NACKED = "nacked"
BATCH_PENDING = "batch_pending"
QUARANTINED = "quarantined"

STATUS_LABELS = {
    IN_TRANSIT: "在途",
    LANDED: "已落地",
    REJECTED: "拒收廊",
    ARCHIVED: "已归档",
    ACKED: "已签收",
    NACKED: "拒签",
    BATCH_PENDING: "批暂存",
    QUARANTINED: "撕裂冻结",
}
