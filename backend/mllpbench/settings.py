"""运行配置。"""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB = ROOT / "data" / "mllpbench.sqlite"
DEFAULT_FIXTURES = ROOT / "fixtures"

MLLPBENCH_DB = Path(os.environ.get("MLLPBENCH_DB", str(DEFAULT_DB)))
MLLPBENCH_FIXTURES = Path(os.environ.get("MLLPBENCH_FIXTURES", str(DEFAULT_FIXTURES)))
SESSION_TTL_SECONDS = int(os.environ.get("MLLPBENCH_SESSION_TTL", "28800"))
STATIC_DIR = ROOT / "static"
HOST_PORT = 15426
QUEUE_SOFT_LIMIT = 500
QUEUE_HARD_LIMIT = 800

# 劈成半截的 UTF-8 姓名口径：整机只允许一条主链路，逐条消息单一结局。
#   reject     = 甲路径：帧界无状态硬拒，正式落地册零增，拒收廊只留元数据。
#   quarantine = 乙路径：原始撕裂帧冻结到独立拒收版本区，补正后新版本落册。
UTF8_TORN_POLICY = os.environ.get("MLLPBENCH_UTF8_POLICY", "reject").strip().lower()
REJECT_LATENCY_BUDGET_MS = float(os.environ.get("MLLPBENCH_REJECT_BUDGET_MS", "60"))

# 编码撕裂判定与三面齐绿判定用到的稳定码值（前端字符状态栏共用）。
CHARSET_VERDICT_OK = "utf8_ok"
CHARSET_VERDICT_TORN = "utf8_mid_break"