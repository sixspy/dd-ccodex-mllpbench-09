"""段型目录发现切口（与页型表 / 文件名扁平扫描均不同）。"""

from __future__ import annotations

import importlib
from pathlib import Path
from typing import Any

_SEG_ROOT = Path(__file__).resolve().parent / "segments"


def _module_name(seg_type: str, slug: str) -> str:
    return f"mllpbench.seg_catalog.segments.{seg_type}.{slug}"


def iter_segment_dirs() -> list[Path]:
    if not _SEG_ROOT.is_dir():
        return []
    rows: list[Path] = []
    for child in sorted(_SEG_ROOT.iterdir()):
        if child.is_dir() and not child.name.startswith("_"):
            rows.append(child)
    return rows


def discover_faults() -> list[dict[str, Any]]:
    """按段型子目录遍历，再导入各 slug 模块。"""
    catalog: list[dict[str, Any]] = []
    for seg_dir in iter_segment_dirs():
        seg_type = seg_dir.name
        for py_file in sorted(seg_dir.glob("*.py")):
            if py_file.name.startswith("_") or py_file.name == "__init__.py":
                continue
            slug = py_file.stem
            module = importlib.import_module(_module_name(seg_type, slug))
            card = module.fault_card()
            card["seg_type_dir"] = seg_type
            catalog.append(card)
    catalog.sort(key=lambda item: int(item["cut_id"]))
    return catalog


def fault_by_slug(slug: str) -> dict[str, Any] | None:
    for row in discover_faults():
        if row["slug"] == slug:
            return row
    return None


def segment_index() -> dict[str, list[str]]:
    """段型 → slug 列表，供前端段型目录树展示。"""
    index: dict[str, list[str]] = {}
    for row in discover_faults():
        index.setdefault(str(row["seg_type"]), []).append(str(row["slug"]))
    for key in index:
        index[key].sort()
    return index