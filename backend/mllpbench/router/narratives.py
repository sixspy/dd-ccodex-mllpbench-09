"""路由培训文案（前端帮助抽屉）。"""

from __future__ import annotations

ROUTE_NARRATIVES: list[dict[str, str]] = [
    {
        "title": "检验结果 ORU",
        "body": "实验室系统通过 MLLP 推送 ORU^R01，接口机解析 OBR/OBX 后写入落地册，再转发 HIS 核心。",
    },
    {
        "title": "入院 ADT",
        "body": "挂号系统 ADT^A01 携带 PV1 床位信息，路由档案 ADT_REG 把下一跳指向 HIS_CORE。",
    },
    {
        "title": "拒收廊",
        "body": "验证失败或路由环的消息不会进入在途队列，而是记录原因供拒收廊页复盘。",
    },
    {
        "title": "批槽",
        "body": "高频小包可先进入批窗口，凑满或超时后一次性落册，半刷状态应对应 batch_half_flush 切口。",
    },
]

for i in range(30):
    ROUTE_NARRATIVES.append(
        {
            "title": f"路由提示 {i + 1}",
            "body": "下一跳必须来自路由档案，禁止手写硬编码地址；环检测失败时不得记账成功。",
        }
    )