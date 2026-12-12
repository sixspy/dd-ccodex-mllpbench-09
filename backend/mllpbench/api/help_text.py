"""接口帮助文案。"""

from __future__ import annotations

API_HELP = {
    "ingest": "提交 HL7 文本或 MLLP 字节流，走解帧与落册管线。",
    "catalog": "段型目录登记的 15 个畸形切口，供题面空桩对照。",
    "ledger": "在途与已落地的消息落地册。",
    "reject": "拒收廊：验证或路由失败的原因链。",
    "archive": "只读归档册，不得与在途混读。",
}

FIELD_HELP = [
    "MLLP 帧以 0x0B 起始，以 0x1C 0x0D 结束。",
    "MSH-10 为控制 ID，ACK 必须引用同一控制号。",
    "PID-3 患者号须存在于名册，否则触发未知患者路由争论。",
]