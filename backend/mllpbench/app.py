"""uvicorn 入口。"""

from __future__ import annotations

from mllpbench.api.routes import create_app

app = create_app()