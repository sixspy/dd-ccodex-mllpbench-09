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