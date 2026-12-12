"""One-shot mother repo writer. Run once then optional delete."""
from __future__ import annotations

import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

FAULTS = [
    (1, "FRAME", "mllp_short_sb", "起始块缺失仍解包", "VT 前缺字节仍被当成整帧", "拒收整流 vs 廊道暂存"),
    (2, "FRAME", "mllp_double_eb", "双结束块粘连", "连续 FS 仍只记一帧", "截断第二帧 vs 粘连廊"),
    (3, "SEG", "seg_len_lie", "段声明长度不实", "自报字段数与实扫不符", "拒段 vs 宽松段廊"),
    (4, "ESC", "field_escape_stall", "转义半截", "反斜杠后无闭合仍升册", "拒字段 vs 半截廊"),
    (5, "PID", "pid_unknown", "PID 未登记仍路由", "患者号不在名册仍送下游", "硬拦 vs 未知患者廊"),
    (6, "MSH", "msh_version_gap", "版本字段空洞", "MSH-12 空仍按最新互操作", "拒消息 vs 默认版本廊"),
    (7, "CTL", "dup_control_id", "控制 ID 并发双投", "同一控制号两路同时落地", "后者拒 vs 合并廊"),
    (8, "OBR", "obr_set_mismatch", "OBR 集号断层", "集号跳变仍链到旧检验", "断链拒收 vs 集号廊"),
    (9, "ENC", "utf8_mid_break", "多字节字符撕裂", "患者姓名 UTF-8 中断仍展示", "拒展示 vs 替换符廊"),
    (10, "ACK", "ack_without_msg", "孤立 ACK 升册", "无在途消息仍记签收", "拒 ACK vs 孤儿廊"),
    (11, "ACK", "nack_green", "NACK 却显示可签收", "AE 仍绿灯", "红灯拒 vs 黄灯廊"),
    (12, "BAT", "batch_half_flush", "批缓冲半落库", "批尾未到仍升正式册", "回滚批 vs 半批廊"),
    (13, "RTE", "route_loop", "路由环仍记账", "下一跳指回源仍记成功", "环检测拒 vs 环廊挂起"),
    (14, "QTA", "quota_soft_green", "队列超限假绿", "深度超限仍显示畅通", "硬背压 vs 软绿廊"),
    (15, "ARC", "archive_mix", "归档册与在途混读", "只读卷与在途同屏", "禁混读 vs 标签分册"),
]


def w(rel: str, content: str) -> None:
    path = ROOT / rel.replace("/", "\\") if "\\" not in rel else ROOT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.rstrip() + "\n", encoding="utf-8")


def main() -> None:
    for cut_id, seg_type, slug, title, symptom, h3 in FAULTS:
        body = textwrap.dedent(
            f'''\
            """切口 {cut_id:02d} · 段型 {seg_type} · {slug}。"""
            from __future__ import annotations

            CUT_ID = {cut_id}
            SEG_TYPE = "{seg_type}"
            SLUG = "{slug}"
            TITLE = "{title}"
            SYMPTOM = "{symptom}"
            H3_AXIS = "{h3}"


            def wired() -> bool:
                return False


            def fault_card() -> dict:
                return {{
                    "cut_id": CUT_ID,
                    "seg_type": SEG_TYPE,
                    "slug": SLUG,
                    "title": TITLE,
                    "symptom": SYMPTOM,
                    "h3_axis": H3_AXIS,
                    "wired": wired(),
                }}
            '''
        )
        w(f"backend/mllpbench/seg_catalog/segments/{seg_type}/{slug}.py", body)
        w(f"backend/mllpbench/seg_catalog/segments/{seg_type}/__init__.py", '"""段型子目录。"""\n')

    w("backend/mllpbench/seg_catalog/segments/__init__.py", '"""段型目录根。"""\n')
    print("fault stubs ok", len(FAULTS))


if __name__ == "__main__":
    main()