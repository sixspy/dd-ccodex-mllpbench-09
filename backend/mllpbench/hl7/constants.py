"""HL7 消息层常量。"""

from __future__ import annotations

COMMON_ENCODINGS = ("utf-8", "gb18030", "latin-1")

ACK_CODES = {
    "AA": "应用接受",
    "AE": "应用错误",
    "AR": "应用拒绝",
    "CA": "确认接受",
    "CE": "确认错误",
    "CR": "确认拒绝",
}

MESSAGE_TYPES = {
    "ADT^A01": "入院",
    "ADT^A03": "出院",
    "ADT^A08": "信息更新",
    "ORM^O01": "医嘱",
    "ORU^R01": "检验结果",
    "ACK": "确认",
    "MDM^T02": "病历文档",
    "SIU^S12": "预约排班",
}

CRITICAL_SEGMENTS = ("MSH", "PID", "PV1", "OBR", "OBX", "NK1", "AL1")