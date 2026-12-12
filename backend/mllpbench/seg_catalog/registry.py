"""切口登记只读视图。"""

from __future__ import annotations

from mllpbench.seg_catalog.discovery import discover_faults, fault_by_slug, segment_index


def list_catalog() -> list[dict]:
    return discover_faults()


def catalog_summary() -> dict:
    rows = discover_faults()
    wired = sum(1 for row in rows if row.get("wired"))
    return {
        "total": len(rows),
        "wired": wired,
        "stubs": len(rows) - wired,
        "segment_index": segment_index(),
    }


__all__ = ["list_catalog", "catalog_summary", "fault_by_slug", "discover_faults"]