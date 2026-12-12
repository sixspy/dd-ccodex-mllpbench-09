from mllpbench.seg_catalog.discovery import discover_faults, segment_index


def test_fifteen_fault_stubs():
    rows = discover_faults()
    assert len(rows) == 15
    slugs = {row["slug"] for row in rows}
    assert "mllp_short_sb" in slugs
    assert "archive_mix" in slugs


def test_segment_index_groups():
    index = segment_index()
    assert "FRAME" in index
    assert "MSH" in index
    assert len(index["ACK"]) >= 2