from mllpbench.hl7.scanner import scan_message
from mllpbench.hl7.escape_codec import unescape_field, EscapeStallError
import pytest


SAMPLE = "\r".join(
    [
        "MSH|^~\\&|LIS|LAB|HIS|WARD|20250101120000||ORU^R01|CTRL1|P|2.5.1",
        "PID|1||P10001^^^HOSP||张三||19880512|M",
    ]
)


def test_scan_message_control_id():
    msg = scan_message(SAMPLE)
    assert msg.control_id() == "CTRL1"
    assert msg.message_type() == "ORU^R01"


def test_escape_stall_strict():
    with pytest.raises(EscapeStallError):
        unescape_field("normal\\stall", strict=True)