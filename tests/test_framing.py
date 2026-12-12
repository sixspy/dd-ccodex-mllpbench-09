from mllpbench.framing.mllp_codec import wrap_hl7_body, unwrap_single
from mllpbench.framing.constants import SB, EB, CR
from mllpbench.framing.stream_scanner import scan_stream


def test_wrap_unwrap_roundtrip():
    body = "MSH|^~\\&|A|B|C|D|20250101120000||ADT^A01|1|P|2.5.1"
    raw = wrap_hl7_body(body)
    assert raw[0] == SB
    assert raw[-2] == EB
    assert raw[-1] == CR
    frame, rest = unwrap_single(raw)
    assert frame.text() == body
    assert rest == b""


def test_scan_two_frames():
    one = wrap_hl7_body("MSH|1")
    two = wrap_hl7_body("MSH|2")
    result = scan_stream(one + two)
    assert len(result.frames) == 2